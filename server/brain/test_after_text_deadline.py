"""L-44/L-25: clock giả, HTTP SSE/ACK giả; engine/provider/parser/ledger/session thật."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import httpx

from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine, Policy, Timers
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError
from server.brain.test_cancel_cost import start, text, wire
from server.brain.test_runtime import MODEL, RATES
from server.brain import test_session as fixtures
from server.brain.testing_timers import ManualTimers


async def until(predicate):
    # Chờ cả I/O SQLite qua worker thread; 30s chỉ là chốt chống test treo.
    # Đồng hồ nghiệp vụ không tiến trong khi chờ và không phụ thuộc thời gian này.
    # Census lô5: giữ nhịp poll1ms để worker SQLite có CPU; không phải deadline nghiệp vụ.
    async with asyncio.timeout(30):
        while not predicate(): await asyncio.sleep(.001)


class QueuedSSE(httpx.AsyncByteStream):
    def __init__(self):
        self.queue=asyncio.Queue();self.closed=False
    def send(self,event): self.queue.put_nowait(wire(event))
    def finish(self):
        self.send({'type':'message_delta','usage':{'output_tokens':117}})
        self.send({'type':'message_stop'})
        self.queue.put_nowait(None)
    async def __aiter__(self):
        while (chunk:=await self.queue.get()) is not None: yield chunk
    async def aclose(self): self.closed=True


class HttpFixture:
    def __init__(self,timers,*,primary_no_header=False):
        self.timers=timers;self.calls=[];self.bodies=[]
        async def response(request):
            index=len(self.calls);self.calls.append(timers.now)
            if index==0 and primary_no_header: await asyncio.Future()
            body=QueuedSSE();self.bodies.append(body)
            body.send(start(input_tokens=100,output_tokens=0))
            return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=body)
        self.client=httpx.AsyncClient(transport=httpx.MockTransport(response))
        self.provider=AsyncProvider(client=self.client,key_reader=lambda:'fixture',timeout_factory=timers.timeout)
    async def finish(self,engine):
        for body in self.bodies:
            if not body.closed: body.finish()
        # Cleanup cả test thất bại trước khi header/clock giả kịp tiến.
        for _ in range(20):await asyncio.sleep(0)
        self.timers.advance(1000)
        await engine.wait_drained()
        await self.client.aclose()


class ProductionClockTests(unittest.IsolatedAsyncioTestCase):
    async def test_rescheduled_deadline_uses_loop_clock_with_different_epoch(self):
        loop = asyncio.get_running_loop()
        # Event loop có quyền dùng gốc thời gian khác time.monotonic().
        loop_now = time.monotonic() + 10000
        with patch.object(loop, 'time', return_value=loop_now):
            async with Timers.timeout(None) as deadline:
                deadline.reschedule(Timers.monotonic() + 30)
                self.assertEqual(deadline.when() - loop.time(), 30)


class AfterTextDeadlineTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger=BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3')
        self.timers=ManualTimers();self.output=[];self.trace=[]
    async def asyncTearDown(self):
        if not self.task.done():
            self.task.cancel()
            await asyncio.gather(self.task,return_exceptions=True)
        await self.http.finish(self.engine)
    def begin(self,*,primary_no_header=False,policy=None):
        self.http=HttpFixture(self.timers,primary_no_header=primary_no_header)
        self.engine=BrainEngine(self.http.provider,self.ledger,RATES,policy or Policy(),
            timers=self.timers,trace=self.trace.append)
        async def on_text(value):self.output.append(value)
        self.task=asyncio.create_task(self.engine.generate('fixture',on_text=on_text))
        return self.task
    async def step(self,at):
        self.timers.advance(at-self.timers.now)
        for _ in range(50):await asyncio.sleep(0)
    async def selected(self,body,value='Đầu câu. '):
        body.send(text(value))
        await until(lambda:bool(self.output))
        for _ in range(20):await asyncio.sleep(0)

    async def test_g05a_header_timeout_hedge_text_9_7_eof_12_5(self):
        task=self.begin(primary_no_header=True)
        await until(lambda:len(self.http.calls)==1)
        await self.step(3.9)
        await until(lambda:len(self.http.calls)==2)
        self.assertEqual(self.http.calls,[0,3.9])
        await self.step(8.01)
        self.assertTrue(any(e.get('outcome')=='header_timeout' for e in self.trace))
        await self.step(9.7);body=self.http.bodies[0]
        await self.selected(body)
        await self.step(12.1)
        self.assertFalse(task.done());self.assertFalse(body.closed)
        await self.step(12.5);body.send(text('Cuối câu.'));body.finish()
        result=await task
        self.assertEqual(result.text,'Đầu câu. Cuối câu.')
        self.assertEqual(result.attempts[1]['state'],'complete')
        self.assertEqual(result.attempts[0]['state'],'header_timeout')
        self.assertEqual(len(result.attempts),2)
        self.assertFalse(result.attempts[1].get('discard_reason'))
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],20+2.22625)

    async def test_idle_after_first_text_is_still_provider_error(self):
        task=self.begin(policy=Policy(hedge_enabled=False,stream_idle_timeout_s=2))
        await until(lambda:bool(self.http.bodies))
        await self.step(1);await self.selected(self.http.bodies[0])
        await self.step(3.01)
        with self.assertRaisesRegex(ProviderError,'^stream_idle_timeout$'):await task
        self.assertTrue(self.http.bodies[0].closed)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],20)
        self.assertTrue(any(e.get('reason')=='idle_30s' for e in self.trace))

    async def test_no_text_at_12_still_total_deadline(self):
        # Admission hedge chậm: gửi t=5, deadline chữ riêng t=13; tổng vẫn t=12.
        reserve=self.ledger.reserve_hedge
        async def delayed_reserve(*args, **kwargs):
            await self.timers.sleep(1.1)
            return await reserve(*args, **kwargs)
        self.ledger.reserve_hedge=delayed_reserve
        task=self.begin(primary_no_header=True)
        await until(lambda:bool(self.http.calls))
        await self.step(3.9);await self.step(5)
        await until(lambda:len(self.http.calls)==2)
        self.assertEqual(self.http.calls,[0,5])
        await self.step(8.01);await self.step(12)
        with self.assertRaisesRegex(ProviderError,'^total_turn_timeout$'):await task
        self.assertFalse(self.http.bodies[0].closed)
        self.assertEqual(len(self.engine.draining),1)
        self.assertFalse(self.output)

    async def test_after_text_cap_30_detaches_and_still_settles_late_usage(self):
        task=self.begin(policy=Policy(hedge_enabled=False))
        await until(lambda:bool(self.http.bodies))
        await self.step(1);body=self.http.bodies[0];await self.selected(body)
        await self.step(29.9);self.assertFalse(task.done())
        await self.step(30)
        with self.assertRaisesRegex(ProviderError,'^total_after_text_timeout$'):await task
        self.assertFalse(body.closed);self.assertFalse(self.engine.busy)
        self.assertEqual(len(self.engine.draining),1)
        body.send(text('Chữ muộn không phát.'));body.finish();await self.engine.wait_drained()
        self.assertEqual(self.output,['Đầu câu. '])
        self.assertTrue(body.closed)
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],2.22625)

    async def test_hedge_cap_from_winning_request_not_generation_or_first_text(self):
        task=self.begin(primary_no_header=True)
        await until(lambda:bool(self.http.calls))
        await self.step(3.9);await until(lambda:len(self.http.calls)==2)
        await self.step(8.01);await self.step(9.7)
        await self.selected(self.http.bodies[0])
        await self.step(30.1);self.assertFalse(task.done())
        await self.step(33.9)
        with self.assertRaisesRegex(ProviderError,'^total_after_text_timeout$'):await task
        self.assertFalse(self.http.bodies[0].closed)


class DraftDeadlineTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.SessionTests.setUp
    partial=fixtures.SessionTests.partial
    async def asyncSetUp(self):
        await fixtures.SessionTests.asyncSetUp(self)
        self.engine.policy=Policy(hedge_enabled=False)
        self.timers=self.engine.timers=ManualTimers()
        self.http=HttpFixture(self.timers)
        self.engine.provider=self.http.provider
        self.ctx.controls['vision']='off'
    async def asyncTearDown(self):
        await self.brain.close()
        await self.http.finish(self.engine)
    async def step(self,at):
        self.timers.advance(at-self.timers.now)
        for _ in range(50):await asyncio.sleep(0)
    async def start_draft(self):
        p=self.partial();await self.brain.on_voice_event(p)
        await until(lambda:bool(self.http.bodies))
        await self.step(2.94)
        self.http.bodies[0].send(text('Câu đầu. '))
        await until(lambda:self.brain.draft.first_text_ms is not None)
        self.assertFalse(self.voice.outputs)
        return p
    async def promote(self,p,at):
        await self.step(at)
        await self.brain.on_voice_event({**p,'type':'user.utterance',
            'turn_final_ms':time.time()*1000,'from_partial_revision':p['revision']})
        for _ in range(20):await asyncio.sleep(0)

    async def test_n01_draft_text_before_promote_completes_at_12_8(self):
        p=await self.start_draft();await self.promote(p,4.067)
        await self.step(12.1)
        self.assertFalse(self.brain.draft.task.done())
        await self.step(12.8)
        body=self.http.bodies[0];body.send(text('Câu cuối.'));body.finish()
        await self.brain.draft.task
        self.assertIsNone(self.brain.draft.error)
        self.assertEqual(self.brain.draft.result.text,'Câu đầu. Câu cuối.')
        self.assertEqual(''.join(m['delta'] for m in self.ctx.messages if m['type']=='assistant_text'),'Câu đầu. Câu cuối.')
        self.assertFalse([m for m in self.ctx.messages if m.get('code')=='provider_error'])
        self.assertEqual(len(self.http.calls),1)

    async def test_l25_no_audio_12_after_final_cancels_output_but_drains(self):
        p=await self.start_draft();await self.promote(p,4)
        draft=self.brain.draft
        watchdog=draft.audio_watchdog
        await self.step(15.9);self.assertFalse(draft.task.done())
        await self.step(16.01)
        with self.assertRaises(asyncio.CancelledError):await draft.task
        await watchdog  # Notice được gửi sau khi watchdog chờ _cancel kết thúc.
        self.assertEqual(draft.cancel_reason,'final_audio_timeout')
        self.assertTrue(self.voice.streams[-1].cancelled)
        self.assertTrue([m for m in self.ctx.messages if m.get('code')=='provider_error'])
        body=self.http.bodies[0];self.assertFalse(body.closed)
        before=[m for m in self.ctx.messages if m['type']=='assistant_text']
        body.send(text('Không phát phần này.'));body.finish();await self.engine.wait_drained()
        self.assertEqual([m for m in self.ctx.messages if m['type']=='assistant_text'],before)
        self.assertTrue(body.closed)

    async def test_promote_does_not_restart_absolute_after_text_cap(self):
        p=await self.start_draft();await self.promote(p,20)
        # Mô phỏng ACK audio: L25 không cắt, nên chỉ còn trần request t=30.
        self.voice.streams[-1].timing['playback_start_ms']=time.time()*1000
        await self.step(29.9);self.assertFalse(self.brain.draft.task.done())
        await self.step(30);await self.brain.draft.task
        self.assertEqual(self.brain.draft.error,'total_after_text_timeout')
        self.assertFalse(self.http.bodies[0].closed)
