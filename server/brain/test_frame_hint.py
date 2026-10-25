"""T4.41: metadata của khung, BrainSession/Engine thật, HTTP/voice giả; không API."""
import asyncio
from dataclasses import replace
from pathlib import Path
from decimal import Decimal
import time
import unittest

from server.app.session import Frame
from server.brain import test_session as fixtures
from server.brain.testing_timers import ManualTimers

SAME = 'Ảnh giống lượt trước\n'
CHANGED = 'Ảnh hiện tại khác ảnh lượt trước\n'


class FrameHintTests(unittest.IsolatedAsyncioTestCase):
    setUp = fixtures.SessionTests.setUp
    asyncTearDown = fixtures.SessionTests.asyncTearDown
    partial = fixtures.SessionTests.partial
    draft_ready = fixtures.SessionTests.draft_ready

    async def asyncSetUp(self):
        await fixtures.SessionTests.asyncSetUp(self)
        self.brain.policy.frame_change_hint = True
        self.engine.timers = ManualTimers()
        # Ca này kiểm metadata, không kiểm cadence provider giả 1ms.
        self.provider.release.set()
        self.ledger.cap = Decimal(20000)
        self.jpeg = (Path(__file__).resolve().parents[2]/'tests/fixtures/terminal-error.jpg').read_bytes()
        self.ctx.frame = Frame(self.jpeg, 1, 1, 10, 0, 0, None,
                               time.monotonic(), time.monotonic(), 1)
        self.calls = []
        original = self.provider.stream
        async def stream(model, prompt, **kwargs):
            self.calls.append((prompt, kwargs))
            async for event in original(model, prompt, **kwargs):
                yield event
        self.provider.stream = stream

    async def final(self, partial):
        event = {**partial, 'type': 'user.utterance',
                 'from_partial_revision': partial['revision'],
                 'turn_final_ms': time.time()*1000}
        # Chốt chống fixture treo; deadline nghiệp vụ vẫn dùng ManualTimers.
        # Không dùng wall 3s của SessionTests.final để chấm việc dựng metadata.
        async with asyncio.timeout(10):
            await self.brain.on_voice_event(event)
            draft = self.brain.draft
            await asyncio.shield(draft.task)
            pending = [s.tts for s in self.voice.streams if s.turn == event['turn'] and s.tts]
            if pending:
                await asyncio.gather(*pending)
        return event

    async def ask(self, turn):
        await self.final(self.partial(turn=turn))
        return self.calls[-1][0]

    async def test_first_then_unchanged_then_new_seq_one_image_only(self):
        self.assertEqual(await self.ask(1), 'Hỏi thử một câu.')
        self.assertEqual(await self.ask(2), SAME+'Hỏi thử một câu.')
        self.ctx.frame = replace(self.ctx.frame, seq=11)
        self.assertEqual(await self.ask(3), CHANGED+'Hỏi thử một câu.')
        self.assertEqual(self.ctx.frame_requests, 3)
        for prompt, args in self.calls:
            self.assertEqual(args['image'], self.jpeg)
            self.assertTrue(all(isinstance(row['content'], str) for row in args['history']))
        self.assertFalse(any('Ảnh giống lượt trước' in row['text'] or
                             'Ảnh hiện tại khác ảnh lượt trước' in row['text'] for row in self.brain.history))

    async def test_epoch_change_with_reused_seq_is_changed(self):
        await self.ask(1)
        self.ctx.frame = replace(self.ctx.frame, epoch=2)
        self.assertTrue((await self.ask(2)).startswith(CHANGED))

    async def test_disabled_flag_preserves_prompt(self):
        self.brain.policy.frame_change_hint = False
        await self.ask(1)
        self.ctx.frame = replace(self.ctx.frame, seq=11)
        self.assertEqual(await self.ask(2), 'Hỏi thử một câu.')

    async def test_missing_or_invalid_metadata_never_guesses(self):
        await self.ask(1)
        for turn, seq in enumerate((None, True, -1), start=2):
            self.ctx.frame = replace(self.ctx.frame, seq=seq)
            self.assertEqual(await self.ask(turn), 'Hỏi thử một câu.')
        self.ctx.frame = replace(self.ctx.frame, seq=11)
        self.assertEqual(await self.ask(5), 'Hỏi thử một câu.')

    async def test_no_ack_or_paused_vision_drops_hint_and_previous_baseline(self):
        await self.ask(1)
        self.ctx.confirm = False
        self.assertEqual(await self.ask(2), 'Không có ảnh hiện tại.\nHỏi thử một câu.')
        self.assertIsNone(self.calls[-1][1]['image'])
        self.ctx.confirm = True
        self.assertEqual(await self.ask(3), 'Hỏi thử một câu.')
        self.ctx.controls['vision'] = 'paused'
        requests = self.ctx.frame_requests
        self.assertEqual(await self.ask(4), 'Nhìn đang tạm dừng. Không có ảnh hiện tại.\nHỏi thử một câu.')
        self.assertEqual(self.ctx.frame_requests, requests)
        self.assertIsNone(self.calls[-1][1]['image'])

    async def test_discarded_revision_does_not_become_previous_turn(self):
        await self.ask(1)
        self.ctx.frame = replace(self.ctx.frame, seq=11)
        p = self.partial(turn=2)
        await self.brain.on_voice_event(p); await self.draft_ready()
        self.assertTrue(self.calls[-1][0].startswith(CHANGED))
        await self.brain.on_voice_event({'type':'user.speech_resume','turn':2,'utt_id':2})
        p = self.partial(turn=2, revision=2, text='Câu hỏi đã bổ sung.')
        await self.brain.on_voice_event(p); await self.draft_ready()
        self.assertEqual(self.calls[-1][0], CHANGED+p['text'])
        calls = len(self.calls)
        await self.final(p)
        self.assertEqual(len(self.calls), calls)  # promote không gọi lại model/khung
        self.assertTrue((await self.ask(3)).startswith(SAME))

    async def test_metadata_changed_before_final_replaces_draft_even_same_bytes(self):
        await self.ask(1)
        p = self.partial(turn=2)
        await self.brain.on_voice_event(p); await self.draft_ready()
        self.assertTrue(self.calls[-1][0].startswith(SAME))
        self.ctx.frame = replace(self.ctx.frame, epoch=2)
        await self.final(p)
        self.assertEqual(len(self.calls), 3)
        self.assertTrue(self.calls[-1][0].startswith(CHANGED))

    async def test_other_profile_and_disconnect_do_not_reuse_baseline(self):
        await self.ask(1)
        await self.brain.on_client({'type':'profile_set','id':'code'})
        event = self.partial(turn=2)
        event['profile_epoch'] = self.voice.epoch
        await self.final(event)
        self.assertEqual(self.calls[-1][0], event['text'])
        await self.brain.on_disconnect()
        await self.final({**self.partial(turn=3), 'profile_epoch':self.voice.epoch})
        self.assertEqual(self.calls[-1][0], 'Hỏi thử một câu.')
        await self.brain.on_client({'type':'session_stop'})
        await self.final({**self.partial(turn=4), 'profile_epoch':self.voice.epoch})
        self.assertEqual(self.calls[-1][0], 'Hỏi thử một câu.')
