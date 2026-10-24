"""Probe độc lập runner thật + ledger thật; driver/usage giả, không socket."""
from types import SimpleNamespace
import unittest
from server.brain import test_runner_t570 as fixtures
from server.brain.t570_provider_policy import ProviderFailures
from server.brain.runner_t570 import execute
from server.brain.t570_plan import build_plan,canonical,digest
from server.brain.test_t570_provider_policy import ROOT,GOOD
class QaPolicy(unittest.IsolatedAsyncioTestCase):
 asyncSetUp=fixtures.BudgetTests.asyncSetUp
 usage=fixtures.BudgetTests.usage
 async def run_case(self,*,warmup=False,report_guard=None,providers=(),preludes=(),amount=2,next_amount=None,unknown=False):
  p,cats=build_plan(ROOT);p['pairs']=[{**x,'prelude':False} for x in p['pairs'][:2]]
  if not warmup:p['warmup']=None
  p['sha256']=digest(canonical({k:v for k,v in p.items() if k!='sha256'}))
  q=self;events=[];pending=[];calls=[];policy=ProviderFailures(self.run)
  class Driver:
   offline_fixture=True
   binding=SimpleNamespace(provider_failures=policy)
   async def select(self,p,arm,*args):
    assert not pending
    self.arm=arm;self.origin=dict(session_id=f's{len(calls)}',turn=1,arm=arm,pair=p['pair'])
   def validate_fixture(self,row):return None
   async def drain(self):
    events.append('drain')
    for rid in pending:
     if unknown:q.ledger.mark_unknown(rid)
     else:q.ledger.settle(rid,1,'estimated')
    pending.clear();return dict(pending_ids=[],reserved_count=0,reserved_vnd=0)
   async def run(self,p,report,after,admitted):
    n=len(calls)+1;calls.append(n);events.append('call')
    assert admitted()
    if not await q.run.arm(self.arm).reserve(str(n),amount if n==1 or next_amount is None else next_amount):return {**GOOD,**self.origin,'error':'cap'}
    pending.append(str(n));r={**GOOD,**self.origin}
    if n in providers or n in preludes:
     policy.observe(self.origin,1,'first_text_timeout');policy.observe(self.origin,1,'first_text_timeout');r.update(answer='',interrupted=True)
    if report_guard and n==1:
     report[report_guard]=(['fixture_error'] if report_guard in ('health_not_ready','ack_callback_errors') else True)
    if n in preludes:
     report['prelude_results'].append(r);assert not await after(r)
     return dict(no_target_turn=True,error='provider_error')
    return r
  async def usage():
   events.append('usage');total=sum(float(x['vnd']) for x in q.ledger.cost_snapshot(q.run.owners)['requests'].values());return q.usage(total)
  result=await execute(p,cats,self.run,Driver(),usage,output=self.root/'out.json',fence=self.root/'f.json',expected_plan=p['sha256'],go_ref='QA fake')
  return result,calls,events
 async def test_provider_then_next_call_requires_drain_usage(self):
  r,c,e=await self.run_case(providers={1,2})
  self.assertEqual(c,[1,2,3,4]);self.assertEqual(r['provider_error_count'],2)
  for i,v in enumerate(e):
   if v=='call':self.assertEqual(e[i-2:i],['drain','usage'])
 async def test_warmup_and_two_preludes_count_three(self):
  r,c,_=await self.run_case(warmup=True,providers={1},preludes={2,3})
  self.assertEqual(c,[1,2,3]);self.assertEqual(r['provider_error_count'],3);self.assertEqual(r['stop_reason'],'provider_error_limit')
  self.assertTrue(all(x['status']=='UNRUN' for x in r['schedule']))
 async def test_unknown_does_not_become_zero_or_continue(self):
  r,c,_=await self.run_case(providers={1},unknown=True)
  self.assertEqual(c,[1]);self.assertEqual(r['stop_reason'],'usage_checkpoint_failed');self.assertEqual(next(iter(r['ledger_requests'].values()))['vnd'],'2')
 async def test_scored_provider_with_ack_error_stops(self):
  r,c,_=await self.run_case(providers={1},report_guard='ack_callback_errors')
  self.assertEqual(c,[1]);self.assertEqual(r['stop_reason'],'transport_or_health_error')
 async def test_warmup_provider_with_ack_error_must_stop(self):
  r,c,_=await self.run_case(warmup=True,providers={1},report_guard='ack_callback_errors')
  self.assertEqual(c,[1],r['stop_reason']);self.assertEqual(r['stop_reason'],'transport_or_health_error')
 async def test_warmup_provider_with_connection_error_must_stop(self):
  r,c,_=await self.run_case(warmup=True,providers={1},report_guard='connection_closed_early')
  self.assertEqual(c,[1],r['stop_reason']);self.assertEqual(r['stop_reason'],'transport_or_health_error')
 async def test_provider_error_does_not_bypass_arm_reservation(self):
  r,c,_=await self.run_case(providers={1},next_amount=31)
  self.assertEqual(c,[1,2]);self.assertEqual(r['stop_reason'],'experiment_cap')
  self.assertEqual(len(r['ledger_requests']),1);self.assertLessEqual(float(self.run.totals()[0]),50)
 async def test_unclassified_key_runtime_final_audio_fail_closed(self):
  for code in ('key_unavailable','invalid_key','runtime_error','final_audio_timeout'):
   reasons=[];p=ProviderFailures(SimpleNamespace(stop=reasons.append))
   p.observe({'session_id':'s'},1,code)
   self.assertEqual(reasons,['provider_error_not_classified']);self.assertEqual(p.events,[])
