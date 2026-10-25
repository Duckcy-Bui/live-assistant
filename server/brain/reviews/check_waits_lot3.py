"""Source/CPU: 5 file, chỉ watchdog fixture; không dựng provider/kho thật."""
import ast,asyncio,copy,json,os,subprocess,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3]
BASE='e0d76c99'
FILES=['test_finish_reason.py','test_t4100_review.py','test_observe_cursor.py','test_tts_request_metadata.py','test_t570_stop.py']

def source():
 rows=[]
 for name in FILES:
  path='server/brain/'+name
  before=ast.parse(subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT,text=True))
  after=ast.parse((ROOT/path).read_text())
  after.body=[n for n in after.body if not (isinstance(n,ast.ImportFrom) and n.module=='server.brain.test_session' and [v.name for v in n.names]==['FIXTURE_TIMEOUT_S'])]
  oldcalls=[n for n in ast.walk(before) if isinstance(n,ast.Call)]
  newcalls=[n for n in ast.walk(after) if isinstance(n,ast.Call)]
  assert len(oldcalls)==len(newcalls)
  changed=[]
  for a,b in zip(oldcalls,newcalls):
   for i,(x,y) in enumerate(zip(a.args,b.args)):
    if isinstance(y,ast.Name) and y.id=='FIXTURE_TIMEOUT_S':
     assert isinstance(x,ast.Constant) and x.value in (1,2,5)
     assert ast.unparse(a.func) in ('asyncio.wait_for','asyncio.to_thread','finish.wait')
     changed.append({'line':b.lineno,'call':ast.unparse(b.func),'old_guard_s':x.value})
     b.args[i]=copy.deepcopy(x)
  assert ast.dump(before)==ast.dump(after),name
  assertions=sum(isinstance(n,ast.Assert) or (isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr.startswith('assert')) for n in ast.walk(before))
  rows.append({'file':path,'assertions_unchanged':assertions,'watchdogs':changed})
 return rows

async def dynamic():
 from server.brain import test_observe_cursor as m
 advanced=[];finished=[];candidate=asyncio.Event()
 async def begin():candidate.set()
 async def finish():finished.append(True)
 case=NS(engine=NS(),provider=NS(entered=asyncio.Event()),candidate=begin,
  clock=NS(advance=advanced.append,mono=lambda:4),ctx=NS(),meta={},finish=finish)
 task=asyncio.create_task(m.CursorFrameTests.run_with_replacement(case,b'fixture',advance=3))
 try:
  await asyncio.wait_for(candidate.wait(),1);await asyncio.sleep(0)
  assert not task.done() and not advanced and not finished
  case.provider.entered.set();await asyncio.wait_for(task,1)
  assert advanced==[3] and finished==[True] and case.provider.wait.is_set()
 finally:
  task.cancel();await asyncio.gather(task,return_exceptions=True)
 case.provider.entered.clear();advanced.clear();finished.clear()
 with patch.object(m,'FIXTURE_TIMEOUT_S',.02):
  async with asyncio.timeout(1) as outer:
   try:await m.CursorFrameTests.run_with_replacement(case,b'fixture')
   except TimeoutError:assert not outer.expired()
   else:raise AssertionError('missing fixture event accepted')
 assert not advanced and not finished
 return ['provider_entered_barrier_precedes_frame_mutation','missing_event_still_fails_fixture_watchdog']

def main():
 blocked=[]
 private=[Path.home()/'.config/shopaikey',Path('/home/duckcy/work/live-assistant/data'),ROOT/'data']
 def audit(ev,args):
  if ev=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
   p=Path(os.path.abspath(os.fsdecode(args[0])))
   if any(p==q or p.is_relative_to(q) for q in private):blocked.append('private');raise RuntimeError('private')
  if ev in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'}:blocked.append(ev);raise RuntimeError('network')
 sys.addaudithook(audit);sys.path.insert(0,str(ROOT))
 result={'source':source(),'dynamic':asyncio.run(dynamic()),'blocked_attempts':blocked,'scope':'in-process audit; git child only source read'}
 out=Path(sys.argv[1]);out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
