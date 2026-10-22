"""T4.61: header latency qua HTTP MockTransport và trace allowlist, không nội dung/key."""
import asyncio
from pathlib import Path
import tempfile
import unittest

import httpx

from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError
from server.brain.testing_timers import ManualTimers
from server.brain.test_after_text_deadline import QueuedSSE, until
from server.brain.test_cancel_cost import start, text
from server.brain.test_runtime import MODEL, RATES


class HeaderTimingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent);self.addCleanup(self.tmp.cleanup)
        self.timers=ManualTimers();self.trace=[];self.output=[]
        self.sent=asyncio.Event();self.headers=asyncio.Event();self.body=QueuedSSE()
        self.status=200
        async def response(request):
            self.sent.set();await self.headers.wait()
            return httpx.Response(self.status,headers={'content-type':'text/event-stream','x-private':'DO_NOT_LOG'},stream=self.body)
        self.client=httpx.AsyncClient(transport=httpx.MockTransport(response))
        self.provider=AsyncProvider(client=self.client,key_reader=lambda:'fixture-only',
            timeout_factory=self.timers.timeout,monotonic=self.timers.monotonic)
        self.ledger=BudgetLedger(Path(self.tmp.name)/'ledger')
        self.engine=BrainEngine(self.provider,self.ledger,RATES,Policy(hedge_enabled=False),
            timers=self.timers,trace=self.trace.append)
        self.task=None
    async def asyncTearDown(self):
        if self.task and not self.task.done():
            self.task.cancel();await asyncio.gather(self.task,return_exceptions=True)
        self.headers.set();self.body.finish()
        await self.engine.wait_drained();await self.client.aclose()
    async def begin(self):
        async def output(value):self.output.append(value)
        self.task=asyncio.create_task(self.engine.generate('fixture',on_text=output))
        await self.sent.wait()
        for _ in range(10):await asyncio.sleep(0)
    def end(self):return [e for e in self.trace if e['type']=='attempt_end'][-1]

    async def test_header_is_separate_from_first_text_and_survives_success(self):
        await self.begin();self.timers.advance(2.5);self.headers.set()
        self.body.send(start(input_tokens=100,output_tokens=0))
        for _ in range(30):await asyncio.sleep(0)
        self.assertFalse(self.output)
        self.timers.advance(1.5);self.body.send(text('fixture'));self.body.finish()
        await self.task
        self.assertEqual(self.end()['header_ms'],2500)
        self.assertEqual(self.end()['ttft_ms'],4000)
        self.assertNotIn('DO_NOT_LOG',str(self.trace))

    async def test_no_header_timeout_is_null_not_zero(self):
        await self.begin();self.timers.advance(8.01)
        with self.assertRaises(ProviderError):await self.task
        await self.engine.wait_drained()
        self.assertIsNone(self.end()['header_ms'])
        self.assertEqual(self.end()['outcome'],'header_timeout')

    async def test_non_200_still_records_header_and_zero_is_measured(self):
        self.status=503
        await self.begin();self.headers.set();self.body.finish()
        with self.assertRaisesRegex(ProviderError,'http_503'):await self.task
        self.assertEqual(self.end()['header_ms'],0)

    async def test_discarded_attempt_keeps_header_when_drained(self):
        await self.begin();self.timers.advance(1.25);self.headers.set()
        self.body.send(start(input_tokens=100,output_tokens=0))
        # Chờ parser đã tiêu hết chunk đầu, rồi bỏ output khi stream vẫn còn mở.
        await until(lambda:self.body.queue.empty())
        self.task.cancel()
        with self.assertRaises(asyncio.CancelledError):await self.task
        self.assertFalse(self.body.closed)
        self.body.finish();await self.engine.wait_drained()
        self.assertEqual(self.end()['header_ms'],1250)
        self.assertEqual(self.end()['outcome'],'complete')
        self.assertFalse(self.output)
