"""T5.86: chứng minh hiện trạng trước sửa; controller thật, provider/ảnh giả."""
import asyncio
from types import SimpleNamespace
import unittest

from . import test_observe as fixtures
from .testing_timers import ManualTimers


class CursorCurrentBehaviorTests(unittest.IsolatedAsyncioTestCase):
    setUp = fixtures.ObserveTests.setUp
    asyncSetUp = fixtures.ObserveTests.asyncSetUp
    asyncTearDown = fixtures.ObserveTests.asyncTearDown
    candidate = fixtures.ObserveTests.candidate
    finish = fixtures.ObserveTests.finish

    async def run_with_replacement(self, jpeg):
        self.engine.timers = ManualTimers()
        self.provider.answer = fixtures.SPEAK
        self.provider.wait = asyncio.Event()
        await self.candidate()
        await asyncio.wait_for(self.provider.entered.wait(), 1)
        self.ctx.frame = SimpleNamespace(jpeg=jpeg, observe=dict(self.meta),
            last_confirmed_mono=self.clock.mono(), diff_bp=1, seq=2)
        self.provider.wait.set()
        await self.finish()

    async def test_tiny_frame_change_discards_reply_with_same_observe_revision(self):
        await self.run_with_replacement(self.image + b'-cursor-only-fixture')
        self.assertEqual(len(self.provider.calls), 1)
        self.assertFalse(self.voice.streams)
        self.assertEqual(self.resets[-1][1], 'frame_changed')
        self.assertGreater(self.ledger.snapshot()['total_vnd'], 0)
        self.assertEqual(self.ledger.observe_snapshot(self.p)['views'], 1)

    async def test_new_sequence_with_same_jpeg_can_speak(self):
        await self.run_with_replacement(self.image)
        self.assertEqual(len(self.voice.streams), 1)
        self.assertEqual(self.resets[-1][1], 'spoken')
