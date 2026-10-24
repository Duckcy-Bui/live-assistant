"""Kiểm độc lập c40092e: policy exposure đơn điệu, ledger actual riêng."""
from pathlib import Path
import asyncio
from decimal import Decimal
import json
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from server.voice.reviews import usage_settle_fix_review_probe as peer
from server.brain.ledger import BudgetLedger
from server.brain.t570_budget import ExperimentBudget

base = peer.base


class MonotonicReview(peer.FixReviewProbes):
    async def test_new_request_settle_only_releases_its_own_reservation(self):
        # Chỉ assertion policy đổi: reserve→actual không nhả exposure (lead00:40).
        await self.spend('a', 10)
        self.checkpoint(130)
        self.checkpoint(110)
        self.assertTrue(await self.gate.reserve('b', 20))
        before = self.budget.totals()[0]
        self.gate.settle('b', 5, 'final')
        after = self.budget.totals()[0]
        self.assertEqual((before, after), (Decimal(50), Decimal(50)))
        row = self.ledger.cost_snapshot(['b'])['requests']['b']
        self.assertEqual((row['vnd'], row['status']), ('5', 'final'))
        for value in (115, 110, 100, 115):
            self.checkpoint(value)
            self.assertEqual(self.budget.totals()[0], Decimal(50))
        self.assertFalse(await self.gate.reserve('c', 26))
        base.EVIDENCE['new_request_settlement'] = dict(before=str(before), after=str(after),
            ledger_final=row['vnd'], released='0', policy='lead00:40')

    async def test_reserve_peak_pinned_before_immediate_settle_without_poll(self):
        self.assertTrue(await self.gate.reserve('peak', 40))
        # Không gọi totals() giữa reserve và settle.
        pinned = self.budget.exposure_vnd
        self.gate.settle('peak', 1, 'final')
        self.assertEqual(pinned, Decimal(40))
        self.assertEqual(self.budget.exposure_vnd, Decimal(40))
        self.assertFalse(await self.gate.reserve('would_reuse_peak', 21))
        self.assertNotIn('would_reuse_peak', self.ledger.cost_snapshot(['would_reuse_peak'])['requests'])
        base.EVIDENCE['no_poll_peak'] = dict(pinned=str(pinned), actual='1', denied='21')

    async def test_denied_duplicate_and_local_zero_do_not_add_exposure(self):
        await self.spend('a', 20)
        before = self.budget.exposure_vnd
        self.assertEqual(await self.gate.reserve_with_reason('a', 1), 'duplicate')
        self.assertEqual(self.budget.exposure_vnd, before)
        self.assertTrue(await self.gate.reserve('local', 0))
        self.gate.settle('local', 0, 'final')
        self.assertEqual(self.budget.exposure_vnd, before)
        self.assertFalse(await self.gate.reserve('deny', 41))
        self.assertEqual(self.budget.exposure_vnd, before)
        self.assertEqual(self.budget.reason, 'experiment_cap')
        self.assertNotIn('deny', self.ledger.cost_snapshot(['deny'])['requests'])
        # Underlying daily denial cũng không ghim một reserve chưa thành công.
        other = ExperimentBudget(self.ledger, run_cap=60, arm_cap=60)
        other.checkpoint(dict(day=self.ledger.day(), scope='live-assistant-key', total_vnd=100))
        self.ledger.cap = Decimal(20)
        self.assertFalse(await other.arm('A').reserve('day_denied', 1))
        self.assertEqual(other.exposure_vnd, Decimal(0))
        self.assertEqual(other.reason, 'daily_cap')

    async def test_two_arms_concurrent_admission_obeys_shared_cap(self):
        a, b = self.budget.arm('A'), self.budget.arm('B')
        answers = await asyncio.gather(a.reserve('a', 35), b.reserve('b', 35))
        self.assertEqual(sum(answers), 1)
        winner = 'a' if answers[0] else 'b'
        (a if answers[0] else b).settle(winner, 1, 'final')
        self.assertEqual(self.budget.exposure_vnd, Decimal(35))
        self.assertEqual(self.budget.reason, 'experiment_cap')
        self.assertFalse(await a.reserve('later', 1))

    async def test_independent_event_orders_monotonic_without_poll_between_reserve_settle(self):
        counts = dict(reserved=0, denied=0, finalized=0, checkpoint=0, below_baseline=0)
        for seed in range(16):
            rng = random.Random(251048 + seed)
            ledger = BudgetLedger(Path(self.tmp.name)/f'independent-{seed}.sqlite', cap_vnd=20000,
                                  day=self.ledger.day)
            budget = ExperimentBudget(ledger, run_cap=100, arm_cap=100)
            gate = budget.arm('A')
            def cp(value):
                budget.checkpoint(dict(day=ledger.day(), scope='live-assistant-key', total_vnd=value))
            cp(100)
            previous = Decimal(0)
            estimates = {}
            for step in range(24):
                with self.subTest(seed=seed, step=step):
                    event = rng.randrange(4)
                    if event == 0:
                        upper = rng.randint(1, 20)
                        rid = f'{seed}-{step}'
                        before = budget.exposure_vnd
                        accepted = await gate.reserve(rid, upper)
                        if accepted:
                            counts['reserved'] += 1
                            self.assertLessEqual(before + upper, budget.run_cap)
                            # Settle ngay, trước mọi poll totals của reviewer.
                            gate.settle(rid, rng.randint(0, upper), 'estimated')
                            estimates[rid] = Decimal(ledger.cost_snapshot([rid])['requests'][rid]['vnd'])
                        else:
                            counts['denied'] += 1
                            self.assertNotIn(rid, ledger.cost_snapshot([rid])['requests'])
                    elif event == 1 and estimates:
                        rid = rng.choice(sorted(estimates))
                        actual = rng.randint(0, int(estimates.pop(rid)))
                        gate.settle(rid, actual, 'final')
                        self.assertEqual(ledger.cost_snapshot([rid])['requests'][rid]['vnd'], str(actual))
                        counts['finalized'] += 1
                    else:
                        # Nửa seed có below-baseline ở cuối để kiểm save/block.
                        value = 99 if step == 23 and seed % 2 == 0 else 100 + rng.randint(0, 60)
                        try:
                            cp(value)
                        except ValueError as exc:
                            self.assertEqual(exc.args, ('usage_below_baseline',))
                            counts['below_baseline'] += 1
                            self.assertEqual(budget.usage_checkpoints[-1]['final_total_vnd'], '99')
                        counts['checkpoint'] += 1
                    current = budget.exposure_vnd
                    self.assertGreaterEqual(current, previous)
                    self.assertGreaterEqual(current, sum(Decimal(x['vnd']) for x in
                        ledger.cost_snapshot(budget.owners)['requests'].values()))
                    previous = current
        for key in ('reserved', 'denied', 'finalized', 'checkpoint', 'below_baseline'):
            self.assertGreater(counts[key], 0, counts)
        base.EVIDENCE['independent_orders'] = dict(seeds=16, events_per_seed=24,
            seed_base=251048, counts=counts)


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(MonotonicReview))
    base.EVIDENCE.update(candidate='c40092ed959bae5ddc309c838d9f6d26e7acd6b2',
        tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        offline_audit={'blocked_attempts': base.BLOCKED})
    print(json.dumps(base.EVIDENCE, ensure_ascii=False, indent=2))
    sys.exit(not result.wasSuccessful() or bool(base.BLOCKED))
