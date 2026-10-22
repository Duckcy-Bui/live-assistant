"""T4.25: SSE HTTP giả + engine/ledger thật; không đọc key hoặc gọi mạng."""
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


class PausedSSE(httpx.AsyncByteStream):
    def __init__(self, events):
        self.events=events
        self.waiting=asyncio.Event()
        self.closed=False
    async def __aiter__(self):
        for event in self.events:
            yield ('data: '+json.dumps(event,ensure_ascii=False)+'\n\n').encode()
        self.waiting.set()
        await asyncio.Future()
    async def aclose(self): self.closed=True


def start(**usage): return {'type':'message_start','message':{'usage':usage}}
def text(value): return {'type':'content_block_delta','delta':{'type':'text_delta','text':value}}


class CancellationCostTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger=BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3')
        self.trace=[]
        self.policy=Policy(hedge_enabled=False,total_turn_timeout_s=2)

    async def run_cancel(self,events,*,policy=None,timeout=False):
        body=PausedSSE(events)
        async def handler(request):
            return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=body)
        async def output(delta): pass
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider=AsyncProvider(client=client,key_reader=lambda:'fixture-not-a-key')
            engine=BrainEngine(provider,self.ledger,RATES,policy or self.policy,trace=self.trace.append)
            task=asyncio.create_task(engine.generate('fixture',on_text=output))
            await asyncio.wait_for(body.waiting.wait(),1)
            if timeout:
                with self.assertRaisesRegex(ProviderError,'total_turn_timeout|first_text_timeout'): await task
            else:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError): await task
            self.assertFalse(engine.busy)
        self.assertTrue(body.closed)
        snapshot=self.ledger.snapshot()
        self.assertEqual(snapshot['unknown_vnd'],0)
        self.assertTrue(all(r['status']=='estimated' for r in snapshot['requests'].values()))
        return [e for e in self.trace if e['type']=='attempt_end'][-1]

    async def test_input_without_output_at_message_start_is_available_before_cancel(self):
        end=await self.run_cancel([start(input_tokens=1000)])
        self.assertEqual(end['usage']['input_tokens'],1000)
        self.assertEqual(end['usage']['output_tokens'],0)
        self.assertEqual(end['usage_basis']['input_source'],'usage')
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],3.25)

    async def test_cancel_after_text_estimates_unicode_bytes_without_recording_content(self):
        # 12 UTF-8 bytes -> 4 estimated tokens, independent of chunk boundaries.
        end=await self.run_cancel([start(input_tokens=100,output_tokens=1),text('áá'),text('áááá')])
        self.assertEqual(end['output_bytes'],12)
        self.assertEqual(end['usage']['output_tokens'],4)
        self.assertEqual(end['usage_basis']['output_source'],'stream_utf8_div3')
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],.39)
        self.assertNotIn('áá',json.dumps(self.trace,ensure_ascii=False))

    async def test_last_cumulative_usage_wins_without_message_stop_and_cache_not_doubled(self):
        end=await self.run_cancel([start(input_tokens=100,output_tokens=1,
            cache_read_input_tokens=20,cache_creation_input_tokens=30),text('Một câu dài bất kỳ.'),
            {'type':'message_delta','usage':{'output_tokens':7}}])
        self.assertEqual(end['usage'],dict(input_tokens=100,output_tokens=7,cache_read_tokens=20,cache_write_tokens=30))
        self.assertEqual(end['usage_basis']['output_source'],'usage')
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],.567125)

    async def test_before_usage_uses_request_input_only_not_max_output_reservation(self):
        end=await self.run_cancel([{'type':'ping'}])
        self.assertEqual(end['usage'],dict(input_tokens=263,output_tokens=0,cache_read_tokens=0,cache_write_tokens=0))
        self.assertEqual(end['usage_basis']['input_source'],'request_bound')
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],.85475)

    async def test_total_deadline_settles_text_received(self):
        end=await self.run_cancel([start(input_tokens=100),text('abc')],
            policy=replace(self.policy,total_turn_timeout_s=.1),timeout=True)
        self.assertEqual(end['usage']['output_tokens'],1)
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],.34125)

    async def test_first_text_timeout_settles_reported_input(self):
        end=await self.run_cancel([start(input_tokens=100)],
            policy=replace(self.policy,attempt_first_text_timeout_s=.1),timeout=True)
        self.assertEqual(end['outcome'],'first_text_timeout')
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],.325)

    async def test_hedge_loser_uses_own_usage(self):
        first=PausedSSE([start(input_tokens=300)])
        calls=0
        async def handler(request):
            nonlocal calls
            calls+=1
            if calls==1:
                return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=first)
            payload=[start(input_tokens=200,output_tokens=1),text('win'),
                {'type':'message_delta','usage':{'output_tokens':2}},{'type':'message_stop'}]
            return httpx.Response(200,headers={'content-type':'text/event-stream'},
                content=''.join('data: '+json.dumps(e)+'\n\n' for e in payload))
        chunks=[]
        async def output(delta): chunks.append(delta)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            engine=BrainEngine(AsyncProvider(client=client,key_reader=lambda:'fixture'),self.ledger,RATES,
                replace(self.policy,hedge_enabled=True,light_hedge_after_s=.03),trace=self.trace.append)
            result=await engine.generate('fixture',on_text=output)
        self.assertTrue(result.hedged)
        self.assertEqual(chunks,['win'])
        self.assertTrue(first.closed)
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'],1.6575)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        loser=next(e for e in self.trace if e.get('outcome')=='cancelled')
        self.assertEqual(loser['usage']['input_tokens'],300)
