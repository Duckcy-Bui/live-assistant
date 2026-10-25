"""QA read-only assertion diff and L27 fixture path spy, no production edits."""
import ast,collections,json,subprocess
from pathlib import Path
import pytest
ROOT=Path('/tmp/laqa-t584-88ffba3');REV='88ffba35781df7239f57bab83a6545caf37d4104'
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args],text=True)
def assertions(text):
 out={}
 class V(ast.NodeVisitor):
  def __init__(self):self.ctx=[]
  def visit_FunctionDef(self,n):self.ctx.append(n.name);self.generic_visit(n);self.ctx.pop()
  visit_AsyncFunctionDef=visit_FunctionDef
  def visit_Assert(self,n):out.setdefault('.'.join(self.ctx),[]).append(ast.unparse(n.test))
 V().visit(ast.parse(text));return out

def test_assertion_scope_and_business_assertions_preserved():
 files=git('diff','--name-only',REV+'^',REV).splitlines();assert all(f.startswith('server/voice/tests/') for f in files)
 before=set(git('ls-tree','-r','--name-only',REV+'^').splitlines());changes=[];total=[0,0]
 allowed={('test_bridge.py','run_app'),('test_cap_audio.py','test_cancel_start_closes_store_opened_in_thread.go'),('test_cap_audio.py','test_cancel_save_drains_thread_before_close_fd.go'),('test_cap_audio.py','test_repeated_cancel_save_and_close_never_close_before_thread_finished.go.slow'),('test_cap_audio.py','test_repeated_cancel_save_and_close_never_close_before_thread_finished.go'),('test_cap_audio.py','test_repeated_cancel_start_closes_late_result.__init__'),('test_cap_audio.py','test_repeated_cancel_start_closes_late_result.go'),('test_vieneu_local.py','test_start_cleans_stale_worker_same_socket'),('test_vieneu_local.py','test_cleanup_orphans_in_default_dir_only_when_parent_dead')}
 for f in files:
  if not f.endswith('.py'):continue
  a=assertions(git('show',REV+'^:'+f) if f in before else '');b=assertions(git('show',REV+':'+f))
  total[0]+=sum(map(len,a.values()));total[1]+=sum(map(len,b.values()))
  for fn in a.keys()|b.keys():
   ca=collections.Counter(a.get(fn,[]));cb=collections.Counter(b.get(fn,[]));rem=list((ca-cb).elements());add=list((cb-ca).elements())
   if rem:assert (Path(f).name,fn) in allowed,(f,fn,rem)
   if rem or add:changes.append({'file':f,'function':fn,'removed':rem,'added':add})
 assert total==[646,656]
 out={'revision':REV,'base':git('rev-parse',REV+'^').strip(),'assert_counts':total,'changes':changes,'note':'removed assertions manually classified as fixture startup/thread/process waits; timed behavioral assertions unchanged'}
 Path('/home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/t584-review/assert-diff.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')

def test_l27_real_retry_path_with_positive_fake_price(monkeypatch):
 from server.voice.tests import test_speaker as S
 logs=[];results=[];synth=[]
 reserve=S.TurnGate.reserve;promote=S.TurnGate.promote;originalrun=S.run;engine=S.SlowFake.synth
 async def spy(self,rid,upper):
  ok=await reserve(self,rid,upper);logs.append({'upper':upper,'allowed':ok,'day_mode':self.day_mode});return ok
 def day(self):logs.append({'gate_switch':True});return promote(self)
 async def eng(self,*args,**kwargs):
  synth.append(True)
  async for chunk in engine(self,*args,**kwargs):yield chunk
 def run(coro):r=originalrun(coro);results.append(r);return r
 monkeypatch.setattr(S.TurnGate,'reserve',spy);monkeypatch.setattr(S.TurnGate,'promote',day);monkeypatch.setattr(S.SlowFake,'synth',eng);monkeypatch.setattr(S,'run',run)
 S.test_l27_promote_before_gate_switch_still_retries()
 calls=[r for r in logs if 'upper' in r]
 assert [r['upper'] for r in calls]==[1.0,1.0,1.0]
 assert [r['allowed'] for r in calls]==[False,False,True]
 assert [r['day_mode'] for r in calls]==[False,False,True]
 assert len(synth)==1 and results[0].deferred==1 and results[0].sentences_played==1 and results[0].failed_segs==[]
 Path('/home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/t584-review/l27.json').write_text(json.dumps({'calls':logs,'deferred':results[0].deferred,'synth_calls':len(synth),'played':results[0].sentences_played},indent=2)+'\n')
