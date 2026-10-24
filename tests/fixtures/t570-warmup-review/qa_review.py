"""Preflight69 QA: pure CPU/fixture, cấm key/main data/network."""
import asyncio,csv,hashlib,io,json,os,sys,subprocess,unittest
from decimal import Decimal
from pathlib import Path
ROOT=Path(os.environ['QA_WARMUP_ROOT']).resolve()
assert Path.cwd().resolve()==ROOT
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()=='c05a7ab2eba6282db5dbf74fca8c1faae061e354'
sys.path.insert(0,str(ROOT));BLOCKED=[]
def audit(event,args):
 bad=event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto')
 if event in ('open','sqlite3.connect') and args and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.fsdecode(args[0])).absolute()
  bad=bad or any(p.is_relative_to(r) for r in (Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data')))
 if bad:BLOCKED.append(event);raise RuntimeError('QA private/network forbidden')
sys.addaudithook(audit)
import ast,importlib.util
from types import SimpleNamespace
from unittest.mock import patch
from server.brain.t570_plan import build_plan
from server.brain.t570_preflight import schedule
from server.brain.t570_controller import private_qa_api
EVIDENCE={}
class StopAfterCache(BaseException):pass

def block_cache(api,plan,subject):
 source=subprocess.check_output(['git','-C',str(ROOT),'show',subject+':server/brain/t570_entrypoint.py'],text=True)
 tree=ast.parse(source);found=[]
 for node in ast.walk(tree):
  for _,values in ast.iter_fields(node):
   if not isinstance(values,list):continue
   for i,item in enumerate(values):
    if isinstance(item,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='audio' for t in item.targets):
     first=i
     if i>=2 and isinstance(values[i-2],ast.Assign) and any(isinstance(t,ast.Name) and t.id=='audio_turns' for t in values[i-2].targets):first=i-2
     found.append(values[first:i+1])
 assert len(found)==1
 env={'api':api,'plan':plan}
 exec(compile(ast.Module(body=found[0],type_ignores=[]),'<pinned-preload-block>','exec'),env)
 return env['audio']

class Review(unittest.IsolatedAsyncioTestCase):
 @classmethod
 def setUpClass(cls):
  cls.plan,_=build_plan(ROOT)
  controller=SimpleNamespace(slot=SimpleNamespace(record={'port':18770}))
  cls.api=private_qa_api(ROOT/'bench/live_selftest.py',controller=controller,connect=lambda *a,**k:(_ for _ in ()).throw(AssertionError('no connection')))
  cls.subject=os.environ.get('QA_WARMUP_SUBJECT','c05a7ab2eba6282db5dbf74fca8c1faae061e354')
  cls.cache=block_cache(cls.api,cls.plan,cls.subject)
 async def lookup(self,case,mode,cache=None):
  calls=[]
  class Lookup(dict):
   def __getitem__(self,key):calls.append(key);return super().__getitem__(key)
  page=SimpleNamespace(setup_events=[])
  async def stop(*a,**k):raise StopAfterCache()
  with patch.object(self.api.asyncio,'sleep',side_effect=stop):
   with self.assertRaises(StopAfterCache):
    await self.api.run_case(page,case,mode,[case['profile']],asyncio.Queue(),audio_source='coral',audio_cache=Lookup(self.cache if cache is None else cache),send_frame=False)
  self.assertEqual(calls,[(case['id'],mode)])
  return calls[0]
 async def test_all_69_real_run_case_lookups_covered(self):
  rows=schedule(self.plan,self.api.CASES);lookups=[]
  for row in rows:lookups.append(await self.lookup(row['case'],row['mode']))
  self.assertEqual(len(lookups),69)
  self.assertEqual(sum(k==('previous-image','key') for k in lookups),8)
  self.assertEqual(lookups[0],('D02','key'))
  EVIDENCE['lookups']=[list(k) for k in lookups];EVIDENCE['cache_keys']=[list(k) for k in sorted(self.cache)]
 async def test_without_optional_warmup_preserves_all_target_and_prelude_keys(self):
  plan={k:v for k,v in self.plan.items() if k!='warmup'};cache=block_cache(self.api,plan,self.subject)
  for pair in plan['pairs']:self.assertIn((pair['case_id'],pair['mode']),cache)
  self.assertIn(('previous-image','key'),cache)
 async def test_same_case_different_mode_has_both_pins_and_pcm(self):
  for key in [('D02','key'),('D02','silence')]:
   pcm,pin=self.cache[key];self.assertGreater(len(pcm),0);self.assertEqual(pin['id'],'D02')
  self.assertEqual(self.cache[('D02','key')],self.cache[('D02','silence')])
 async def test_all_guidance_limits_prelude_ids_share_pinned_neutral_audio(self):
  for cid in ('C05','G05','L02','L03'):
   case=self.api.CASES[cid]
   pre=self.api.limits_prelude(case) if cid.startswith('L') else self.api.previous_case(case)
   self.assertEqual(pre['question'],self.api.PREVIOUS_QUESTION)
   await self.lookup(pre,'key')
 async def test_generic_think_branch_and_fail_closed_for_missing_key(self):
  plan=[('C04','think'),('N04','think'),('C05','key'),('L02','silence'),('L03','key')]
  cache=self.api.preload_audio(plan,'coral')
  for cid,mode in plan:await self.lookup(self.api.CASES[cid],mode,cache)
  self.assertEqual(cache[('C04','think')][1]['id'],'C04-nghi-ky')
  self.assertEqual(cache[('N04','think')][1]['id'],'N04-nghi-ki')
  bad=dict(self.cache);bad.pop(('previous-image','key'))
  with self.assertRaises(KeyError):await self.lookup(self.api.previous_case(self.api.CASES['C05']),'key',bad)
 async def test_manifest_hash_validation_still_runs_before_use(self):
  target=ROOT/'tests/fixtures/tts/g2-questions/D02.wav'
  original=Path.read_bytes
  def changed(p):return original(p)+b'BAD' if p==target else original(p)
  with patch.object(Path,'read_bytes',changed),self.assertRaisesRegex(ValueError,'Audio hash'):
   self.api.preload_audio([('D02','key')],'coral')
if __name__=='__main__':
 if '--suite' in sys.argv:
  import pytest
  rc=pytest.main(['-q','-p','no:cacheprovider','server/brain/test_t570_entrypoint.py','server/brain/test_runner_t570.py','server/brain/test_t570_pipeline.py'])
  print(json.dumps({'exit':rc,'blocked':BLOCKED}));raise SystemExit(rc or bool(BLOCKED))
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(Review)
 if '--red' in sys.argv:suite=unittest.defaultTestLoader.loadTestsFromName('test_all_69_real_run_case_lookups_covered',Review)
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 print(json.dumps({'subject':Review.subject,'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'blocked':BLOCKED,'evidence':EVIDENCE},indent=2,default=str));raise SystemExit(not result.wasSuccessful() or bool(BLOCKED))
