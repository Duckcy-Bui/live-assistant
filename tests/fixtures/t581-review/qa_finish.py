import asyncio, json, tempfile, unittest
from pathlib import Path
import httpx
from server.brain.providers import StreamEvent, Usage, termination_reason
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.testing_timers import ManualTimers
from server.brain.test_runtime import MODEL, RATES
from server.brain.test_after_text_deadline import QueuedSSE, until
from server.brain.test_cancel_cost import start, text
from server.brain.async_provider import AsyncProvider
from server.brain.runtime import OperationalTrace

class Normalization(unittest.TestCase):
    def test_closed_codes_and_invalid_values(self):
        for protocol,allowed in [('anthropic',{'end_turn','max_tokens','stop_sequence','tool_use','pause_turn','refusal','model_context_window_exceeded'}),
                                 ('openai',{'stop','length','tool_calls','content_filter','function_call'})]:
            for value in allowed:self.assertEqual(termination_reason(value,protocol),value)
            for value in [True,12,{},['max_tokens'],'fixture secret text','max_tokens\n']:
                self.assertEqual(termination_reason(value,protocol),'other')
            self.assertIsNone(termination_reason(None,protocol))

class Flow(unittest.IsolatedAsyncioTestCase):
    async def test_async_reason_not_eof_and_arbitrary_content_filtered(self):
        body=QueuedSSE();seen=[];finish=asyncio.Event();clock=ManualTimers()
        async def reply(request):return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=body)
        async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
            provider=AsyncProvider(client=client,key_reader=lambda:'fixture',timeout_factory=clock.timeout)
            async def consume():
                async for event in provider.stream(MODEL,'fixture'):
                    seen.append(event)
                    if event.kind=='finish':finish.set()
            task=asyncio.create_task(consume())
            try:
                body.send(start(input_tokens=100,output_tokens=0));body.send(text('fixture'))
                body.send({'type':'message_delta','delta':{'stop_reason':'OWNER_SENTINEL_NOT_ALLOWED'},'usage':{'output_tokens':10}})
                await asyncio.wait_for(finish.wait(),5)
                self.assertFalse(task.done());self.assertEqual([e.stop_reason for e in seen if e.kind=='finish'],['other'])
                body.send({'type':'message_delta','usage':{'output_tokens':17}})
                body.send({'type':'message_stop'})
                # Even provider message_stop is not physical EOF for live AsyncProvider.
                await asyncio.sleep(0);self.assertFalse(task.done())
                body.queue.put_nowait(None);await asyncio.wait_for(task,5)
                self.assertEqual(seen[-1].kind,'done')
                self.assertEqual([e.usage.output_tokens for e in seen if e.kind=='usage'][-1],17)
                self.assertNotIn('OWNER_SENTINEL',repr(seen))
            finally:
                body.queue.put_nowait(None)
                if not task.done():task.cancel()
                await asyncio.gather(task,return_exceptions=True)

    async def test_losing_attempt_keeps_own_late_reason(self):
        class Provider:
            def __init__(self):self.calls=0;self.release=asyncio.Event()
            async def stream(self,*args,**kwargs):
                index=self.calls;self.calls+=1
                if index==0:await self.release.wait()
                yield StreamEvent('text',text='P' if index==0 else 'H')
                yield StreamEvent('finish',stop_reason='PRIVATE_NOT_ALLOWED' if index==0 else 'end_turn')
                yield StreamEvent('usage',usage=Usage(100,10))
                yield StreamEvent('done')
            async def aclose(self):pass
        p=Provider();clock=ManualTimers();events=[];output=[]
        with tempfile.TemporaryDirectory() as d:
            ledger=BudgetLedger(Path(d)/'ledger')
            trace=OperationalTrace(Path(d)/'trace',group='fake',pricing_version='fake')
            def emit_trace(e):events.append(e);trace(e)
            engine=BrainEngine(p,ledger,RATES,Policy(hedge_enabled=True,light_hedge_after_s=1),timers=clock,trace=emit_trace)
            async def emit(t):output.append(t)
            task=asyncio.create_task(engine.generate('fixture',on_text=emit))
            try:
                await until(lambda:p.calls==1);clock.advance(1.01)
                result=await asyncio.wait_for(task,5)
                self.assertEqual(output,['H']);p.release.set();await asyncio.wait_for(engine.wait_drained(),5)
                rows={r['source']:r for r in result.attempts}
                self.assertEqual(rows['primary']['stop_reason'],'other');self.assertEqual(rows['hedge']['stop_reason'],'end_turn')
                self.assertEqual(len([e for e in events if e['type']=='attempt_end']),2)
                self.assertNotIn('PRIVATE_NOT_ALLOWED',(Path(d)/'trace').read_text())
                self.assertFalse(any(r['status']=='reserved' for r in ledger.snapshot()['requests'].values()))
            finally:
                p.release.set()
                if not task.done():task.cancel()
                await asyncio.gather(task,return_exceptions=True)
                await engine.wait_drained();await engine.aclose()
