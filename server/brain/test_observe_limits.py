"""Trần số lượt có mã riêng và mốc mở lại từ cửa sổ thật, không giả budget."""
from dataclasses import replace
import unittest

from server.brain import test_observe as fixtures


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
