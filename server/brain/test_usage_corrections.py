"""Sổ SQLite tạm + usage giả: hiệu chỉnh không trả lại headroom/unknown."""
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

from .ledger import BudgetLedger
from .t570_budget import ExperimentBudget


class UsageCorrectionsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger=BudgetLedger(Path(self.tmp.name)/'ledger.sqlite',cap_vnd=100)
        self.budget=ExperimentBudget(self.ledger,run_cap=60,arm_cap=60)
        self.gate=self.budget.arm('A')
        self.checkpoint(100)

    def checkpoint(self,value):
        self.budget.checkpoint(dict(day=self.ledger.day(),scope='live-assistant-key',total_vnd=value))

    async def test_lower_read_does_not_release_high_water_headroom(self):
        self.assertTrue(await self.gate.reserve('a',20))
        self.gate.settle('a',10)
        self.checkpoint(130)  # Shop ghi tạm cao hơn ledger nhưng dưới cap.
        self.checkpoint(110)
        self.assertIsNone(self.budget.reason)
        self.assertEqual(self.budget.totals()[0],Decimal(30))
        self.assertEqual(self.budget.usage_checkpoints[-1]['warnings'],['usage_decreased'])
        self.assertFalse(await self.gate.reserve('would_fit_only_after_correction',31))
        self.assertNotIn('would_fit_only_after_correction',self.ledger.snapshot()['requests'])

    async def test_new_reserve_is_added_to_max_seen_and_day_cap_remains(self):
        self.assertTrue(await self.gate.reserve('a',20))
        self.gate.settle('a',10)
        self.checkpoint(130);self.checkpoint(110)
        self.assertTrue(await self.gate.reserve('b',20))
        self.assertEqual(self.budget.totals()[0],Decimal(50))
        self.gate.settle('b',20)
        self.ledger.cap=Decimal(30)
        self.assertFalse(await self.gate.reserve('day_denied',1))
        self.assertEqual(self.budget.reason,'daily_cap')

    async def test_observed_cap_cannot_be_cleared_by_correction(self):
        with self.assertRaisesRegex(ValueError,'shop_cap'):
            self.checkpoint(160)
        self.assertEqual(self.budget.shop_delta,Decimal(60))
        with self.assertRaisesRegex(ValueError,'shop_cap'):
            self.checkpoint(100)
        self.assertFalse(await self.gate.reserve('new',1))
        self.assertEqual(self.budget.reason,'shop_cap')

    async def test_below_baseline_is_error_with_record_and_no_new_reserve(self):
        with self.assertRaisesRegex(ValueError,'usage_below_baseline'):
            self.checkpoint(99)
        self.assertEqual(self.budget.usage_checkpoints[-1]['final_total_vnd'],'99')
        self.assertEqual(self.budget.shop_delta,Decimal(0))
        self.assertFalse(await self.gate.reserve('new',1))

    async def test_pending_and_unknown_never_get_subtracted_by_shop(self):
        self.assertTrue(await self.gate.reserve('u',25))
        with self.assertRaisesRegex(ValueError,'checkpoint_pending'):
            self.checkpoint(100)
        self.gate.mark_unknown('u')
        with self.assertRaisesRegex(ValueError,'unknown'):
            self.checkpoint(120)
        self.assertEqual(self.budget.shop_delta,Decimal(20))
        with self.assertRaisesRegex(ValueError,'unknown'):
            self.checkpoint(100)
        self.assertEqual(self.budget.shop_delta,Decimal(20))
        self.assertGreaterEqual(self.budget.totals()[0],Decimal(25))
        row=self.ledger.cost_snapshot(['u'])['requests']['u']
        self.assertEqual(row['status'],'unknown')
        self.assertEqual(Decimal(row['vnd']),25)
        self.assertFalse(await self.gate.reserve('new',1))
