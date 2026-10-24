"""QA: giá/đường artifact T570, chỉ SQLite/HTTP RAM; không I/O thật."""
import asyncio
from copy import deepcopy
from dataclasses import replace
import hashlib,json,os
from pathlib import Path
import subprocess,sys,unittest
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(os.environ['QA_T570_ROOT']).resolve()
assert Path.cwd().resolve()==ROOT
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()=='b75796c1d103834257bf611fa85d2f68a6ecf24e'
sys.path.insert(0,str(ROOT));BLOCKED=[]
def audit(event,args):
 bad=event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg')
 if event in ('open','sqlite3.connect') and args and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.fsdecode(args[0])).absolute()
  bad=bad or any(p.is_relative_to(r) for r in [Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data'),Path('/home/duckcy/work/live-assistant/server/brain/runtime-data')])
 if bad:BLOCKED.append(event);raise RuntimeError('QA forbidden real I/O')
sys.addaudithook(audit)
import httpx
from server.brain import t570_pricing as g,t570_cli as cli,t570_parent as parent
from server.brain.test_t570_pricing_paths import fixture_run,Environment
from server.brain.test_probe_t540 import PRICING_BYTES,PRICING
EVIDENCE={}
class Review(unittest.IsolatedAsyncioTestCase):
 def setUp(self):
  self.gen=fixture_run.__wrapped__();self.f=next(self.gen);self.addCleanup(self.gen.close)
 def slot(self):return SimpleNamespace(require=lambda:None)
 async def check(self,body=None,status=200,slot=None):
  seen=[];e={}
  def wire(req):
   seen.append((req.method,str(req.url)))
   self.assertNotIn('authorization',req.headers);self.assertNotIn('x-api-key',req.headers)
   return httpx.Response(status,content=body or PRICING_BYTES,headers={'location':'https://not-approved.invalid'})
  try:await g.check_live_price(self.f.config,self.f.plan,slot or self.slot(),e,transport=httpx.MockTransport(wire))
  finally:EVIDENCE[self.id()]={'requests':seen,'evidence':e}
  return seen,e
 async def test_live_false_precedes_input_open(self):
  with patch.object(cli,'load_inputs',side_effect=AssertionError('inputs opened')):
   with self.assertRaisesRegex(ValueError,'live_entrypoint_closed'):
    cli.main(['--run','--pricing','absent','--plan','absent','--max-run-vnd','100','--max-arm-vnd','50'])
 async def test_revoked_guard_prevents_even_mock_get(self):
  def fail():raise ValueError('revoked')
  with self.assertRaisesRegex(ValueError,'revoked'):await self.check(slot=SimpleNamespace(require=fail))
  self.assertEqual(EVIDENCE[self.id()]['requests'],[])
 async def test_redirect_has_one_unauthenticated_get(self):
  with self.assertRaises(httpx.HTTPError):await self.check(status=302)
  self.assertEqual(len(EVIDENCE[self.id()]['requests']),1)
 async def test_extreme_decimal_and_precision_stop_after_single_get(self):
  for value in (b'1e1000000000',b'1e-1000000000',b'1.000000000000000000001'):
   with self.subTest(value=value):
    body=PRICING_BYTES.replace(b'"input": 1',b'"input": '+value,1)
    if body==PRICING_BYTES:
     p=json.loads(PRICING_BYTES);p['groups'][0]['models'][0]['input']='REPLACE';body=json.dumps(p).encode().replace(b'"REPLACE"',value)
    with self.assertRaises(ValueError):await self.check(body=body)
    self.assertEqual(len(EVIDENCE[self.id()]['requests']),1)
 async def test_display_reorder_allowed_raw_provenance_changes(self):
  p=deepcopy(PRICING);p['groups'].reverse();p['vendors']=[{'name':'display only'}]
  body=json.dumps(p,sort_keys=True,indent=2).encode();seen,e=await self.check(body=body)
  self.assertEqual(len(seen),1);self.assertEqual(e['state'],'MATCH')
  self.assertEqual(e['pricing_binding_sha256'],self.f.plan['execution']['pricing_binding_sha256'])
  self.assertNotEqual(e['pricing_sha256'],self.f.plan['execution']['pricing_sha256'])
 async def test_go_rejected_before_ledger_open(self):
  approval=SimpleNamespace(verify=lambda *a:(_ for _ in ()).throw(ValueError('GO_REVOKED')))
  with patch.object(parent,'BudgetLedger',side_effect=AssertionError('ledger opened')):
   with self.assertRaisesRegex(ValueError,'GO_REVOKED'):
    await parent.parent_run(self.f.config,self.f.price,self.f.root/'plan',self.f.plan,approval,self.f.root/'report.json',clean_before=True,pricing_transport=httpx.MockTransport(lambda r:self.fail('GET')),usage_transport=httpx.MockTransport(lambda r:self.fail('usage')),key_factory=lambda *a:self.fail('key'),process_factory=lambda *a,**k:self.fail('spawn'),environment_factory=Environment)
 async def test_parent_fence_rejects_links_and_wrong_modes(self):
  p=self.f.root/'fence.json';g.create_fence(p,self.f.plan,'QA');slot=SimpleNamespace(record={'pid':os.getpid()})
  g.verify_parent_fence(p,self.f.plan,slot,'QA');p.chmod(0o644)
  with self.assertRaises(ValueError):g.verify_parent_fence(p,self.f.plan,slot,'QA')
  p.chmod(0o600);link=self.f.root/'hard';os.link(p,link)
  with self.assertRaises(ValueError):g.verify_parent_fence(p,self.f.plan,slot,'QA')
  link.unlink();link.symlink_to(p)
  with self.assertRaises(OSError):g.verify_parent_fence(link,self.f.plan,slot,'QA')
 async def test_child_evidence_tamper_never_matches(self):
  e={'state':'MATCH','pricing_sha256':'a'*64,'pricing_binding_sha256':self.f.plan['execution']['pricing_binding_sha256']}
  g.verify_inherited_price(self.f.plan,e)
  for key,value in [('state','CHANGED'),('pricing_sha256','bad'),('pricing_binding_sha256','b'*64)]:
   with self.subTest(field=key),self.assertRaises(ValueError):g.verify_inherited_price(self.f.plan,{**e,key:value})
if __name__=='__main__':
 if '--suite' in sys.argv:
  import pytest
  paths=['test_t570_pricing_paths.py','test_t570_entrypoint.py','test_t570_stop.py','test_t570_live_gate.py','test_t570_live_ports.py','test_runner_t570.py','test_t570_guards.py','test_t570_pipeline.py','test_t570_readiness.py','test_t570_finalize.py','test_t540_pricing_pin.py','test_t540_run_paths.py']
  code=pytest.main(['-q','-p','no:cacheprovider',*['server/brain/'+p for p in paths]])
  print(json.dumps({'exit':code,'blocked':BLOCKED}));raise SystemExit(code or bool(BLOCKED))
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Review))
 print(json.dumps({'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'blocked':BLOCKED,'evidence':EVIDENCE},indent=2,default=str));raise SystemExit(not result.wasSuccessful() or bool(BLOCKED))
