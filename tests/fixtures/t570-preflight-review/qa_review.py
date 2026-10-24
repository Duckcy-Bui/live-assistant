"""Preflight69 QA: pure CPU/fixture, cấm key/main data/network."""
import asyncio,csv,hashlib,io,json,os,sys,subprocess,unittest
from decimal import Decimal
from pathlib import Path
ROOT=Path(os.environ['QA_PREFLIGHT_ROOT']).resolve()
assert Path.cwd().resolve()==ROOT
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==os.environ.get('QA_PREFLIGHT_REV','32f6cdd31dd71765f408b487d39ab1eb822e7be6')
sys.path.insert(0,str(ROOT));BLOCKED=[]
def audit(event,args):
 bad=event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto')
 if event in ('open','sqlite3.connect') and args and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.fsdecode(args[0])).absolute()
  bad=bad or any(p.is_relative_to(r) for r in (Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data')))
 if bad:BLOCKED.append(event);raise RuntimeError('QA private/network forbidden')
sys.addaudithook(audit)
from server.brain.config import load_config
from server.brain.t570_plan import build_plan,canonical,digest
from server.brain.t570_preflight import build_preflight,history_interval,PREVIOUS_QUESTION
from server.brain.usage_estimation import request_input_bound
from server.brain.session import BrainSession
EVIDENCE={}
class Review(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cfg=load_config(ROOT/'config/config.toml');cls.plan,cls.cats=build_plan(ROOT)
  cls.raw=(ROOT/'server/brain/t540-results/20261025-001115/pricing.raw.json').read_bytes()
  cls.report=asyncio.run(build_preflight(cls.cfg,cls.plan,cls.cats,cls.raw))
 def test_retained_table_content_and_sha_match_generated_rows(self):
  stored=json.loads((ROOT/'server/brain/reviews/t570-preflight-69.json').read_text())
  self.assertEqual(digest(canonical({k:v for k,v in stored.items() if k!='sha256'})),stored['sha256'])
  self.assertEqual(stored['rows'],self.report['rows']);self.assertEqual(stored['totals_by_arm'],self.report['totals_by_arm'])
  self.assertEqual(stored['measurement_revision'],'c8acf4f8c4b6a3d82d2fde686ed8589236111505')
  self.assertEqual(stored['pricing_sha256'],hashlib.sha256(self.raw).hexdigest())
  table=list(csv.DictReader(io.StringIO((ROOT/'server/brain/reviews/t570-preflight-69.csv').read_text())))
  self.assertEqual(len(table),69)
  for a,b in zip(table,stored['rows']):
   for key,value in a.items():self.assertEqual(value,'' if b[key] is None else str(b[key]),(a['ordinal'],key))
 def test_schedule_and_actual_jpeg_hashes(self):
  rows=self.report['rows'];self.assertEqual(len(rows),69)
  self.assertEqual({a:sum(r['arm']==a for r in rows) for a in 'AB'},{'A':35,'B':34})
  self.assertEqual({k:sum(r['kind']==k for r in rows) for k in ('scored','prelude','warmup')},{'scored':60,'prelude':8,'warmup':1})
  for r in rows:
   if r['image']:
    self.assertEqual(r['image_sha256'],self.plan['jpeg_pins']['tests/fixtures/g2/'+r['image']])
   else:self.assertIn(r['case_id'],('L01','L02','L03'));self.assertEqual(r['kind'],'scored')
 def test_all_money_cells_and_arm_sums_independent_decimal(self):
  sums={a:Decimal(0) for a in 'AB'}
  for r in self.report['rows']:
   for bound in ('min','max'):
    expected=(Decimal(r['input_bound_'+bound])*Decimal('1.25')+Decimal(240)*Decimal(5))*Decimal(3250)/Decimal(1000000)
    self.assertEqual(Decimal(r['primary_reserve_'+bound+'_vnd']),expected)
    self.assertEqual(Decimal(r['primary_plus_hedge_'+bound+'_vnd']),expected*2)
   sums[r['arm']]+=Decimal(r['primary_reserve_min_vnd'])
  self.assertEqual(sums,{'A':Decimal('747.66656250'),'B':Decimal('751.89562500')})
  EVIDENCE['totals']={k:str(v) for k,v in sums.items()}
 def test_runtime_context_upper_covers_unicode_and_dropped_history(self):
  profile=self.cats['A'].get('chung');low,high=history_interval(self.cfg,profile,True)
  session=BrainSession.__new__(BrainSession);session.policy=self.cfg.session_policy
  upper=request_input_bound('Q',profile.system_prompt,None,high)
  for text in ('','a','😀'*11974,'😀'*12000,'😀'*12001):
   session.history=[{'profile':profile.id,'role':'user','text':PREVIOUS_QUESTION},{'profile':profile.id,'role':'assistant','text':text}]
   self.assertLessEqual(request_input_bound('Q',profile.system_prompt,None,session._context(profile)),upper)
 def test_declared_minimum_covers_runtime_dropped_history(self):
  profile=self.cats['A'].get('chung');low,_=history_interval(self.cfg,profile,True)
  session=BrainSession.__new__(BrainSession);session.policy=self.cfg.session_policy
  session.history=[{'profile':profile.id,'role':'user','text':PREVIOUS_QUESTION},{'profile':profile.id,'role':'assistant','text':'x'*(self.cfg.session_policy.max_context_chars+1)}]
  actual=session._context(profile)
  a=request_input_bound('Q',profile.system_prompt,None,actual);lower=request_input_bound('Q',profile.system_prompt,None,low)
  EVIDENCE['lower_history']={'actual_context':actual,'actual_input_bound':a,'declared_min':lower,'excess_input_bound':lower-a,'hypothetical_answer':'not_a_real_model_output'}
  self.assertLessEqual(lower,a,'Minimum không được lớn hơn trường hợp context hợp lệ bị bỏ')
if __name__=='__main__':
 if '--suite' in sys.argv or '--runner' in sys.argv:
  import pytest
  paths=['server/brain/test_runner_t570.py'] if '--runner' in sys.argv else ['server/brain/test_t570_preflight.py','server/brain/test_t570_pricing_paths.py']
  rc=pytest.main(['-q','-p','no:cacheprovider',*paths]);print(json.dumps({'exit':rc,'blocked':BLOCKED}));raise SystemExit(rc or bool(BLOCKED))
 suite=unittest.defaultTestLoader.loadTestsFromName('test_declared_minimum_covers_runtime_dropped_history',Review) if '--lower-only' in sys.argv else unittest.defaultTestLoader.loadTestsFromTestCase(Review)
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 print(json.dumps({'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'blocked':BLOCKED,'evidence':EVIDENCE},indent=2,default=str));raise SystemExit(not result.wasSuccessful() or bool(BLOCKED))
