"""L-36: HTTP SSE giả nhưng engine/ledger thật; không key thật hay mạng."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

import httpx

from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError
from server.brain.test_runtime import MODEL, RATES
from server.brain.testing_timers import ManualTimers
from server.brain.test_session import FIXTURE_TIMEOUT_S


def start(**usage): return {'type':'message_start','message':{'usage':usage}}
def text(value): return {'type':'content_block_delta','delta':{'type':'text_delta','text':value}}
def wire(event): return ('data: '+json.dumps(event,ensure_ascii=False)+'\n\n').encode()


class ControlledSSE(httpx.AsyncByteStream):
    def __init__(self, initial=(), tail=()):
        self.initial, self.tail = initial, tail
        self.waiting, self.release = asyncio.Event(), asyncio.Event()
        self.closed = False
        self.closed_event = asyncio.Event()
    async def __aiter__(self):
        for event in self.initial: yield wire(event)
        self.waiting.set()
        await self.release.wait()
        for event in self.tail: yield wire(event)
        yield wire({'type':'message_stop'})
    async def aclose(self):
        self.closed = True
        self.closed_event.set()


class CancellationCostTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger=BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3')
        self.trace=[]; self.output=[]; self.bodies=[]; self.engines=[]; self.clients=[]
        self.policy=Policy(hedge_enabled=False,total_turn_timeout_s=2)
    async def asyncTearDown(self):
        for body in self.bodies: body.release.set()
        for engine in self.engines:
            await asyncio.wait_for(engine.wait_drained(),FIXTURE_TIMEOUT_S)
            await engine.aclose()
        for client in self.clients: await client.aclose()
    def engine(self, bodies, *, policy=None, handler=None):
        self.bodies.extend(bodies)
        queue=iter(bodies)
        async def response(request):
            return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=next(queue))
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler or response))
        self.clients.append(client)
        engine=BrainEngine(AsyncProvider(client=client,key_reader=lambda:'fixture'),self.ledger,RATES,
                           policy or self.policy,trace=self.trace.append)
        self.engines.append(engine)
        return engine
    async def output_text(self, delta): self.output.append(delta)
    async def begin(self, engine, body):
        task=asyncio.create_task(engine.generate('fixture',on_text=self.output_text))
        await asyncio.wait_for(body.waiting.wait(),FIXTURE_TIMEOUT_S)
        return task
    async def cancel(self, task):
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
    def ends(self): return [e for e in self.trace if e['type']=='attempt_end']

    async def test_cancel_drops_output_drains_final_usage_without_closing(self):
        body=ControlledSSE([start(input_tokens=100,output_tokens=0)],
            [text('secret late output'),{'type':'message_delta','usage':{'output_tokens':20}}])
        engine=self.engine([body]); task=await self.begin(engine,body)
        await self.cancel(task)
        self.assertFalse(body.closed); self.assertFalse(engine.busy)
        self.assertEqual(len(engine.draining),1)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],20)
        body.release.set(); await engine.wait_drained()
        self.assertFalse(self.output); self.assertTrue(body.closed)
        self.assertEqual(self.ends()[0]['usage']['output_tokens'],20)
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],.65)
        self.assertNotIn('secret late',json.dumps(self.trace))

    async def test_hedge_loser_drains_and_new_turn_can_start(self):
        loser=ControlledSSE([start(input_tokens=300)], [{'type':'message_delta','usage':{'output_tokens':20}}])
        winner=ControlledSSE([start(input_tokens=200),text('win'),{'type':'message_delta','usage':{'output_tokens':2}}])
        winner.release.set()
        next_turn=ControlledSSE([start(input_tokens=10),text('next'),{'type':'message_delta','usage':{'output_tokens':1}}])
        next_turn.release.set()
        engine=self.engine([loser,winner,next_turn],policy=replace(self.policy,hedge_enabled=True,light_hedge_after_s=.02))
        result=await engine.generate('fixture',on_text=self.output_text)
        self.assertTrue(result.hedged); self.assertFalse(loser.closed)
        self.assertEqual(self.output,['win'])
        await engine.generate('next',on_text=self.output_text,policy=replace(engine.policy,hedge_enabled=False))
        self.assertEqual(self.output,['win','next'])
        loser.release.set(); await engine.wait_drained()
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],2.03125)
        self.assertEqual(next(e for e in self.ends() if e.get('discard_reason')=='hedge_lost')['usage']['output_tokens'],20)

    async def test_zero_input_fallback_but_real_cache_usage_preserved(self):
        for usage, expected in [({'input_tokens':0},263),({'input_tokens':0,'cache_read_input_tokens':100},0)]:
            body=ControlledSSE([start(**usage)],[{'type':'message_delta','usage':{'output_tokens':3}}])
            engine=self.engine([body]); task=await self.begin(engine,body)
            await self.cancel(task); body.release.set(); await engine.wait_drained()
            end=self.ends()[-1]
            self.assertEqual(end['usage']['input_tokens'],expected)
            if expected:self.assertEqual(end['usage_basis']['input_source'],'request_bound_zero_usage')
            else:self.assertEqual(end['usage']['cache_read_tokens'],100)
            self.assertGreater(float(end['cost']['vnd']),0)

    async def test_first_text_and_total_deadline_only_detach(self):
        for policy, error in [(replace(self.policy,attempt_first_text_timeout_s=.02),'first_text_timeout'),
                              (replace(self.policy,total_turn_timeout_s=.02),'total_turn_timeout')]:
            body=ControlledSSE([start(input_tokens=100)],[{'type':'message_delta','usage':{'output_tokens':2}}])
            engine=self.engine([body],policy=policy);engine.timers=ManualTimers()
            task=await self.begin(engine,body)
            while not any(at==.02 for at,_ in engine.timers.waiters): await asyncio.sleep(0)
            engine.timers.advance(.021)
            with self.assertRaisesRegex(ProviderError,error): await asyncio.wait_for(task,FIXTURE_TIMEOUT_S)
            self.assertFalse(body.closed)
            body.release.set(); await engine.wait_drained()
            self.assertEqual(self.ends()[-1]['usage']['output_tokens'],2)

    async def test_no_headers_timeout_keeps_full_unknown(self):
        async def handler(request): await asyncio.Future()
        engine=self.engine([],policy=replace(self.policy,header_timeout_s=.02),handler=handler)
        with self.assertRaisesRegex(ProviderError,'header_timeout'):
            await engine.generate('fixture',on_text=self.output_text)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],20)
        self.assertIsNone(self.ends()[0]['cost'])

    async def test_idle_and_drain_deadline_keep_unknown_and_warning(self):
        for policy, code in [(replace(self.policy,stream_idle_timeout_s=.02),'stream_idle_timeout'),
                             (replace(self.policy,drain_timeout_s=.02),'drain_90s')]:
            body=ControlledSSE([start(input_tokens=100)])
            engine=self.engine([body],policy=policy); task=await self.begin(engine,body)
            await self.cancel(task); await asyncio.wait_for(engine.wait_drained(),FIXTURE_TIMEOUT_S)
            self.assertTrue(body.closed)
            self.assertEqual(self.ends()[-1]['outcome'],code)
            warning=next(e for e in reversed(self.trace) if e['type']=='drain_warning')
            self.assertEqual(warning['level'],'WARNING')
            self.assertEqual(warning['reason'],'idle_30s' if code=='stream_idle_timeout' else code)
            self.assertEqual(warning['request_id'],warning['attempt_id'])
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],40)

    async def test_capacity_evicts_oldest_not_new_foreground(self):
        bodies=[ControlledSSE([start(input_tokens=100)]) for _ in range(5)]
        engine=self.engine(bodies)
        for body in bodies:
            await self.cancel(await self.begin(engine,body))
        self.assertEqual(len(engine.draining),4)
        await asyncio.wait_for(bodies[0].closed_event.wait(),FIXTURE_TIMEOUT_S)
        self.assertTrue(bodies[0].closed)
        self.assertTrue(all(not b.closed for b in bodies[1:]))
        self.assertEqual(next(e for e in self.trace if e['type']=='drain_warning')['reason'],'pool_full')

    async def test_close_session_defers_provider_close_until_drain(self):
        body=ControlledSSE([start(input_tokens=100)],[{'type':'message_delta','usage':{'output_tokens':2}}])
        engine=self.engine([body]); closed=asyncio.Event()
        async def close(): closed.set()
        engine.provider.aclose=close
        task=await self.begin(engine,body); await self.cancel(task)
        await engine.aclose()
        self.assertFalse(closed.is_set()); self.assertFalse(body.closed)
        body.release.set(); await asyncio.wait_for(closed.wait(),FIXTURE_TIMEOUT_S)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)


    async def test_four_drains_allow_two_more_foreground_http(self):
        bodies=[ControlledSSE([start(input_tokens=100)],[{'type':'message_delta','usage':{'output_tokens':1}}]) for _ in range(6)]
        engine=self.engine(bodies)
        for body in bodies[:4]: await self.cancel(await self.begin(engine,body))
        engine.policy=replace(engine.policy,hedge_enabled=True,light_hedge_after_s=.02)
        task=await self.begin(engine,bodies[4])
        await asyncio.wait_for(bodies[5].waiting.wait(),FIXTURE_TIMEOUT_S)
        self.assertEqual(len(engine.draining),4)
        self.assertEqual(len(engine.pending),6)
        self.assertTrue(all(not body.closed for body in bodies))
        await self.cancel(task)
        self.assertLessEqual(len(engine.draining),4)
        self.assertTrue(bodies[0].closed and bodies[1].closed)

    async def test_idle_deadline_refreshes_on_bytes_without_sse_line(self):
        class Heartbeat(httpx.AsyncByteStream):
            closed=False
            async def __aiter__(self):
                # Mỗi chunk là byte, không có newline tới cuối; tổng thời gian > idle.
                for chunk in [b':',b'p',b'i',b'n',b'g',b'\n\n']:
                    yield chunk
                    await asyncio.sleep(.01)
                yield wire(start(input_tokens=10))
                yield wire(text('ok'))
                yield wire({'type':'message_delta','usage':{'output_tokens':1}})
                yield wire({'type':'message_stop'})
            async def aclose(self): self.closed=True
        body=Heartbeat()
        async def handler(request): return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=body)
        engine=self.engine([],policy=replace(self.policy,stream_idle_timeout_s=.04),handler=handler)
        result=await engine.generate('fixture',on_text=self.output_text)
        self.assertEqual(result.text,'ok')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        self.assertTrue(body.closed)

    async def test_message_stop_does_not_close_before_physical_eof(self):
        body=ControlledSSE([start(input_tokens=100),text('ok'),
                           {'type':'message_delta','usage':{'output_tokens':2}}, {'type':'message_stop'}])
        engine=self.engine([body]); task=await self.begin(engine,body)
        self.assertFalse(task.done()); self.assertFalse(body.closed)
        await self.cancel(task)
        self.assertFalse(body.closed)
        body.release.set(); await engine.wait_drained()
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)

    async def test_invalid_sse_is_drained_without_fourth_early_close_reason(self):
        body=ControlledSSE([start(input_tokens=-1),text('must not forward')])
        engine=self.engine([body]); task=await self.begin(engine,body)
        self.assertFalse(body.closed)
        await self.cancel(task)
        self.assertFalse(body.closed); self.assertFalse(self.output)
        body.release.set(); await engine.wait_drained()
        self.assertEqual(self.ends()[0]['outcome'],'invalid_sse')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],20)
        self.assertFalse([e for e in self.trace if e['type']=='drain_warning'])
