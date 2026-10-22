"""Trần số lượt có mã riêng và mốc mở lại từ cửa sổ thật, không giả budget."""
from dataclasses import replace
import unittest

from server.brain import test_observe as fixtures
from server.brain.ledger import BudgetLedger
from server.brain.testing_timers import ManualTimers


class ObserveLimitTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.ObserveTests.setUp
    asyncSetUp=fixtures.ObserveTests.asyncSetUp
    asyncTearDown=fixtures.ObserveTests.asyncTearDown
    candidate=fixtures.ObserveTests.candidate
    finish=fixtures.ObserveTests.finish

    async def test_view_limit_reports_retry_then_clears_after_expiry(self):
        self.obs.policy=self.p=replace(self.p,max_views=1)
        self.assertTrue(self.ledger.begin_observe('used',self.p))
        self.ledger.close_observe('used')
        expected=(self.clock.wall()+self.p.window_s)*1000
        self.clock.advance(60)
        await self.candidate();await self.finish()
        self.assertFalse(self.provider.calls)
        self.assertEqual(self.configs[-1]['paused_reason'],'rate_limit')
        self.assertEqual(self.configs[-1]['retry_at_ms'],expected)
        self.clock.advance(3540)
        await self.candidate(baseline_id=2);await self.finish()
        self.assertEqual(len(self.provider.calls),1)
        self.assertIsNone(self.configs[-1]['paused_reason'])
        self.assertIsNone(self.configs[-1]['retry_at_ms'])

    async def test_speech_limit_uses_request_start_not_group_start(self):
        self.p=replace(self.p,max_speeches=1)
        self.assertTrue(self.ledger.begin_observe('speech',self.p))
        self.clock.advance(2)
        self.assertTrue(await self.ledger.reserve_observe('tts',1,'speech','tts',self.p))
        self.ledger.close_observe('speech')
        self.clock.advance(180)
        self.assertEqual(self.ledger.observe_snapshot(self.p)['rate_limit_wait_s'],3420)

    async def test_frame_limit_and_lowered_config_wait_for_enough_slots(self):
        self.assertTrue(self.ledger.begin_observe('frames',self.p))
        self.assertTrue(self.ledger.observe_frame('frames',self.p))
        self.clock.advance(2)
        self.assertTrue(self.ledger.observe_frame('frames',self.p))
        self.ledger.close_observe('frames')
        lowered=replace(self.p,max_frames=1)
        self.assertEqual(self.ledger.observe_snapshot(lowered)['rate_limit_wait_s'],3600)

    async def _dedup_window_after_ledger_restart(self, *, same_image):
        self.engine.timers=ManualTimers()
        self.provider.answer=fixtures.SPEAK
        await self.candidate();await self.finish()
        self.assertEqual(len(self.voice.streams),1)
        # Mở lại SQLite: không được dựa vào cache RAM để giữ cửa sổ chống lặp.
        self.ledger=BudgetLedger(self.ledger.path,20000,clock=self.clock,observe_policy=self.p)
        self.engine.budget=self.obs.ledger=self.ledger
        self.obs.labels.clear()
        self.clock.advance(self.p.window_s-self.p.view_cooldown_s)
        if not same_image: self.image=b'fixture-second-image'
        await self.candidate(baseline_id=2);await self.finish()
        self.assertEqual(len(self.provider.calls),1 if same_image else 2)
        self.assertEqual(len(self.voice.streams),1)
        # Lần bị chặn không kéo dài mốc chống lặp; đúng 3600 s được xem/nói lại.
        self.clock.advance(self.p.view_cooldown_s)
        if not same_image: self.image=b'fixture-third-image'
        await self.candidate(baseline_id=3);await self.finish()
        self.assertEqual(len(self.provider.calls),2 if same_image else 3)
        self.assertEqual(len(self.voice.streams),2)

    async def test_image_dedup_expires_exactly_after_restart(self):
        await self._dedup_window_after_ledger_restart(same_image=True)

    async def test_label_dedup_expires_exactly_after_restart(self):
        await self._dedup_window_after_ledger_restart(same_image=False)
