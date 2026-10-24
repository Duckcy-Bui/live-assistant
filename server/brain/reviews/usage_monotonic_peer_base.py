"""Bản sao probe voice 3df36831; dùng làm fixture kiểm chéo, không sửa nguồn peer."""
import asyncio
import copy
from decimal import Decimal
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

CHECKOUT = Path(__file__).resolve().parents[3]
MAIN = Path('/home/duckcy/work/live-assistant')
KEYS = Path('/home/duckcy/.config/shopaikey')
BLOCKED = []
EVIDENCE = {}


def audit(event, args):
    forbidden = event in {'socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto'}
    if event in {'open', 'sqlite3.connect'} and args and isinstance(args[0], (str, bytes, os.PathLike)):
        path = Path(os.fsdecode(args[0])).resolve()
        forbidden = path == KEYS or KEYS in path.parents or path == MAIN/'data' or MAIN/'data' in path.parents
    if forbidden:
        BLOCKED.append(event)
        raise AssertionError('offline_io_forbidden:' + event)


sys.addaudithook(audit)
sys.path.insert(0, str(CHECKOUT))
from server.brain.ledger import BudgetLedger
from server.brain.t570_budget import ExperimentBudget
from server.brain.t570_finalize import RunFinalizer


class ReviewProbes(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='voice-usage-review-')
        self.addCleanup(self.tmp.cleanup)
        self.ledger = BudgetLedger(Path(self.tmp.name)/'ledger.sqlite', cap_vnd=20000,
                                   day=lambda: '2026-10-25')
        self.budget = ExperimentBudget(self.ledger, run_cap=60, arm_cap=60)
        self.gate = self.budget.arm('A')
        self.checkpoint(100)

    def checkpoint(self, total):
        self.budget.checkpoint(dict(day=self.ledger.day(), scope='live-assistant-key', total_vnd=total))

    async def spend(self, rid, amount):
        self.assertTrue(await self.gate.reserve(rid, amount))
        self.gate.settle(rid, amount, 'final')

    async def test_reproduce_headroom_reopened_by_unconfirmed_checkpoint(self):
        # Shop đã ghi 30 nhưng ledger mới có 10. Mẫu sau giảm rồi đứng yên:
        # chưa có bằng chứng 20 của request b đã được shop ghi nhận.
        await self.spend('a', 10)
        self.checkpoint(130)
        self.checkpoint(110)
        await self.spend('b', 20)
        before = self.budget.totals()[0]
        self.checkpoint(110)
        after = self.budget.totals()[0]
        admitted = await self.gate.reserve('c', 30)
        EVIDENCE['headroom_reopened'] = dict(
            baseline='100', samples=['100', '130', '110', '110'],
            ledger_before_new='30', max_seen_delta=str(self.budget.shop_delta),
            exposure_before_checkpoint=str(before), exposure_after_checkpoint=str(after),
            requested='30', admitted=admitted, cap='60',
            conservative_exposure_with_new=str(before + 30),
            actual_billed_cost='not_measured', budget_reason=self.budget.reason)
        # Đây là assert tái hiện lỗ hổng, KHÔNG phải assertion yêu cầu đúng.
        self.assertEqual((before, after, admitted), (Decimal(50), Decimal(30), True))
        self.assertIsNone(self.budget.reason)

    async def test_without_intervening_checkpoint_same_request_is_denied(self):
        await self.spend('a', 10)
        self.checkpoint(130)
        self.checkpoint(110)
        await self.spend('b', 20)
        self.assertEqual(self.budget.totals()[0], Decimal(50))
        self.assertFalse(await self.gate.reserve('c', 30))
        self.assertEqual(self.budget.reason, 'experiment_cap')

    async def test_cap_stays_closed_and_unknown_is_not_written_down(self):
        await self.spend('a', 10)
        with self.assertRaisesRegex(ValueError, 'shop_cap'):
            self.checkpoint(160)
        with self.assertRaisesRegex(ValueError, 'shop_cap'):
            self.checkpoint(110)
        self.assertFalse(await self.gate.reserve('c', 1))
        self.assertEqual(self.budget.reason, 'shop_cap')
        self.assertEqual(self.budget.shop_delta, Decimal(60))

    async def test_pending_unknown_keep_sample_and_full_reservation(self):
        self.assertTrue(await self.gate.reserve('u', 25))
        with self.assertRaisesRegex(ValueError, 'checkpoint_pending'):
            self.checkpoint(120)
        self.gate.mark_unknown('u')
        with self.assertRaisesRegex(ValueError, 'unknown'):
            self.checkpoint(110)
        self.assertEqual(self.budget.usage_checkpoints[-1]['final_total_vnd'], '110')
        row = self.ledger.cost_snapshot(['u'])['requests']['u']
        self.assertEqual((row['status'], Decimal(row['vnd'])), ('unknown', Decimal(25)))
        self.assertFalse(await self.gate.reserve('c', 1))

    def sample(self, total):
        return dict(at='2026-10-25T00:30:00+07:00', scope='live-assistant-key',
            key_path='~/.config/shopaikey/live-assistant.key', day=self.ledger.day(),
            day_basis='local_window_cumulative_key', credit_to_vnd='1000',
            total_usage_cents=str(Decimal(total)/10), total_vnd=str(total))

    async def finalize(self, values):
        saves, waits = [], []
        report = {}
        responses = iter(values)
        async def stop(): pass
        async def shutdown(): return {'stopped': True}
        async def drain():
            return dict(pending_ids=[], reserved_count=0, reserved_vnd=0, engine_pending=False)
        async def usage(): return self.sample(next(responses))
        async def wait(offset): waits.append(offset)
        f = RunFinalizer(budget=self.budget, driver=SimpleNamespace(drain=drain),
            controller=SimpleNamespace(stop_new_turns=stop, shutdown=shutdown), usage=usage,
            wait_until=wait, save=lambda: saves.append(copy.deepcopy(report)),
            key_path='~/.config/shopaikey/live-assistant.key', credit_to_vnd=1000,
            offsets=(0, 30, 120))
        state = await f.finish(report)
        return state, saves, waits

    async def test_final_sample_not_max_drives_diff_all_samples_saved(self):
        await self.spend('a', 10)
        self.checkpoint(130)
        state, saves, waits = await self.finalize([130, 120, 110])
        self.assertEqual(waits, [0, 30, 120])
        self.assertEqual([s['total_vnd'] for s in state['snapshots']], ['130', '120', '110'])
        self.assertEqual((state['shop_delta_vnd'], state['max_seen_delta_vnd'], state['diff_vnd']),
                         ('10', '30', '0'))
        self.assertTrue(state['eligible_for_reconciliation_review'])
        self.assertFalse(state['reconciled'])
        self.assertIsNone(state['billing_window_complete'])
        EVIDENCE['final_sample'] = state

    async def test_below_baseline_is_saved_before_block_and_no_next_get(self):
        state, saves, waits = await self.finalize([110, 99, 120])
        self.assertEqual(state['error_code'], 'usage_below_baseline')
        self.assertEqual(waits, [0, 30])
        self.assertEqual([s['total_vnd'] for s in state['snapshots']], ['110', '99'])
        self.assertTrue(any(s['financial_finalization'].get('final_total_vnd') == '99' and
                            s['financial_finalization']['state'] == 'POST_SHUTDOWN_USAGE' for s in saves))
        EVIDENCE['below_baseline'] = state


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReviewProbes))
    EVIDENCE['offline_audit'] = {'blocked_attempts': BLOCKED}
    EVIDENCE['candidate'] = 'f9f831756e5155d5fa828013508c854bf0ca0ae7'
    EVIDENCE['tests_run'] = result.testsRun
    EVIDENCE['failures'] = len(result.failures)
    EVIDENCE['errors'] = len(result.errors)
    print(json.dumps(EVIDENCE, ensure_ascii=False, indent=2))
    sys.exit(not result.wasSuccessful() or bool(BLOCKED))
