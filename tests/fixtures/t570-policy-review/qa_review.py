"""Preflight69 QA: pure CPU/fixture, cấm key/main data/network."""
import asyncio,csv,hashlib,io,json,os,sys,subprocess,unittest
from decimal import Decimal
from pathlib import Path
ROOT=Path(os.environ['QA_POLICY_ROOT']).resolve()
assert Path.cwd().resolve()==ROOT
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==os.environ.get('QA_POLICY_REV','06f8b1b70dd6b2f7b453bfacf250c85252a69e1a')
sys.path.insert(0,str(ROOT));BLOCKED=[]
def audit(event,args):
 bad=event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto')
 if event in ('open','sqlite3.connect') and args and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.fsdecode(args[0])).absolute()
  bad=bad or any(p.is_relative_to(r) for r in (Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data')))
 if bad:BLOCKED.append(event);raise RuntimeError('QA private/network forbidden')
sys.addaudithook(audit)
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
from server.brain import t570_entrypoint as entry,t570_cli as cli
from server.brain.config import load_config
from server.brain.t570_startup import harness_config
from server.brain.t570_plan import build_plan,digest,canonical
from server.brain.t570_preflight import build_preflight
from server.brain.t570_budget import ExperimentBudget
from server.brain.ledger import BudgetLedger
from server.brain.t540_approval import ProbeApprovalFile
from server.brain import test_t570_entrypoint as fake
EVIDENCE={}
class Pure(unittest.TestCase):
 def test_ram_policy_off_both_representations_and_unchanged_history(self):
  cfg=load_config(ROOT/'config/config.toml');before=deepcopy(cfg.brain)
  effective=harness_config(cfg)
  self.assertIs(effective.policy.hedge_enabled,False);self.assertIs(effective.brain['policy']['hedge_enabled'],False)
  self.assertEqual(cfg.brain,before)
  for field in ('max_context_chars','max_history_turns'):
   self.assertEqual(getattr(cfg.session_policy,field),getattr(effective.session_policy,field))
 def test_new_plan_preflight_caps_and_counterfactual_hedge(self):
  cfg=load_config(ROOT/'config/config.toml');plan,cats=build_plan(ROOT)
  self.assertEqual(plan['history_policy'],{'mode':'product_unchanged','max_history_turns':cfg.session_policy.max_history_turns,'max_context_chars':cfg.session_policy.max_context_chars})
  self.assertEqual(plan['harness_llm_override'],{'hedge_enabled':False})
  raw=(ROOT/'server/brain/t540-results/20261025-001115/pricing.raw.json').read_bytes()
  report=asyncio.run(build_preflight(cfg,plan,cats,raw))
  self.assertEqual((report['max_arm_vnd'],report['max_run_vnd']),(1000,2000))
  self.assertIs(report['hedge_enabled'],False);self.assertEqual(report['attempts_per_draft_max'],1)
  self.assertEqual(report['hedge_columns_basis'],'counterfactual_only_not_executed')
  self.assertEqual(Decimal(report['totals_by_arm']['A']['primary_reserve_min_vnd']),Decimal('742.97031250'))
  self.assertEqual(Decimal(report['totals_by_arm']['B']['primary_reserve_min_vnd']),Decimal('747.19937500'))
  self.assertEqual(len(report['rows']),69);EVIDENCE['totals']=report['totals_by_arm']
  if os.environ.get('QA_EXPECT_LIVE')=='1':
   stored=json.loads((ROOT/'server/brain/reviews/t570-preflight-69-hedge-off.json').read_text())
   self.assertEqual(stored['sha256'],digest(canonical({k:v for k,v in stored.items() if k!='sha256'})))
   self.assertEqual(stored['rows'],report['rows']);self.assertEqual(stored['totals_by_arm'],report['totals_by_arm'])
   table=list(csv.DictReader(io.StringIO((ROOT/'server/brain/reviews/t570-preflight-69-hedge-off.csv').read_text())))
   self.assertEqual(len(table),69)
   for row,saved in zip(table,stored['rows']):
    for key,value in row.items():self.assertEqual(value,'' if saved[key] is None else str(saved[key]))
 def test_cli_still_closed_at_new_caps_before_inputs(self):
  self.assertIs(entry.LIVE_ENTRYPOINT_ENABLED,os.environ.get('QA_EXPECT_LIVE')=='1')
  with patch.object(cli,'load_inputs',side_effect=AssertionError('input read')):
   with self.assertRaisesRegex(ValueError,'GO_file_hash_output_fence_required' if entry.LIVE_ENTRYPOINT_ENABLED else 'live_entrypoint_closed'):
    cli.main(['--run','--pricing','missing','--plan','missing','--max-run-vnd','2000','--max-arm-vnd','1000'])
 def test_t540_separate_cap60_still_blocks61(self):
  obj=ProbeApprovalFile.__new__(ProbeApprovalFile)
  doc={'version':1,'task':'T5.40','decision':'GO','approved_by':'la-lead','day':'2026-10-25','plan_sha256':'a'*64,'max_run_vnd':'61','requests':3,'key_path':'~/.config/shopaikey/live-assistant.key','go_ref':'QA'}
  obj.read_document=lambda *a:doc
  with self.assertRaisesRegex(ValueError,'GO_cap_mismatch'):
   obj.verify({'plan_sha256':'a'*64,'requests':3,'max_run_vnd':61},'2026-10-25',max_run_vnd=61,go_ref='QA')
class Admission(unittest.IsolatedAsyncioTestCase):
 async def test_atomic_two_arm_caps_and_overrun_no_row(self):
  import tempfile
  with tempfile.TemporaryDirectory() as t:
   ledger=BudgetLedger(Path(t)/'ledger',cap_vnd=20000);b=ExperimentBudget(ledger)
   b.checkpoint({'day':ledger.day(),'scope':'live-assistant-key','total_vnd':0})
   result=await asyncio.gather(b.arm('A').reserve('a',1000),b.arm('B').reserve('b',1000))
   self.assertEqual(result,[True,True]);self.assertEqual(b.totals()[0],2000)
   self.assertFalse(await b.arm('A').reserve('extra',Decimal('.01')))
   self.assertNotIn('extra',ledger.snapshot()['requests'])
class Guards(unittest.IsolatedAsyncioTestCase):
 asyncSetUp=fake.EntryTests.asyncSetUp
 ports=fake.EntryTests.ports
 run_exp=fake.EntryTests.run_exp
 fake_readiness_wait=fake.EntryTests.fake_readiness_wait
 async def test_resealed_policy_tamper_before_any_mock_io(self):
  original=self.plan
  for key,value in [('harness_llm_override',{}),('harness_llm_override',{'hedge_enabled':0}),('harness_llm_override',{'hedge_enabled':True}),('history_policy',{'mode':'short'})]:
   with self.subTest(key=key,value=value):
    self.plan=deepcopy(original);self.plan[key]=value;self.plan['sha256']=digest(canonical({k:v for k,v in self.plan.items() if k!='sha256'}))
    with self.assertRaisesRegex(ValueError,'not_pinned'):await self.run_exp(self.ports())
    self.assertEqual(self.calls,[])
 async def test_raw_or_parsed_hedge_true_and_history_override_block_before_io(self):
  effective=harness_config(self.cfg);brain=deepcopy(effective.brain);brain['policy']['hedge_enabled']=True
  variants=[replace(effective,policy=replace(effective.policy,hedge_enabled=True)),replace(effective,brain=brain),replace(effective,session_policy=replace(effective.session_policy,max_history_turns=1))]
  for bad in variants:
   with patch.object(entry,'harness_config',return_value=bad),self.assertRaisesRegex(ValueError,'harness_llm_or_history'):
    await self.run_exp(self.ports())
   self.assertEqual(self.calls,[])
if __name__=='__main__':
 if '--suite' in sys.argv:
  import pytest
  paths=['test_t570_approved_caps.py','test_t570_entrypoint.py','test_t570_live_gate.py','test_t570_preflight.py','test_runner_t570.py','test_t540_approval.py','test_usage_corrections.py',*(['test_t570_cli_enabled.py','test_t570_pricing_paths.py','test_t540_pricing_pin.py','test_t540_run_paths.py','test_probe_t540.py','test_t570_stop.py','test_t570_guards.py','test_t570_live_ports.py','test_t570_finalize.py','test_t570_pipeline.py','test_t570_readiness.py','test_t570_analysis.py','test_approval_nonblocking.py'] if os.environ.get('QA_EXPECT_LIVE')=='1' else [])]
  rc=pytest.main(['-q','-p','no:cacheprovider',*['server/brain/'+f for f in paths]])
  print(json.dumps({'exit':rc,'blocked':BLOCKED}));raise SystemExit(rc or bool(BLOCKED))
 suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (Pure,Admission,Guards))
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 print(json.dumps({'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'blocked':BLOCKED,'evidence':EVIDENCE},indent=2,default=str));raise SystemExit(not result.wasSuccessful() or bool(BLOCKED))
