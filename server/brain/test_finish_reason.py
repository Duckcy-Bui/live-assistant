"""T5.81 metadata; EOF/settlement and output remain independent of finish reason."""
import asyncio,json,tempfile,unittest
# Watchdog fixture cho Event/task/SQLite dưới tải; không phải hạn nghiệp vụ.
from server.brain.test_session import FIXTURE_TIMEOUT_S
from pathlib import Path
import httpx
from server.brain.providers import parse_stream,termination_reason
from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine,Policy
from server.brain.ledger import BudgetLedger
from server.brain.runtime import OperationalTrace
from server.brain.test_runtime import RATES,MODEL
from server.brain.testing_timers import ManualTimers
from server.brain.test_after_text_deadline import QueuedSSE,until
from server.brain.test_cancel_cost import start,text

def wire(*es):
 return b''.join(b'data: '+(e if isinstance(e,str) else json.dumps(e)).encode()+b'\n\n' for e in es).splitlines(keepends=True)

class ParserTests(unittest.TestCase):
 def test_anthropic_reasons_and_missing(self):
  for reason in ('end_turn','max_tokens','stop_sequence','tool_use','refusal',None):
   with self.subTest(reason=reason):
    es=list(parse_stream(wire({'type':'message_delta','delta':{'stop_reason':reason}},{'type':'message_stop'}),'anthropic'))
    self.assertEqual([e.stop_reason for e in es if e.kind=='finish'],[] if reason is None else [reason])
    self.assertEqual(es[-1].kind,'done')
 def test_openai_reason_with_text_and_final_usage(self):
  es=list(parse_stream(wire({'choices':[{'delta':{'content':'X'},'finish_reason':'length'}]},
   {'choices':[],'usage':{'prompt_tokens':10,'completion_tokens':3}},'[DONE]'),'openai'))
  self.assertEqual([e.finish_reason for e in es if e.kind=='finish'],['length'])
  self.assertEqual(''.join(e.text for e in es),'X');self.assertEqual(es[-2].usage.output_tokens,3)
 def test_arbitrary_content_not_logged(self):
  for value in ('sk-private-fixture-do-not-log',{'secret':'x'},True,123,'end_turn\ntext'):
   with self.subTest(value_type=type(value).__name__):self.assertEqual(termination_reason(value,'anthropic'),'other')

class EngineTests(unittest.IsolatedAsyncioTestCase):
 async def check_stream(self,reason,cancel=False):
  with tempfile.TemporaryDirectory() as d:
   body=QueuedSSE();clock=ManualTimers();events=[];output=[]
   trace_path=Path(d)/'trace.jsonl'
   operational=OperationalTrace(trace_path,group='fixture',pricing_version='fixture')
   def trace(event):
    events.append(event);operational(event)
   async def response(request):return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=body)
   client=httpx.AsyncClient(transport=httpx.MockTransport(response))
   consumed=asyncio.Event()
   class Provider(AsyncProvider):
    async def stream(self,*a,**kw):
     async for ev in super().stream(*a,**kw):
      yield ev
      if ev.kind=='usage' and ev.usage.output_tokens==240:consumed.set()
    stream_with_deadlines=stream
   provider=Provider(client=client,key_reader=lambda:'fixture',timeout_factory=clock.timeout)
   ledger=BudgetLedger(Path(d)/'ledger.sqlite3')
   engine=BrainEngine(provider,ledger,RATES,Policy(hedge_enabled=False),timers=clock,trace=trace)
   async def emit(t):output.append(t)
   task=asyncio.create_task(engine.generate('fixture',on_text=emit))
   try:
    body.send(start(input_tokens=100,output_tokens=0));body.send(text('Chữ. '))
    await until(lambda:bool(output))
    if cancel:
     task.cancel();await asyncio.gather(task,return_exceptions=True)
    body.send({'type':'message_delta','delta':{'stop_reason':reason},'usage':{'output_tokens':240}})
    # Barrier: provider reason+usage consumed but physical EOF is still withheld.
    await asyncio.wait_for(consumed.wait(),FIXTURE_TIMEOUT_S)
    self.assertFalse(any(e['type']=='attempt_end' for e in events))
    self.assertGreater(sum(v['vnd'] for v in ledger.snapshot()['requests'].values() if v['status']=='reserved'),0)
    body.send({'type':'message_delta','usage':{'output_tokens':241}})
    body.send({'type':'message_stop'});body.queue.put_nowait(None)
    if not cancel:await asyncio.wait_for(task,FIXTURE_TIMEOUT_S)
    await asyncio.wait_for(engine.wait_drained(),FIXTURE_TIMEOUT_S)
    ends=[e for e in events if e['type']=='attempt_end'];self.assertEqual(len(ends),1)
    self.assertEqual(ends[0]['stop_reason'],reason);self.assertIsNone(ends[0]['finish_reason'])
    self.assertEqual(ends[0]['usage']['output_tokens'],241)
    saved=[e for e in map(json.loads,trace_path.read_text().splitlines()) if e['type']=='attempt_end']
    self.assertEqual(len(saved),1);self.assertEqual(saved[0]['stop_reason'],reason)
    self.assertIsNone(saved[0]['finish_reason']);self.assertNotIn('Chữ',trace_path.read_text())
    self.assertEqual(sum(v['vnd'] for v in ledger.snapshot()['requests'].values() if v['status']=='reserved'),0)
    self.assertEqual(output,['Chữ. '])
   finally:
    body.queue.put_nowait(None)
    if not task.done():task.cancel()
    await asyncio.gather(task,return_exceptions=True)
    await asyncio.wait_for(engine.wait_drained(),FIXTURE_TIMEOUT_S)
    await engine.aclose();await client.aclose()
 async def test_max_tokens_is_metadata_not_eof_or_text_repair(self):await self.check_stream('max_tokens')
 async def test_cancelled_delivery_records_late_reason_and_usage(self):await self.check_stream('end_turn',True)
 async def test_missing_reason_stays_null(self):await self.check_stream(None)
