"""Source-only assertion and test-name comparison of the exact two-commit chain."""
import ast,collections,json,subprocess
from pathlib import Path
ROOT='/tmp/laqa-t584b-79f94e4';REV='79f94e4d11a7aabbc74cdce749f45ac7dbde57f1';BASE='542b9b45^'
def git(*args):return subprocess.check_output(['git','-C',ROOT,*args],text=True)
def collect(text):
 out={};tests=[]
 class V(ast.NodeVisitor):
  def __init__(self):self.ctx=[]
  def visit_FunctionDef(self,n):
   self.ctx.append(n.name)
   if n.name.startswith('test_'):tests.append('.'.join(self.ctx))
   self.generic_visit(n);self.ctx.pop()
  visit_AsyncFunctionDef=visit_FunctionDef
  def visit_Assert(self,n):out.setdefault('.'.join(self.ctx),[]).append(ast.unparse(n.test))
 V().visit(ast.parse(text));return out,tests
files=git('diff','--name-only',BASE,REV).splitlines();assert len(files)==26 and all(f.startswith(('server/app/tests/','tests/')) for f in files)
existing=set(git('ls-tree','-r','--name-only',BASE).splitlines());changes=[];counts=[0,0];testcounts=[0,0]
for f in files:
 if not f.endswith('.py'):continue
 old=git('show',BASE+':'+f) if f in existing else '';new=git('show',REV+':'+f)
 a,ta=collect(old);b,tb=collect(new);assert ta==tb,(f,ta,tb)
 for i,(v,t) in enumerate([(a,ta),(b,tb)]):counts[i]+=sum(map(len,v.values()));testcounts[i]+=len(t)
 for fn in sorted(a.keys()|b.keys()):
  ca=collections.Counter(a.get(fn,[]));cb=collections.Counter(b.get(fn,[]));rem=list((ca-cb).elements());add=list((cb-ca).elements())
  if rem or add:changes.append({'file':f,'function':fn,'removed':rem,'added':add})
out={'base':git('rev-parse',BASE).strip(),'candidate':REV,'files':files,'assert_counts':counts,'test_def_counts':testcounts,'changes':changes,'scope_only_tests':True,'warning':'preserved assert text does not prove preserved temporal semantics; see TTL mutation'}
Path('/home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/t584b-review/assert-diff.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
