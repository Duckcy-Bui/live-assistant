"""Ca QA bổ sung cho chính sách exposure high-water riêng (lead00:40)."""
import json,random,sys,unittest
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import qa_headroom as base
from server.brain.ledger import BudgetLedger
from server.brain.t570_budget import ExperimentBudget
COUNTS={'admitted':0,'denied':0,'finalized':0,'checkpoints':0}
class Monotonic(base.Headroom):
 async def test_reserve_snapshot_before_caller_observes_totals(self):
  self.assertTrue(await self.a.reserve('nopoll',30))
  # Không gọi totals từ caller giữa reserve và settle.
  self.a.settle('nopoll',5,'final')
  self.assertEqual(self.run.exposure_vnd,Decimal(30))
  self.assertEqual(self.run.totals()[0],Decimal(30))
  row=self.ledger.cost_snapshot(['nopoll'])['requests']['nopoll']
  self.assertEqual(Decimal(row['vnd']),5);self.assertEqual(row['status'],'final')
  self.assertFalse(await self.b.reserve('over',31))
 async def test_new_final_lower_cost_does_not_lower_admission_or_change_ledger_truth(self):
  await self.spend(self.a,'a',10,10)
  self.cp(130);self.cp(110)
  self.assertTrue(await self.b.reserve('b',20))
  self.b.settle('b',5,'final')
  for value in (100,115,130,110):
   self.cp(value)
   self.assertEqual(self.run.totals()[0],Decimal(50))
  rows=self.ledger.cost_snapshot(['a','b'])['requests']
  self.assertEqual(sum(Decimal(r['vnd']) for r in rows.values()),15)
  self.assertEqual(self.run.usage_checkpoints[-1]['final_delta_vnd'],'10')
  self.assertEqual(self.run.usage_checkpoints[-1]['max_seen_delta_vnd'],'30')
  self.assertFalse(await self.b.reserve('over',11))
 async def test_both_arms_share_high_water_after_zero_final(self):
  self.assertTrue(await self.a.reserve('a',30))
  self.a.settle('a',0,'final')
  self.assertEqual(self.run.exposure_vnd,30)
  self.assertFalse(await self.b.reserve('over',31))
  self.assertNotIn('over',self.ledger.snapshot()['requests'])
 async def test_seeded_interleavings_without_poll_between_reserve_and_settle(self):
  for seed in range(24):
   rng=random.Random(864200+seed)
   ledger=BudgetLedger(Path(self.temp.name)/f'random-{seed}.sqlite',cap_vnd=1000)
   budget=ExperimentBudget(ledger,run_cap=100,arm_cap=100)
   def cp(n):budget.checkpoint({'day':ledger.day(),'scope':'live-assistant-key','total_vnd':n})
   cp(100);pending={};previous=Decimal(0)
   for step in range(24):
    kind=rng.choice(('reserve','reserve','final','cp'))
    with self.subTest(seed=seed,step=step,kind=kind):
     if kind=='reserve':
      gate=budget.arm(rng.choice(('A','B')));amount=Decimal(rng.randrange(1,24));rid=f'{seed}-{step}'
      before=budget.totals()[0];ok=await gate.reserve(rid,amount)
      if ok:
       COUNTS['admitted']+=1
       self.assertLessEqual(before+amount,100)
       # Caller settle ngay, không poll totals để tình cờ ghim đỉnh hộ production.
       gate.settle(rid,amount,'estimated');pending[rid]=(gate,amount)
      else:
       COUNTS['denied']+=1;self.assertNotIn(rid,ledger.snapshot()['requests'])
     elif kind=='final' and pending:
      rid=rng.choice(sorted(pending));gate,old=pending.pop(rid)
      gate.settle(rid,Decimal(rng.randrange(int(old)+1)),'final');COUNTS['finalized']+=1
     elif kind=='cp':
      try:cp(100+rng.randrange(90))
      except ValueError as exc:self.assertEqual(str(exc),'shop_cap')
      COUNTS['checkpoints']+=1
     after=budget.totals()[0]
     self.assertGreaterEqual(after,previous);previous=after
  self.assertGreater(COUNTS['admitted'],25);self.assertGreater(COUNTS['denied'],25)
  self.assertGreater(COUNTS['finalized'],25);self.assertGreater(COUNTS['checkpoints'],60)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Monotonic))
 print(json.dumps({'revision':base.REV,'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'blocked':base.BLOCKED,'counts':COUNTS,'evidence':base.EVIDENCE},indent=2,default=str))
 raise SystemExit(not result.wasSuccessful() or bool(base.BLOCKED))
