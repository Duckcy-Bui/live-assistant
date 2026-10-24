"""9 ca voice 1620720c; riêng kỳ vọng nhả reservation cập nhật theo lead00:40."""
from pathlib import Path
import json
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from server.brain.reviews import usage_monotonic_peer_base as base


class FixReviewProbes(base.ReviewProbes):
    async def test_reproduce_headroom_reopened_by_unconfirmed_checkpoint(self):
        await self.spend('a', 10)
        self.checkpoint(130)
        self.checkpoint(110)
        await self.spend('b', 20)
        before = self.budget.totals()[0]
        for value in (110, 110, 115, 120, 130, 110):
            with self.subTest(total=value):
                self.checkpoint(value)
                self.assertEqual(self.budget.totals()[0], Decimal(50))
        admitted = await self.gate.reserve('c', 30)
        base.EVIDENCE['original_P2_retest'] = dict(before=str(before),
            after=str(self.budget.totals()[0]), admitted=admitted,
            excess=str(self.budget.shop_excess_vnd), reason=self.budget.reason)
        self.assertFalse(admitted)
        self.assertEqual(self.budget.reason, 'experiment_cap')

    async def test_new_request_settle_only_releases_its_own_reservation(self):
        await self.spend('a', 10)
        self.checkpoint(130)
        self.checkpoint(110)
        self.assertTrue(await self.gate.reserve('b', 20))
        before = self.budget.totals()[0]
        self.gate.settle('b', 5, 'final')
        after = self.budget.totals()[0]
        self.assertEqual(before - after, Decimal(0))  # lead00:40: exposure không giảm
        for value in (115, 110, 100, 115):
            self.checkpoint(value)
            self.assertEqual(self.budget.totals()[0], Decimal(50))
        self.assertFalse(await self.gate.reserve('c', 26))
        base.EVIDENCE['new_request_settlement'] = dict(before=str(before), after=str(after),
            reserved='20', final='5', released=str(before-after))

    async def test_old_estimated_request_finalizes_before_new_request(self):
        # estimated→final được BudgetLedger/ArmLedger hỗ trợ. High-water vẫn30
        # sau khi a hạ30→5. Request b phát sinh SAU high-water, chưa có sample tăng.
        self.assertTrue(await self.gate.reserve('a', 30))
        self.gate.settle('a', 30, 'estimated')
        self.checkpoint(130)
        self.gate.settle('a', 5, 'final')
        await self.spend('b', 20)
        before = self.budget.totals()[0]
        self.checkpoint(110)
        after = self.budget.totals()[0]
        admitted = await self.gate.reserve('c', 30)
        base.EVIDENCE['estimated_to_final_then_new_request'] = dict(
            a_estimated='30', a_final='5', b_final='20',
            high_water_delta=str(self.budget.shop_delta),
            shop_excess=str(self.budget.shop_excess_vnd),
            exposure_before=str(before), exposure_after=str(after),
            requested='30', admitted=admitted, cap='60',
            actual_billing='not_measured')
        # Assert bất biến cần giữ; đỏ nếu checkpoint trả lại headroom.
        self.assertEqual(after, before)
        self.assertFalse(admitted)

    async def test_old_estimated_request_finalizes_after_new_request(self):
        self.assertTrue(await self.gate.reserve('a', 30))
        self.gate.settle('a', 30, 'estimated')
        self.checkpoint(130)
        await self.spend('b', 20)
        self.gate.settle('a', 5, 'final')
        before = self.budget.totals()[0]
        self.checkpoint(110)
        after = self.budget.totals()[0]
        base.EVIDENCE['estimated_to_final_after_new_request'] = dict(
            exposure_before=str(before), exposure_after=str(after))
        self.assertEqual(after, before)


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(FixReviewProbes))
    base.EVIDENCE.update(parent='c1427d8224807239e5b48362d0acae960dca49d9',
        budget_source_sha256=__import__('hashlib').sha256((Path(__file__).resolve().parents[1]/'t570_budget.py').read_bytes()).hexdigest(),
        tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        offline_audit={'blocked_attempts': base.BLOCKED})
    print(json.dumps(base.EVIDENCE, ensure_ascii=False, indent=2))
    sys.exit(not result.wasSuccessful() or bool(base.BLOCKED))
