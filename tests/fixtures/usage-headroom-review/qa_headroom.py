"""SQLite tạm; kiểm cổng headroom, không API/key/data thật."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal

ROOT=Path(os.environ['QA_HEADROOM_ROOT']).resolve()
REV=os.environ.get('QA_HEADROOM_REV','c1427d8224807239e5b48362d0acae960dca49d9')
assert Path.cwd().resolve()==ROOT
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==REV
sys.path.insert(0,str(ROOT))
BLOCKED=[]
def audit(event,args):
    bad=event in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'}
    if event in ('open','sqlite3.connect') and args and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        bad=bad or any(p.is_relative_to(x) for x in (Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data')))
    if bad:
        BLOCKED.append(event)
        raise RuntimeError('QA_FORBIDDEN_IO')
sys.addaudithook(audit)
from server.brain.ledger import BudgetLedger
from server.brain.t570_budget import ExperimentBudget
EVIDENCE={}
class Headroom(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger=BudgetLedger(Path(self.temp.name)/'budget.sqlite',cap_vnd=200)
        self.run=ExperimentBudget(self.ledger,run_cap=60,arm_cap=60)
        self.a=self.run.arm('A');self.b=self.run.arm('B')
        self.cp(100)
    def cp(self,value):
        self.run.checkpoint({'day':self.ledger.day(),'scope':'live-assistant-key','total_vnd':value})
    async def spend(self,gate,rid,reserved,actual,status='final'):
        self.assertTrue(await gate.reserve(rid,reserved))
        gate.settle(rid,actual,status)
    async def estimated_transition(self,late):
        await self.spend(self.a,'old',30,30,'estimated')
        self.cp(130)
        if not late:self.a.settle('old',5,'final')
        await self.spend(self.b,'new',20,20)
        if late:self.a.settle('old',5,'final')
        before=self.run.totals()[0]
        self.cp(110)
        after=self.run.totals()[0]
        admitted=await self.b.reserve('extra',30)
        EVIDENCE['estimated_final_'+str(late)]={'before':str(before),'after':str(after),'admitted30':admitted,'ledger':self.ledger.snapshot()['total_vnd'] if 'total_vnd' in self.ledger.snapshot() else self.ledger.snapshot(),'billing':'not_measured'}
        self.assertEqual(before,Decimal(50))
        self.assertEqual(after,before,'Checkpoint không được làm mất headroom đã tính')
        self.assertFalse(admitted)
    async def test_old_estimated_final_before_new_request(self):await self.estimated_transition(False)
    async def test_old_estimated_final_after_new_request(self):await self.estimated_transition(True)
    async def test_repeated_lower_usage_does_not_absorb_new_request(self):
        await self.spend(self.a,'old',10,10)
        self.cp(130);self.cp(110)
        await self.spend(self.b,'new',20,20)
        seen=[]
        for value in (110,115,120,130,110):
            self.cp(value);seen.append(str(self.run.totals()[0]))
        EVIDENCE['repeated']=seen
        self.assertEqual(seen,['50']*5)
        self.assertFalse(await self.b.reserve('extra',30))
    async def test_unknown_remains_full_reserve_and_blocks(self):
        self.assertTrue(await self.a.reserve('unknown',25))
        self.a.mark_unknown('unknown')
        with self.assertRaisesRegex(ValueError,'unknown'):self.cp(100)
        row=self.ledger.cost_snapshot(['unknown'])['requests']['unknown']
        self.assertEqual(row['status'],'unknown');self.assertEqual(Decimal(row['vnd']),25)
        self.assertFalse(await self.b.reserve('extra',1))
    async def test_below_baseline_saved_before_error(self):
        with self.assertRaisesRegex(ValueError,'usage_below_baseline'):self.cp(99)
        self.assertEqual(self.run.usage_checkpoints[-1]['final_total_vnd'],'99')
        self.assertFalse(await self.a.reserve('extra',1))
    async def test_observed_cap_cannot_reopen(self):
        with self.assertRaisesRegex(ValueError,'shop_cap'):self.cp(160)
        with self.assertRaisesRegex(ValueError,'shop_cap'):self.cp(100)
        self.assertFalse(await self.a.reserve('extra',1))
if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Headroom))
    print(json.dumps({'revision':REV,'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'blocked':BLOCKED,'evidence':EVIDENCE},ensure_ascii=False,indent=2,default=str))
    raise SystemExit(not result.wasSuccessful() or bool(BLOCKED))
