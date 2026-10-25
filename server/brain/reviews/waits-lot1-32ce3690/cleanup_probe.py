import asyncio,json,sys,os
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
blocked=[]
private=[Path.home()/'.config/shopaikey',Path('/home/duckcy/work/live-assistant/data'),Path.cwd()/'data']
def audit(ev,args):
 if ev=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.path.abspath(os.fsdecode(args[0])))
  if any(p==x or p.is_relative_to(x) for x in private):blocked.append('private');raise RuntimeError('private')
 if ev in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'}:blocked.append(ev);raise RuntimeError('network')
sys.addaudithook(audit)
from server.brain.test_probe_t540 import ProbeTests
async def check():
 case=ProbeTests('test_cancelled_delivery_waits_for_physical_eof_before_usage_or_cleanup')
 await case.asyncSetUp()
 original=case.run_probe
 held=[];result=[]
 async def wrapped(*a,**kw):
  held.append(asyncio.current_task())
  value=await original(*a,**kw);result.append(value);return value
 case.run_probe=wrapped
 def fail_at_assertion(value,*a,**kw):raise AssertionError('injected_fixture_failure')
 case.assertTrue=fail_at_assertion
 try:
  try:await case.test_cancelled_delivery_waits_for_physical_eof_before_usage_or_cleanup()
  except AssertionError as e:assert str(e)=='injected_fixture_failure'
  else:raise AssertionError('test swallowed assertion')
  assert len(held)==1 and held[0].done() and not held[0].cancelled()
  assert len(result)==1 and result[0]['state']!='complete'
  assert not (case.root/'api-slot').exists()
  print(json.dumps({'assertion_propagated':True,'owned_task_done':True,'slot_released':True,'blocked_attempts':blocked}))
 finally:case.doCleanups()
asyncio.run(check())
