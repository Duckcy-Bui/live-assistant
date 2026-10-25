"""Review offline T4.100: brain + SpeechStream thật, engine đang xếp hàng giả."""
import asyncio
# Watchdog fixture cho Event/task/SQLite dưới tải; không phải hạn nghiệp vụ.
from server.brain.test_session import FIXTURE_TIMEOUT_S
import unittest
from server.brain import test_after_text_deadline as fixture
from server.voice.speaker import SpeechStream
from server.voice.config import TtsConfig

class QueuedEngine:
    name='vieneu_local'; sample_rate=24000; reports_start=True; cancel_billing='free'
    def __init__(self): self.entered=asyncio.Event(); self.closed=asyncio.Event()
    async def synth(self, text, meta=None):
        self.entered.set()
        try:
            await asyncio.Future()  # chưa có M, chưa có audio
            yield b''
        finally: self.closed.set()
    def cost_vnd(self, *args): return 0.0

class ReviewTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixture.DraftDeadlineTests.setUp
    partial=fixture.DraftDeadlineTests.partial
    step=fixture.DraftDeadlineTests.step
    start_draft=fixture.DraftDeadlineTests.start_draft
    promote=fixture.DraftDeadlineTests.promote
    asyncTearDown=fixture.DraftDeadlineTests.asyncTearDown
    async def asyncSetUp(self):
        await fixture.DraftDeadlineTests.asyncSetUp(self)
        self.queued=QueuedEngine(); self.events=[]; self.audio=[]; self.controls=[]
        async def audio(value): self.audio.append(value)
        async def control(value): self.controls.append(value)
        async def emit(value):
            self.events.append(value)
            await self.brain.on_voice_event(value)
        def speak(turn, *, prefetch=False, budget=None):
            s=SpeechStream(turn,self.queued,TtsConfig(engine='fake',timeout_s=6),
                send_audio=audio,send_control=control,emit=emit,budget=budget,prefetch=prefetch)
            self.voice.streams.append(s)
            return s
        self.voice.speak=speak
    async def queued_draft(self):
        p=await self.start_draft()
        self.brain.draft.speech.feed('Câu đủ dài để bắt đầu tổng hợp giọng nói đang xếp hàng.')
        await asyncio.wait_for(self.queued.entered.wait(),FIXTURE_TIMEOUT_S)
        return p
    async def test_queue_30_does_not_extend_brain_final_12(self):
        p=await self.queued_draft();await self.promote(p,4)
        d=self.brain.draft;watch=d.audio_watchdog
        await self.step(15.9)
        self.assertFalse(self.queued.closed.is_set())
        await self.step(16.01)
        await asyncio.wait_for(watch,FIXTURE_TIMEOUT_S)
        self.assertTrue(self.queued.closed.is_set())
        result=await d.speech.done()
        self.assertEqual(result.reason,'final_audio_timeout')
        self.assertFalse(result.completed);self.assertFalse(self.audio)
        self.assertTrue(any(e.get('code')=='provider_error' for e in self.ctx.messages))
        await fixture.until(lambda:any(e.get('type')=='voice.cost' for e in self.events))
        cost=next(e for e in self.events if e.get('type')=='voice.cost')
        self.assertEqual((cost['vnd'],cost['cost_status']),(0.0,'final'))
        self.assertFalse(self.http.bodies[0].closed)  # LLM drain vẫn sống
    async def test_stop_closes_queued_tts_without_waiting_queue_cap(self):
        p=await self.queued_draft();await self.promote(p,4)
        d=self.brain.draft
        await asyncio.wait_for(self.brain.on_client({'type':'session_stop'}),FIXTURE_TIMEOUT_S)
        self.assertTrue(self.queued.closed.is_set())
        self.assertEqual((await d.speech.done()).reason,'user_stop')
        self.assertFalse(self.audio)
