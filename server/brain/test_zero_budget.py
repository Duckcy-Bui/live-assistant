"""L-47: tiền 0đ và hủy trước HTTP, SQLite/Speaker thật, cổng ngoài giả."""
import asyncio
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from server.brain.ledger import BudgetLedger, TurnBudgetGate
from server.brain.observe_policy import ObservePolicy
from server.brain.memory_policy import MemoryPolicy
from server.brain import test_deferred_hedge as hedge_fixtures
from server.brain import test_commands as app_fixtures
from server.brain import test_money_pipeline as money_fixtures
from server.brain.test_after_text_deadline import until


class ZeroAdmissionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger = BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3', cap_vnd=100)

    async def test_zero_passes_at_and_above_day_hour_and_bucket_caps(self):
        self.assertTrue(await self.ledger.reserve('spent', 100, bucket='turn', bucket_cap=100))
        self.ledger.observe_policy = replace(ObservePolicy(), hour_vnd=50)
        self.ledger.memory_policy = replace(MemoryPolicy(), hour_vnd=50)
        gate = TurnBudgetGate(self.ledger, 'turn', 40)
        for total in (100, 110):
            if total == 110: self.ledger.settle('spent', total, 'final')
            with self.subTest(total=total):
                self.assertTrue(await gate.reserve('free-'+str(total), 0))
                self.ledger.settle('free-'+str(total), 0, 'final')
                self.assertFalse(await gate.reserve('paid-'+str(total), '.0001'))
                self.assertFalse(await gate.reserve('free-'+str(total), 0))  # Id trùng vẫn bị chặn.
                self.assertEqual(self.ledger.snapshot()['total_vnd'], total)
        self.assertTrue(await gate.reserve_hedge('free-hedge', 0))
        self.ledger.cap = Decimal(0)
        self.assertTrue(await self.ledger.reserve('free-zero-cap', 0))
        self.assertFalse(await self.ledger.reserve('paid-zero-cap', 1))

    async def test_zero_in_observe_memory_still_requires_live_group(self):
        obs, mem = ObservePolicy(), MemoryPolicy()
        self.ledger.cap = Decimal(1000)
        self.assertTrue(self.ledger.begin_observe('obs', obs))
        self.assertTrue(self.ledger.begin_memory('mem', mem, summary=False, speak=True))
        self.assertTrue(await self.ledger.reserve('spent', 100))
        # Hạ trần sau admission: giọng trong máy không tiêu thêm ngân sách.
        self.ledger.cap = Decimal(10)
        obs = replace(obs, observe_vnd=0)
        mem = replace(mem, memory_vnd=0)
        self.assertTrue(await self.ledger.reserve_observe('o-free', 0, 'obs', 'tts', obs))
        self.assertTrue(await self.ledger.reserve_memory('m-free', 0, 'mem', 'tts', mem))
        self.assertFalse(await self.ledger.reserve_observe('o-paid', 1, 'obs', 'tts', obs))
        self.assertFalse(await self.ledger.reserve_memory('m-paid', 1, 'mem', 'tts', mem))
        self.ledger.close_observe('obs'); self.ledger.close_memory('mem')
        self.assertFalse(await self.ledger.reserve_observe('o-closed', 0, 'obs', 'tts', obs))
        self.assertFalse(await self.ledger.reserve_memory('m-closed', 0, 'mem', 'tts', mem))
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 100)

    async def test_invalid_amount_or_id_not_accepted_as_free(self):
        for amount in (-1, 'nan', 'inf'):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                await self.ledger.reserve('invalid', amount)
        with self.assertRaises(ValueError): await self.ledger.reserve('', 0)

    async def cancellation(self, *, hedge, after_commit):
        entered = asyncio.Event()
        release = threading.Event()
        loop = asyncio.get_running_loop()
        original = self.ledger._reserve
        rid = f'cancel-{hedge}-{after_commit}'
        def blocked(*args):
            result = original(*args) if after_commit else None
            loop.call_soon_threadsafe(entered.set)
            if not release.wait(10): raise AssertionError('test chưa giải phóng thread SQLite')
            return result if after_commit else original(*args)
        with patch.object(self.ledger, '_reserve', blocked):
            reserve = self.ledger.reserve_hedge if hedge else self.ledger.reserve
            task = asyncio.create_task(reserve(rid, 20))
            try:
                await entered.wait()
                task.cancel()
                with self.assertRaises(asyncio.CancelledError): await task
            finally: release.set()
            status = 'final' if hedge else 'unknown'
            await until(lambda: self.ledger.snapshot()['requests'].get(rid, {}).get('status') == status)
        self.assertEqual(self.ledger.snapshot()['requests'][rid],
                         {'vnd': 0.0 if hedge else 20.0, 'status': status})

    async def test_unsent_hedge_cancel_before_sqlite_commit_is_zero_final(self):
        await self.cancellation(hedge=True, after_commit=False)

    async def test_unsent_hedge_cancel_after_sqlite_commit_is_zero_final(self):
        await self.cancellation(hedge=True, after_commit=True)

    async def test_other_cancelled_reservations_keep_unknown(self):
        await self.cancellation(hedge=False, after_commit=False)


class UnsentPromotedHedgeTests(unittest.IsolatedAsyncioTestCase):
    setUp = hedge_fixtures.DeferredHedgeTests.setUp
    asyncSetUp = hedge_fixtures.DeferredHedgeTests.asyncSetUp
    asyncTearDown = hedge_fixtures.DeferredHedgeTests.asyncTearDown
    partial = hedge_fixtures.DeferredHedgeTests.partial
    step = hedge_fixtures.DeferredHedgeTests.step
    promote = hedge_fixtures.DeferredHedgeTests.promote
    begin = hedge_fixtures.DeferredHedgeTests.begin
    deferred = hedge_fixtures.DeferredHedgeTests.deferred

    async def cancelled_during_second_reserve(self, after_commit):
        partial = await self.begin()
        await self.deferred()
        loop = asyncio.get_running_loop()
        entered = asyncio.Event(); release = threading.Event(); ids = []
        original = self.ledger._reserve
        def blocked(*args):
            ids.append(args[0])
            self.assertIsNotNone(args[3])  # Bucket giữ danh tính sau promote.
            self.assertIsNone(args[4])  # Admission thứ hai không kiểm trần bucket.
            result = original(*args) if after_commit else None
            loop.call_soon_threadsafe(entered.set)
            if not release.wait(10): raise AssertionError('test chưa giải phóng thread SQLite')
            return result if after_commit else original(*args)
        with patch.object(self.ledger, '_reserve', blocked):
            try:
                await self.promote(partial, 4.07)
                await entered.wait()
                await self.brain.on_voice_event({'type': 'user.speech_resume', 'turn': 1, 'utt_id': 1})
            finally: release.set()
            await until(lambda: self.ledger.snapshot()['requests'].get(ids[0], {}).get('status') == 'final')
        self.assertEqual(self.http.calls, [0])
        self.assertEqual(self.ledger.snapshot()['requests'][ids[0]], {'status': 'final', 'vnd': 0.0})
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 25)
        row = self.brain._cost(1)['last']
        attempt = next(a for a in row['llm_attempts'] if a['request_id'] == ids[0])
        self.assertEqual((attempt['cost_status'], attempt['vnd']), ('final', 0))
        self.assertEqual(len(row['llm_attempts']), 2)
        await self.step(8.021)
        await self.engine.wait_drained()
        self.assertFalse(self.engine.draining)

    async def test_cancel_before_second_commit_final_zero_in_cost_row(self):
        await self.cancelled_during_second_reserve(False)

    async def test_cancel_after_second_commit_final_zero_in_cost_row(self):
        await self.cancelled_during_second_reserve(True)


class FreeLocalReplyTests(unittest.IsolatedAsyncioTestCase):
    setUp = app_fixtures.AppCommandTests.setUp
    asyncSetUp = app_fixtures.AppCommandTests.asyncSetUp
    asyncTearDown = app_fixtures.AppCommandTests.asyncTearDown
    final = app_fixtures.AppCommandTests.final

    async def test_local_reply_and_local_tts_still_play_at_day_cap(self):
        self.assertTrue(await self.ledger.reserve('spent', self.ledger.cap))
        for turn, engine in enumerate(('vieneu_local', 'piper'), start=1):
            with self.subTest(engine=engine):
                self.app.voice.session.engine = money_fixtures.KnownTts(engine, 0)
                self.audio.clear()
                await self.final('Nghĩ kỹ', turn)
                self.assertEqual(self.provider.calls, 0)
                self.assertTrue(self.audio)
                row = self.brain._cost(turn)['last']
                self.assertEqual(row['total_vnd'], 0)
                self.assertEqual(row['tts_by_engine'][engine]['vnd'], 0)
                self.assertFalse(row['unknown'])
                self.assertTrue(row['completed'])
        self.assertFalse(await self.ledger.reserve('shop-paid', '.01'))
        self.assertEqual(self.ledger.snapshot()['total_vnd'], float(self.ledger.cap))
