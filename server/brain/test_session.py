"""Test điều phối thật, chỉ thay cổng provider/voice/WS; không mạng, không âm thanh thật."""
import asyncio
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
import unicodedata
import time
from uuid import uuid4

from server.brain.ledger import TurnBudgetGate, BudgetLedger
from server.brain.profiles import load_profiles
from server.brain.session import BrainSession, normalized
from server.brain.test_runtime import FakeProvider, MODEL, RATES
from server.brain.engine import BrainEngine, Policy


# Chốt chống fixture treo, không phải deadline sản phẩm/độ trễ nghiệm thu.
# Ca memory đã được báo mất 6,1s dưới tải; 10s cho phép đợi completion.
FIXTURE_TIMEOUT_S = 10


class FakeContext:
    def __init__(self):
        self.id = 'fixture-session'; self.active = True; self.controls = {'vision': 'on'}
        self.frame = SimpleNamespace(jpeg=b'fixture-jpeg', received_mono=time.monotonic())
        self.messages = []; self.turn = 0; self.frame_requests = 0; self.confirm = True
    async def request_frame(self, reason, timeout):
        self.frame_requests += 1
        if self.frame and self.confirm:
            self.frame.last_confirmed_mono = time.monotonic()
            return self.frame
        return None
    def latest_frame(self): return self.frame
    def next_turn(self): self.turn += 1; return self.turn
    async def send(self, msg): self.messages.append(msg)


class FakeSpeech:
    def __init__(self, voice, turn, budget):
        self.voice, self.turn, self.budget = voice, turn, budget
        self.promoted = False; self.timing = {}; self.cancelled = False; self.text = ''
        self.future = asyncio.get_running_loop().create_future()
        self.request_id = str(uuid4()); self.tts = None; self.ended = False
        self.end_called = asyncio.Event()
    def feed(self, text):
        self.text += text
        if self.tts is None: self.tts = asyncio.create_task(self.synthesize())
    async def synthesize(self):
        if await self.budget.reserve(self.request_id, 3):
            self.budget.settle(self.request_id, 2, 'estimated')
            await self.voice.brain.on_voice_event({'type': 'voice.cost', 'tts_request_id': self.request_id})
    def end(self):
        self.ended = True
        self.end_called.set()
        if self.promoted: self.complete()
    def complete(self):
        if not self.future.done():
            self.future.set_result(SimpleNamespace(completed=True, spoken_text=self.text))
    async def promote(self):
        self.promoted = True; self.timing['promote_ms'] = time.time() * 1000
        self.voice.outputs.append(self.turn)
        if self.ended: self.complete()
    async def cancel(self, reason):
        self.cancelled = True
        if self.tts: await asyncio.gather(self.tts, return_exceptions=True)
        if not self.future.done():
            self.future.set_result(SimpleNamespace(completed=False, spoken_text=''))
    async def done(self): return await asyncio.shield(self.future)


class FakeVoice:
    def __init__(self): self.epoch = 0; self.streams = []; self.outputs = []; self.brain = None
    def set_stt_prompt(self, prompt): self.prompt = prompt; self.epoch += 1; return self.epoch
    def speak(self, turn, *, prefetch=False, budget=None):
        assert prefetch and budget is not None
        stream = FakeSpeech(self, turn, budget); self.streams.append(stream); return stream


class SessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger = BudgetLedger(Path(self.tmp.name) / 'ledger.sqlite3', cap_vnd=100)
        self.policy = Policy(light_hedge_after_s=.04, attempt_first_text_timeout_s=1,
                             total_turn_timeout_s=2, close_timeout_s=.05, hedge_enabled=True)
        self.output = []
    async def emit(self, text): self.output.append(text)

    async def asyncSetUp(self):
        self.ctx, self.voice = FakeContext(), FakeVoice()
        self.provider = FakeProvider([.001] * 20)
        self.rates = {MODEL: {**RATES[MODEL], 'reserve_vnd': 5}}
        self.engine = BrainEngine(self.provider, self.ledger, self.rates, replace(self.policy, hedge_enabled=False))
        self.catalog = load_profiles(Path(__file__).resolve().parents[2] / 'profiles')
        self.traces = []
        self.brain = BrainSession(self.ctx, self.voice, self.engine, self.catalog, trace=self.traces.append)
        self.voice.brain = self.brain
    async def asyncTearDown(self):
        release = getattr(self.provider, 'release', None) or getattr(self.provider, 'wait', None)
        if release: release.set()
        async with asyncio.timeout(FIXTURE_TIMEOUT_S):
            await self.brain.close()
            await self.engine.wait_drained()
    async def test_stop_logs_llm_summary_once_and_close_does_not_repeat(self):
        lines = []
        self.brain.drain_summary.emit = lines.append
        await self.brain.on_client({'type': 'session_stop'})
        await asyncio.gather(*self.brain.drain_summary.tasks.values())
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]['session_id'], self.ctx.id)
        self.assertEqual(lines[0]['reason'], 'session_stop')
        self.assertEqual(lines[0]['phase'], 'drained')
        await self.brain.close()
        await asyncio.gather(*self.brain.drain_summary.tasks.values())
        self.assertEqual(len(lines), 1)
    def partial(self, revision=1, text='Hỏi thử một câu.', turn=1):
        return {'type': 'user.utterance_partial', 'utt_id': turn, 'turn': turn, 'revision': revision,
                'text': text, 'profile_epoch': 1, 'speech_end_mono_ns': time.monotonic_ns()-800_000_000,
                'speech_end_ms': time.time()*1000-800}
    async def draft_ready(self):
        # _run còn đợi promote: không thể await cả draft.task ở đây.
        # Chờ end() của đúng stream; nếu generation lỗi trước end thì báo ngay.
        draft = self.brain.draft
        self.assertIsNotNone(draft)
        ended = asyncio.create_task(draft.speech.end_called.wait())
        try:
            async with asyncio.timeout(FIXTURE_TIMEOUT_S):
                await asyncio.wait((ended, draft.task), return_when=asyncio.FIRST_COMPLETED)
                self.assertIsNotNone(draft.result, f'draft chưa xong: {draft.error}; poisoned={self.engine.poisoned}')
                self.assertTrue(draft.speech.ended)
                self.assertIsNotNone(draft.speech.tts)
                await asyncio.shield(draft.speech.tts)
        finally:
            ended.cancel()
            await asyncio.gather(ended, return_exceptions=True)

    async def final(self, partial):
        event = {**partial, 'type': 'user.utterance', 'from_partial_revision': partial['revision'],
                 'turn_final_ms': time.time()*1000}
        async with asyncio.timeout(FIXTURE_TIMEOUT_S):
            await self.brain.on_voice_event(event)
            draft = self.brain.draft
            await asyncio.shield(draft.task)
            pending=[s.tts for s in self.voice.streams if s.turn==event['turn'] and s.tts]
            if pending: await asyncio.gather(*pending)
        return event

    async def test_prefetch_silent_until_final_then_promote_without_second_llm(self):
        p = self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        self.assertFalse(self.voice.outputs)
        self.assertFalse([m for m in self.ctx.messages if m['type'].startswith('assistant_')])
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 2.4875)
        final = await self.final(p)
        self.assertEqual(self.provider.calls, 1)
        done = [m for m in self.ctx.messages if m['type'] == 'assistant_done'][0]
        self.assertEqual(done['timing']['turn_final_ms'], final['turn_final_ms'])
        self.assertGreaterEqual(done['timing']['promote_ms'], final['turn_final_ms'])
        self.assertEqual(len(self.brain.history), 2)

    async def test_discard_keeps_llm_and_tts_cost_no_output_no_history(self):
        p=self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        await self.brain.on_voice_event({'type':'user.speech_resume','turn':1,'utt_id':1})
        self.assertFalse(self.voice.outputs); self.assertFalse(self.brain.history)
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'], 2.4875)
        self.assertIn('speculative_discarded', [e['type'] for e in self.traces])

    async def test_l22_normalization_settle_and_four_drafts_then_final(self):
        from unittest.mock import patch
        from server.brain.testing_timers import ManualTimers
        self.engine.timers=ManualTimers()
        self.provider.release.set()  # Không dùng delay1ms cho nội dung luôn sẵn.
        self.ctx.controls['vision']='off'  # Test cửa L22, không phụ thuộc tuổi ảnh.
        now=10_000_000_000
        # CPU bị treo >250ms không biến input450ms thành đủ700ms.
        with patch('server.brain.session.time.monotonic_ns',return_value=now):
            too_early={**self.partial(), 'speech_end_mono_ns':now-450_000_000}
            await self.brain.on_voice_event(too_early)
        self.assertEqual(self.provider.calls, 0)
        for i in range(4):
            await self.brain.on_voice_event(self.partial(i+1, f'Câu {i}'))
            await self.draft_ready()
            await self.brain.on_voice_event({'type':'user.speech_resume','turn':1,'utt_id':1})
        await self.brain.on_voice_event(self.partial(5, 'CÂU 3!!!'))
        await self.brain.on_voice_event(self.partial(6, 'Câu khác'))
        self.assertEqual(self.provider.calls,4)
        final={**self.partial(6, 'Câu khác'),'type':'user.utterance',
               'from_partial_revision':6,'turn_final_ms':time.time()*1000}
        await self.brain.on_voice_event(final)
        # Không có mốc chờ3s thật ở helper; chỉ đợi completion của generation.
        await self.brain.draft.task
        self.assertEqual(self.provider.calls,5)

    async def test_cancel_live_draft_estimates_cost_and_two_active_ceiling(self):
        self.provider.delays = [10, 10, .001]
        self.engine.policy = self.policy
        await self.brain.on_voice_event(self.partial())
        await asyncio.wait_for(self.provider.two_active.wait(),FIXTURE_TIMEOUT_S)
        await self.brain.on_voice_event({'type':'user.speech_resume','turn':1,'utt_id':1})
        self.assertEqual(self.provider.active,2)
        self.assertEqual(len(self.engine.draining),2)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],10)
        self.provider.release.set(); await self.engine.wait_drained()
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        self.assertGreater(self.ledger.snapshot()['total_vnd'],0)
        self.assertTrue(all(r['status']=='estimated' for r in self.ledger.snapshot()['requests'].values()))
        await self.final(self.partial(2,'Câu mới'))
        self.assertLessEqual(self.provider.peak,2)

    async def test_image_included_on_two_questions_even_unchanged(self):
        captured=[]
        original=self.provider.stream
        async def stream(*args, **kwargs):
            captured.append(kwargs['image'])
            async for e in original(*args, **kwargs): yield e
        self.provider.stream=stream
        await self.final(self.partial(turn=1)); await self.final(self.partial(turn=2))
        self.assertEqual(captured,[b'fixture-jpeg',b'fixture-jpeg'])

    async def test_vision_pause_cancels_prefetch_and_next_turn_has_no_image(self):
        p=self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        self.ctx.controls['vision']='paused'; self.ctx.frame=None
        await self.brain.on_client({'type':'controls','vision':'paused'})
        self.assertFalse(self.voice.outputs)
        await self.final(p)
        done=[m for m in self.ctx.messages if m['type']=='assistant_done'][0]
        self.assertFalse(done['with_frame'])

    async def test_profile_epoch_keeps_prompt_of_ongoing_utterance(self):
        p=self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        await self.brain.on_client({'type':'profile_set','id':'code'})
        self.assertEqual(self.voice.prompt,self.catalog.get('code').initial_prompt)
        await self.final(p)
        self.assertEqual(self.brain.history[0]['profile'],'chung')

    async def test_bucket_cap_shared_across_revisions_and_tts(self):
        a=TurnBudgetGate(self.ledger,'same',20); b=TurnBudgetGate(self.ledger,'same',20)
        self.assertTrue(await a.reserve('llm',12)); a.mark_unknown('llm')
        self.assertTrue(await b.reserve('tts',8)); b.settle('tts',8,'estimated')
        self.assertFalse(await b.reserve('next',1))
        b.promote(); self.assertTrue(await b.reserve('final',1))
        self.assertEqual(self.ledger.snapshot()['total_vnd'],21)

    async def test_denied_hedge_does_not_cancel_valid_primary(self):
        self.provider.delays=[.08]
        self.engine.policy=self.policy
        gate=TurnBudgetGate(self.ledger,'small',5)
        result=await self.engine.generate('fixture',on_text=self.emit,budget=gate)
        self.assertEqual(result.text,'reply-0'); self.assertEqual(self.provider.calls,1)

    async def test_l25_no_audio_after_final_cancels_tts(self):
        self.brain.policy = replace(self.brain.policy, final_audio_timeout_s=.03)
        p=self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        speech=self.voice.streams[-1]
        speech.complete=lambda: None  # TTS không gửi được byte/ACK, dù LLM đã xong.
        watch_finished = asyncio.Event()
        watch_audio = self.brain._watch_audio
        async def watched(*args):
            try: return await watch_audio(*args)
            finally: watch_finished.set()
        self.brain._watch_audio = watched
        with self.assertRaises(asyncio.CancelledError):
            await self.final(p)
        await asyncio.wait_for(watch_finished.wait(), FIXTURE_TIMEOUT_S)
        self.assertTrue(speech.cancelled)
        self.assertIn('final_audio_timeout',[e['type'] for e in self.traces])
        self.assertEqual(self.provider.active,0)
        self.assertTrue([m for m in self.ctx.messages if m['type']=='notice'])

    async def test_l25_promote_does_not_reset_first_text_deadline(self):
        self.engine.policy=replace(self.engine.policy,attempt_first_text_timeout_s=.4)
        self.provider.delays=[10]
        from server.brain.testing_timers import ManualTimers
        armed = asyncio.Event()
        class DraftTimers(ManualTimers):
            async def _sleep_until(clock, deadline):
                if deadline == .4: armed.set()
                await super()._sleep_until(deadline)
        self.engine.timers = clock = DraftTimers()
        promoted = asyncio.Event()
        trace = self.brain.trace
        def record(event):
            trace(event)
            if event['type'] == 'speculative_promoted': promoted.set()
        self.brain.trace = record
        p=self.partial(); await self.brain.on_voice_event(p)
        async with asyncio.timeout(FIXTURE_TIMEOUT_S):
            await armed.wait()
            clock.advance(.1)  # Cùng tuổi draft100ms, không ngủ wall.
            final = asyncio.create_task(self.final(p))
            try:
                await promoted.wait()
                clock.advance(.301)  # Qua hạn gốc .4, chưa qua hạn .5 nếu bị reset.
                await final
            finally:
                if not final.done(): final.cancel()
                await asyncio.gather(final, return_exceptions=True)
        self.assertEqual(self.brain.draft.error, 'first_text_timeout')
        self.assertEqual(self.provider.calls,1)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],5)
        self.provider.release.set(); await self.engine.wait_drained()
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        self.assertGreater(self.ledger.snapshot()['total_vnd'],0)
        self.assertTrue(all(r['status']=='estimated' for r in self.ledger.snapshot()['requests'].values()))

    async def test_l25_expired_draft_allows_one_fresh_final(self):
        self.engine.policy=replace(self.engine.policy,attempt_first_text_timeout_s=.1)
        self.provider.delays=[10,.001]
        p=self.partial(); await self.brain.on_voice_event(p)
        await asyncio.wait_for(asyncio.shield(self.brain.draft.task),FIXTURE_TIMEOUT_S)
        self.assertTrue(self.brain.draft.finished)
        await self.final(p)
        self.assertEqual(self.provider.calls,2)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],5)
        self.provider.release.set(); await self.engine.wait_drained()
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        self.assertGreater(self.ledger.snapshot()['total_vnd'],0)
        self.assertTrue(all(r['status']=='estimated' for r in self.ledger.snapshot()['requests'].values()))

    async def test_l26_static_old_capture_confirmed_per_draft_and_promoted(self):
        self.ctx.frame.received_mono=time.monotonic()-100
        p=self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        self.assertEqual(self.brain.draft.image,b'fixture-jpeg')
        # Lúc final xác nhận đã hơn2s; draft vẫn giữ snapshot đã xác nhận lúc mở (L26).
        self.ctx.frame.last_confirmed_mono=time.monotonic()-5
        await self.final(p)
        self.assertEqual(self.provider.calls,1); self.assertEqual(self.ctx.frame_requests,1)
        await self.final(self.partial(turn=2))
        self.assertEqual(self.ctx.frame_requests,2)

    async def test_l26_missing_ack_omits_cached_image_and_tells_user(self):
        self.ctx.confirm=False
        p=self.partial(); await self.final(p)
        done=[m for m in self.ctx.messages if m['type']=='assistant_done'][0]
        self.assertFalse(done['with_frame'])
        self.assertIn('Chưa có hình mới. Trợ lý chưa thể xác nhận nội dung hiện tại.',[m.get('message') for m in self.ctx.messages])

    async def test_l26_speech_resume_cancels_frame_wait_without_llm(self):
        waiting=asyncio.Event()
        async def request(reason,timeout):
            waiting.set(); await asyncio.sleep(10)
        self.ctx.request_frame=request
        await self.brain.on_voice_event(self.partial())
        await asyncio.wait_for(waiting.wait(),FIXTURE_TIMEOUT_S)
        await self.brain.on_voice_event({'type':'user.speech_resume','turn':1,'utt_id':1})
        self.assertEqual(self.provider.calls,0)
        self.assertIsNone(self.brain.draft)

    async def test_l27_llm_and_first_tts_fit_shared_40_then_block_more(self):
        a=TurnBudgetGate(self.ledger,'l27'); b=TurnBudgetGate(self.ledger,'l27')
        self.assertEqual(self.brain.policy.speculative_cap_vnd,40)
        self.assertTrue(await a.reserve('llm-first',12))
        self.assertTrue(await b.reserve('tts-first',10.5))
        a.mark_unknown('llm-first'); b.mark_unknown('tts-first')
        self.assertTrue(await a.reserve('llm-second',12))
        self.assertFalse(await b.reserve('tts-second',10.5))
        self.assertEqual(self.ledger.snapshot()['total_vnd'],34.5)
        b.promote()
        self.assertTrue(await b.reserve('tts-second',10.5))
        self.assertEqual(self.ledger.snapshot()['total_vnd'],45)
        # Trần ngày vẫn độc lập với cap soạn sẵn và vẫn chặn sau promote.
        self.ledger.cap=45
        self.assertFalse(await b.reserve('after-day-cap',1))

    async def test_l28_variants_route_model_and_notice_without_rewriting_stt(self):
        captured=[]
        original=self.provider.stream
        async def stream(model,prompt,**kwargs):
            captured.append((model,prompt))
            async for event in original(model,prompt,**kwargs): yield event
        self.provider.stream=stream
        heavy=self.engine.policy.heavy_model
        self.engine.rates[heavy]=dict(self.rates[MODEL])
        for text,expected_heavy in [
            ('Nghĩ kỹ, kiểm tra lỗi này.',True),
            ('… “NGHĨ KĨ”, kiểm tra lỗi này.',True),
            (unicodedata.normalize('NFD','“Nghĩ kĩ” kiểm tra lỗi.'),True),
            ('Vĩ kĩ kiểm tra lỗi này.',False),
            ('Bạn hãy nghĩ kỹ về lỗi.',False),
            ('Nghĩ kỹnăng là gì?',False),
        ]:
            with self.subTest(text=text):
                offset=len(self.ctx.messages)
                await self.brain.on_client({'type':'text_in','text':text})
                await asyncio.wait_for(asyncio.shield(self.brain.draft.task),FIXTURE_TIMEOUT_S)
                self.assertEqual(captured[-1],(heavy if expected_heavy else MODEL,text))
                notices=[m for m in self.ctx.messages[offset:] if m.get('code')=='thinking_deep']
                self.assertEqual(bool(notices),expected_heavy)

    async def test_assistant_done_sentence_counts_null_when_port_lacks_them(self):
        await self.final(self.partial())
        done=[m for m in self.ctx.messages if m['type']=='assistant_done'][0]
        self.assertIsNone(done['sentences_total']); self.assertIsNone(done['sentences_played'])
        self.assertIsNone(done['deferred']); self.assertIsNone(done['failed_segs'])
        for key in ('seg_status','unplayed_segs','reason'): self.assertIsNone(done[key])

    async def test_assistant_done_passes_speaker_sentence_counts(self):
        p=self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        speech=self.voice.streams[-1]
        original=speech.done
        async def done_with_counts():
            result=await original()
            result.sentences_total=3; result.sentences_played=1
            result.deferred=2; result.failed_segs=[1]
            result.seg_status=['played','failed','cancelled']; result.unplayed_segs=[1,2]
            result.reason='final_audio_timeout'
            return result
        speech.done=done_with_counts
        await self.final(p)
        done=[m for m in self.ctx.messages if m['type']=='assistant_done'][0]
        self.assertEqual(done['sentences_total'],3); self.assertEqual(done['sentences_played'],1)
        self.assertEqual(done['deferred'],2); self.assertEqual(done['failed_segs'],[1])
        self.assertEqual(done['seg_status'],['played','failed','cancelled'])
        self.assertEqual(done['unplayed_segs'],[1,2]); self.assertEqual(done['reason'],'final_audio_timeout')

    async def test_l28_partial_ki_variant_selects_sonnet_but_notice_waits_for_final(self):
        self.engine.rates[self.engine.policy.heavy_model]=dict(self.rates[MODEL])
        p=self.partial(text='… Nghĩ kĩ, kiểm tra lỗi này.')
        await self.brain.on_voice_event(p); await self.draft_ready()
        self.assertEqual(self.brain.draft.result.model,self.engine.policy.heavy_model)
        self.assertFalse([m for m in self.ctx.messages if m.get('code')=='thinking_deep'])
        await self.final(p)
        self.assertTrue([m for m in self.ctx.messages if m.get('code')=='thinking_deep'])
        self.assertEqual(self.provider.calls,1)

    async def test_cancel_reason_reaches_first_speaker_cancel(self):
        self.provider.delays=[10]
        started=asyncio.Event()
        original=self.provider.stream
        async def stream(*args, **kwargs):
            started.set()
            async for event in original(*args, **kwargs): yield event
        self.provider.stream=stream
        await self.brain.on_voice_event(self.partial())
        await asyncio.wait_for(started.wait(),FIXTURE_TIMEOUT_S)
        speech=self.brain.draft.speech
        reasons=[]
        cancel=speech.cancel
        async def recording_cancel(reason):
            reasons.append(reason)
            await cancel(reason)
        speech.cancel=recording_cancel
        await self.brain._cancel('final_audio_timeout')
        self.assertEqual(reasons[0],'final_audio_timeout')

    async def test_final_stt_metadata_survives_draft_promotion(self):
        p=self.partial();await self.brain.on_voice_event(p);await self.draft_ready()
        metadata=dict(stt_source='early',stt_wait_ms=17.25,
            stt_early_busy_at_commit=True,voice_after_pause_ms=0)
        await self.final({**p,**metadata})
        done=next(m for m in self.ctx.messages if m['type']=='assistant_done')
        self.assertEqual({k:done['timing'][k] for k in metadata},metadata)
        self.assertEqual(self.provider.calls,1)

    async def test_text_input_has_null_stt_not_fabricated_zero(self):
        from server.brain.stt_metadata import FIELDS
        await self.brain.on_client({'type':'text_in','text':'Câu mẫu.'})
        await self.brain.draft.task
        done=next(m for m in self.ctx.messages if m['type']=='assistant_done')
        self.assertEqual({k:done['timing'][k] for k in FIELDS},{k:None for k in FIELDS})
