"""Observe controller thật, đồng hồ/quyền/frame/provider/TTS inject, không API."""
import asyncio
from dataclasses import replace
import json
from types import SimpleNamespace
import unittest

from server.brain import test_session as fixtures
from server.brain.observe import Observer
from server.brain.observe_policy import ObservePolicy
from server.brain.observe_prompt import parse_decision, system_prompt
from server.brain.providers import StreamEvent, Usage
from server.brain.test_observe_budget import FakeClock
from server.brain.testing_timers import ManualTimers

SILENT='{"quyet_dinh":"im","dau_hieu":"","cau":""}'
SPEAK=json.dumps({'quyet_dinh':'noi','dau_hieu':'ModuleNotFoundError','cau':'Ảnh báo thiếu thư viện; bạn kiểm tra môi trường nhé.'},ensure_ascii=False)


class JsonTests(unittest.TestCase):
    def test_strict_decision_and_one_sentence(self):
        p=ObservePolicy()
        self.assertEqual(parse_decision(SILENT,p)['quyet_dinh'],'im')
        self.assertEqual(parse_decision(SPEAK,p)['quyet_dinh'],'noi')
        valid={'quyet_dinh':'noi','dau_hieu':'Lỗi','cau':'Bạn kiểm tra file.py ở môi trường Python nhé.'}
        self.assertIsNotNone(parse_decision(json.dumps(valid),p))
        bad=[{},[],None,{'quyet_dinh':'im','dau_hieu':'a','cau':''},
             {**valid,'extra':'x'},{**valid,'quyet_dinh':True},{**valid,'cau':12},
             {**valid,'dau_hieu':'a'*65},{**valid,'cau':'Một câu. Câu thứ hai.'},
             {**valid,'cau':'- Hãy kiểm tra thư viện.'},{**valid,'cau':'Bạn mở `file.py`.'},
             {**valid,'cau':'Bạn mở file'}, {**valid,'cau':' '.join(['từ']*13)+'.'},
             {**valid,'cau':'a'*161+'.'}, {**valid,'cau':'Câu\nkhác.'}]
        for value in bad:
            with self.subTest(value=value): self.assertIsNone(parse_decision(json.dumps(value),p))
        self.assertIsNone(parse_decision('```json\n'+SPEAK+'\n```',p))
        self.assertIsNone(parse_decision('{"quyet_dinh":"im","quyet_dinh":"noi","dau_hieu":"","cau":""}',p))
        for profile in ('code','nestwidget','viet-tai-lieu','chung'):
            self.assertLessEqual(len(system_prompt(profile,p).encode()),p.max_prompt_bytes)


class JsonProvider:
    def __init__(self):
        self.answer=SILENT; self.calls=[]; self.active=0; self.closed=0
        self.entered=asyncio.Event(); self.wait=None; self.after_reply=lambda:None
    async def stream(self,model,prompt,**kwargs):
        self.calls.append((model,prompt,kwargs)); self.active+=1; self.entered.set()
        try:
            if self.wait: await self.wait.wait()
            self.after_reply()
            yield StreamEvent('text',text=self.answer)
            yield StreamEvent('usage',usage=Usage(100,10))
            yield StreamEvent('done')
        finally:
            self.active-=1; self.closed+=1
    async def aclose(self): pass


class PaidSpeech(fixtures.FakeSpeech):
    feed_sentence=fixtures.FakeSpeech.feed
    def __init__(self,*args): super().__init__(*args); self.completing=None
    async def synthesize(self):
        if not await self.budget.reserve(self.request_id,3): return False
        self.budget.settle(self.request_id,2,'estimated')
        await self.voice.brain.on_voice_event({'type':'voice.cost','tts_request_id':self.request_id})
        self.timing['tts_first_byte_ms']=1
        return True
    def complete(self):
        if self.completing is None: self.completing=asyncio.create_task(self._complete())
    async def _complete(self):
        paid=await self.tts if self.tts else False
        if not self.future.done(): self.future.set_result(SimpleNamespace(completed=paid,spoken_text=self.text if paid else ''))


class ObserveTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.SessionTests.setUp
    asyncTearDown=fixtures.SessionTests.asyncTearDown
    async def asyncSetUp(self):
        await fixtures.SessionTests.asyncSetUp(self)
        self.clock=FakeClock(); self.ledger.clock=self.clock
        self.ledger.cap=__import__('decimal').Decimal(20000)
        self.p=ObservePolicy()
        self.ledger.observe_policy=self.p
        self.provider=JsonProvider(); self.engine.provider=self.provider
        self.engine.policy=replace(self.engine.policy,hedge_enabled=True,light_hedge_after_s=.005)
        self.brain.policy.observe=True
        self.obs=self.brain.observer=Observer(self.brain,self.p,autowake=False)
        self.voice.state='idle'
        def speak(turn,*,prefetch=False,budget=None):
            st=PaidSpeech(self.voice,turn,budget); self.voice.streams.append(st); return st
        self.voice.speak=speak
        self.ctx.controls={'vision':'on','listen':'on'}
        self.ctx.sharing={'active':True}
        self.configs=[]; self.resets=[]; self.frames=[]
        async def set_observe(**config): self.configs.append(config)
        async def reset(baseline,reason,**kwargs): self.resets.append((baseline,reason,kwargs))
        self.ctx.set_observe=set_observe; self.ctx.observe_reset=reset
        self.meta={'source_epoch':1,'baseline_id':1,'revision':1,'visible':True,
                   'change_bp':800,'tile_max_bp':0,'stable_ms':2000,'visual_idle_ms':None}
        self.image=b'fixture-jpeg'; self.frame_wait=None; self.frame_entered=asyncio.Event()
        async def frame(reason,timeout,**kwargs):
            self.frames.append((reason,kwargs)); self.frame_entered.set()
            if self.frame_wait: await self.frame_wait.wait()
            self.ctx.frame=SimpleNamespace(jpeg=self.image,received_mono=self.clock.mono(),
                last_confirmed_mono=self.clock.mono(),observe=dict(self.meta))
            return self.ctx.frame if self.ctx.confirm else None
        self.ctx.request_frame=frame
        await self.brain.on_client({'type':'observe_set','enabled':True})
        self.clock.advance(10)

    async def candidate(self,**overrides):
        self.meta.update(overrides)
        await self.brain.on_client({'type':'observe_candidate',**self.meta})
    async def finish(self):
        # Fixture từng hết 2s dưới tải; cùng watchdog 10s như T5.84c,
        # bao cả task và TTS. Đây không phải SLA/deadline của sản phẩm.
        async with asyncio.timeout(fixtures.FIXTURE_TIMEOUT_S):
            task=self.obs.task
            if task: await asyncio.shield(task)
            for st in self.voice.streams:
                if st.tts: await asyncio.shield(st.tts)
    async def next_candidate(self,*,seconds=60):
        self.clock.advance(seconds)
        self.meta['baseline_id']+=1
        self.image+=b'-new'
        await self.candidate()

    async def test_master_false_and_optin_and_initial_baseline_no_call(self):
        self.assertFalse(self.provider.calls)
        await self.brain.on_client({'type':'observe_set','enabled':False})
        await self.candidate()
        self.assertFalse(self.frames)
        self.brain.policy.observe=False
        await self.brain.on_client({'type':'observe_set','enabled':True})
        self.assertFalse(self.obs.enabled)
        await self.candidate()
        self.assertFalse(self.provider.calls)

    async def test_silent_json_never_reaches_tts_no_hedge_and_cost(self):
        await self.candidate(); await self.finish()
        self.assertEqual(len(self.provider.calls),1)
        self.assertEqual(self.provider.calls[0][0],self.engine.policy.light_model)
        self.assertEqual(self.provider.calls[0][2]['max_tokens'],128)
        self.assertFalse(self.voice.streams)
        self.assertFalse([m for m in self.ctx.messages if m['type']=='assistant_text'])
        self.assertAlmostEqual(self.ledger.observe_snapshot(self.p)['observe_vnd'],.4875)
        self.assertEqual(self.ledger.observe_snapshot(self.p)['held_vnd'],0)

    async def test_valid_sentence_only_after_json_ack_history_and_own_timing(self):
        self.provider.answer=SPEAK
        await self.candidate(); await self.finish()
        self.assertEqual(len(self.voice.streams),1)
        self.assertNotIn('quyet_dinh',self.voice.streams[0].text)
        done=[m for m in self.ctx.messages if m['type']=='assistant_done'][0]
        self.assertEqual(done['source'],'observe')
        row=self.brain._cost()['last']
        self.assertEqual(row['turn'],done['turn'])
        self.assertGreater(row['llm_vnd'],0); self.assertGreater(row['tts_vnd'],0)
        self.assertEqual(row['total_vnd'],self.ledger.snapshot()['total_vnd'])
        self.assertIn('observe_eligible_ms',done['timing'])
        self.assertNotIn('turn_final_ms',done['timing'])
        self.assertEqual(self.brain.history[0]['kind'],'observe')
        self.assertEqual(self.brain.resume_messages()[0]['items'][0]['source'],'observe')
        self.assertEqual(self.ledger.observe_snapshot(self.p)['speeches'],1)
        self.assertAlmostEqual(self.ledger.observe_snapshot(self.p)['observe_vnd'],2.4875)

    async def test_thresholds_full_small_and_stability(self):
        await self.candidate(change_bp=799,stable_ms=2000)
        self.assertFalse(self.frames)
        await self.candidate(change_bp=800,stable_ms=1999)
        self.assertFalse(self.frames)
        await self.candidate(change_bp=99,tile_max_bp=2500,stable_ms=2000)
        self.assertFalse(self.frames)
        await self.candidate(change_bp=100,tile_max_bp=2499)
        self.assertFalse(self.frames)
        await self.candidate(change_bp=100,tile_max_bp=2500)
        await self.finish()
        self.assertEqual(len(self.provider.calls),1)

    async def test_idle_and_both_quiet_windows_and_candidate_expiry(self):
        from server.brain.testing_timers import ManualTimers
        self.engine.timers=ManualTimers() # frame/cooldown dùng self.clock; deadline LLM chỉ tiến khi test cho phép.
        self.voice.state='speaking'
        await self.candidate(); self.assertIsNone(self.obs.task)
        self.clock.advance(120)
        self.voice.state='idle'
        await self.obs.tick(); await self.finish() # exactly 120 remains valid
        self.assertEqual(len(self.provider.calls),1)
        self.voice.state='user_speaking'
        await self.next_candidate()
        self.clock.advance(120.01)
        self.voice.state='idle'
        await self.obs.tick()
        self.assertEqual(len(self.provider.calls),1)
        self.assertEqual(self.resets[-1][1],'expired')
        self.obs.user_last=self.clock.mono(); self.obs.assistant_last=self.clock.mono()
        await self.next_candidate(seconds=0)
        self.assertIsNone(self.obs.task if not self.obs.task or not self.obs.task.done() else None)
        self.clock.advance(9.99); await self.obs.tick()
        self.assertEqual(len(self.provider.calls),1)
        self.clock.advance(.01); await self.obs.tick(); await self.finish()
        self.assertEqual(len(self.provider.calls),2)

    async def test_no_observe_while_turn_pending_or_engine_busy_or_draft(self):
        self.engine.timers=ManualTimers() # Kiểm cửa busy/draft, không đo tốc độ fixture dưới tải.
        self.obs.user_busy=True
        await self.candidate(); self.assertIsNone(self.obs.task)
        self.obs.user_busy=False; self.engine.busy=True
        await self.obs.tick(); self.assertIsNone(self.obs.task)
        self.engine.busy=False; self.brain.draft=SimpleNamespace(finished=False)
        await self.obs.tick(); self.assertIsNone(self.obs.task)
        self.brain.draft=None; await self.obs.tick(); await self.finish()
        self.assertEqual(len(self.provider.calls),1)

    async def test_permission_loss_and_stale_or_incomplete_frame_fail_closed(self):
        for setting,value in [('listen','paused'),('vision','paused')]:
            self.ctx.controls[setting]=value
            await self.candidate(); self.assertIsNone(self.obs.task)
            self.ctx.controls[setting]='on'
        self.ctx.sharing=None; await self.obs.tick(); self.assertIsNone(self.obs.task)
        self.ctx.sharing={'active':True}
        self.ctx.confirm=False
        await self.obs.tick(); await self.finish()
        self.assertFalse(self.provider.calls)
        self.assertEqual(len(self.frames),1)

    async def test_invalid_json_charged_no_repair_or_retry(self):
        self.provider.answer='```json\n'+SPEAK+'\n```'
        await self.candidate(); await self.finish()
        self.assertEqual(len(self.provider.calls),1)
        self.assertFalse(self.voice.streams)
        self.assertGreater(self.ledger.observe_snapshot(self.p)['observe_vnd'],0)

    async def test_same_image_and_user_snapshot_do_not_call_again(self):
        await self.candidate(); await self.finish()
        self.clock.advance(60); self.meta['baseline_id']+=1
        await self.candidate(); await self.finish()
        self.assertEqual(len(self.provider.calls),1)
        self.clock.advance(60); self.meta['baseline_id']+=1; self.image=b'question-image'
        self.obs.mark_question_frame(SimpleNamespace(jpeg=self.image),self.brain.profile)
        await self.candidate(); await self.finish()
        self.assertEqual(len(self.provider.calls),1)

    async def test_same_label_different_image_is_not_spoken_again(self):
        self.provider.answer=SPEAK
        await self.candidate(); await self.finish()
        await self.next_candidate(seconds=180); await self.finish()
        self.assertEqual(len(self.provider.calls),2)
        self.assertEqual(len(self.voice.streams),1)

    async def test_expired_frame_recheck_max_two_and_no_wrong_image_speech(self):
        from server.brain.testing_timers import ManualTimers
        self.engine.timers=ManualTimers()
        self.provider.answer=SPEAK
        self.provider.after_reply=lambda:self.clock.advance(3)
        await self.candidate(); await self.finish()
        self.assertEqual(len(self.frames),2)
        self.assertEqual(len(self.voice.streams),1)
        def change(): self.clock.advance(3); self.image=b'changed-during-model'
        self.provider.after_reply=change # cấu hình trước khi tạo task, không dựa vào scheduling.
        await self.next_candidate(seconds=180)
        await self.finish()
        self.assertEqual(len(self.voice.streams),1)

    async def test_barge_in_cancels_one_attempt_estimated_and_no_late_audio(self):
        self.provider.wait=asyncio.Event()
        await self.candidate()
        await asyncio.wait_for(self.provider.entered.wait(),fixtures.FIXTURE_TIMEOUT_S)
        await asyncio.sleep(.02) # hedge thường 5 ms; nhánh observe phải chỉ một request
        self.assertEqual(len(self.provider.calls),1)
        await self.brain.on_voice_event({'type':'user.speech_start','turn':1,'utt_id':1,'was_speaking':False})
        self.assertEqual(self.provider.active,1)
        self.assertEqual(len(self.engine.draining),1)
        self.provider.wait.set(); await self.engine.wait_drained()
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        self.assertGreater(self.ledger.snapshot()['total_vnd'],0)
        self.assertTrue(all(r['status']=='estimated' for r in self.ledger.snapshot()['requests'].values()))
        self.assertFalse(self.voice.outputs)
        self.assertEqual(self.ledger.observe_snapshot(self.p)['held_vnd'],0)

    async def test_invalidate_immediately_cancels_before_next_stable_candidate(self):
        self.provider.wait=asyncio.Event()
        await self.candidate(); await asyncio.wait_for(self.provider.entered.wait(),fixtures.FIXTURE_TIMEOUT_S)
        await self.brain.on_client({'type':'observe_invalidate','source_epoch':1,'baseline_id':1,
                                    'revision':2,'visible':False})
        self.assertEqual(self.provider.active,1)
        self.provider.wait.set(); await self.engine.wait_drained()
        self.assertEqual(self.provider.active,0)
        self.assertFalse(self.voice.streams)
        self.assertEqual(self.resets[-1][2]['revision'],1) # Không reset revision mới.
        self.assertFalse(self.obs.visible)

    async def test_toggle_profile_disconnect_do_not_reset_persistent_counters(self):
        await self.candidate(); await self.finish()
        await self.brain.on_client({'type':'observe_set','enabled':False})
        await self.brain.on_client({'type':'observe_set','enabled':True})
        self.assertEqual(self.ledger.observe_snapshot(self.p)['views'],1)
        await self.brain.on_client({'type':'profile_set','id':'code'})
        self.assertFalse(self.obs.enabled)
        await self.brain.on_client({'type':'observe_set','enabled':True})
        await self.brain.on_disconnect()
        self.assertFalse(self.obs.enabled)
        self.assertEqual(self.ledger.observe_snapshot(self.p)['views'],1)

    async def test_no_stuck_inference_from_live_assistant_page_interaction(self):
        self.engine.timers=ManualTimers() # Tuổi trang dùng FakeClock, không đo deadline LLM.
        await self.candidate(interaction_age_ms=1000000,visual_idle_ms=None)
        await self.finish()
        self.assertFalse(json.loads(self.provider.calls[-1][1])['duoc_goi_y'])
        await self.next_candidate(seconds=90); self.meta['visual_idle_ms']=90000
        await self.finish()
        self.assertTrue(json.loads(self.provider.calls[-1][1])['duoc_goi_y'])

    def real_speaker(self,tts):
        from server.voice.speaker import SpeechStream
        from server.voice.config import TtsConfig
        self.audio=[]
        async def audio(packet): self.audio.append(packet)
        async def emit(event):
            if self.ctx.active: await self.brain.on_voice_event(event)
        def speak(turn,*,prefetch=False,budget=None):
            async def control(msg):
                await self.ctx.send(msg)
                if msg['type']=='tts_end':
                    speech.on_client({'type':'tts_state','turn':turn,'seg':msg['seg'],'state':'end','played_ms':1000})
            speech=SpeechStream(turn,tts,TtsConfig(engine='fake',timeout_s=1),send_audio=audio,
                               send_control=control,emit=emit,budget=budget,prefetch=prefetch)
            self.voice.streams.append(speech)
            return speech
        self.voice.speak=speak

    async def test_real_speech_stream_ack_and_shared_budget(self):
        from server.voice.tts import FakeTts
        tts=FakeTts(ms_per_char=1)
        tts.cost_vnd=lambda *args,**kw: .5
        self.real_speaker(tts)
        self.provider.answer=SPEAK
        await self.candidate()
        await asyncio.wait_for(self.obs.task,fixtures.FIXTURE_TIMEOUT_S)
        self.assertEqual(len(tts.calls),1)
        self.assertTrue(self.audio)
        self.assertEqual(self.ledger.observe_snapshot(self.p)['speeches'],1)
        self.assertAlmostEqual(self.ledger.observe_snapshot(self.p)['observe_vnd'],.9875)
        done=[m for m in self.ctx.messages if m['type']=='assistant_done'][0]
        self.assertEqual(done['sentences_total'],1)
        self.assertEqual(done['sentences_played'],1)

    async def test_real_speech_cancellation_before_audio_keeps_unknown(self):
        from server.voice.tts import FakeTts
        started=asyncio.Event()
        class BlockedTts(FakeTts):
            async def synth(self,text,meta=None):
                started.set()
                await asyncio.Future()
                yield b''
            def cost_vnd(self,*args,**kwargs): return 20
        self.real_speaker(BlockedTts())
        self.provider.answer=SPEAK
        await self.candidate()
        await asyncio.wait_for(started.wait(),fixtures.FIXTURE_TIMEOUT_S)
        self.ctx.active=False
        await self.brain.on_client({'type':'session_stop'})
        self.assertFalse(self.audio)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],20)
        snap=self.ledger.observe_snapshot(self.p)
        self.assertEqual(snap['speeches'],1)
        self.assertEqual(snap['held_vnd'],0)
        self.assertFalse(self.brain.history)
        self.assertAlmostEqual(self.brain._cost()['session'],20.4875)

    async def test_frame_missing_metadata_or_wrong_revision_never_calls_model(self):
        async def invalid_frame(*args,**kwargs):
            return SimpleNamespace(jpeg=b'fixture',last_confirmed_mono=self.clock.mono(),observe=None)
        self.ctx.request_frame=invalid_frame
        await self.candidate(); await self.finish()
        self.assertFalse(self.provider.calls)
        self.clock.advance(60); self.meta['baseline_id']+=1
        async def stale(*args,**kwargs):
            return SimpleNamespace(jpeg=b'fixture',last_confirmed_mono=self.clock.mono(),
                                   observe={**self.meta,'revision':0})
        self.ctx.request_frame=stale
        await self.candidate(); await self.finish()
        self.assertFalse(self.provider.calls)

    async def test_candidate_duplicate_and_malformed_metadata(self):
        await self.candidate(change_bp=float('nan'))
        self.assertFalse(self.frames)
        await self.candidate(change_bp=800,stable_ms=True)
        self.assertFalse(self.frames)
        await self.candidate(change_bp=800,stable_ms=2000)
        await self.finish()
        self.clock.advance(60)
        await self.candidate(); await self.finish()
        self.assertEqual(len(self.frames),1)


class ObserveAppTests(unittest.IsolatedAsyncioTestCase):
    """Tầng app và voice thật, không mở socket/mic/model; frame và ACK từ trang giả."""
    setUp=fixtures.SessionTests.setUp
    async def asyncSetUp(self):
        from server.brain import test_commands as commands
        await commands.AppCommandTests.asyncSetUp(self)
        self.provider=JsonProvider(); self.provider.answer=SPEAK
        self.engine.provider=self.provider
        self.brain.policy.observe=True
        self.obs=self.brain.observer=Observer(self.brain,ObservePolicy(),autowake=False)
        self.ledger.observe_policy=self.obs.policy
        self.app.controls={'vision':'on','listen':'on'}
        self.app.sharing={'active':True}
        self.meta={'source_epoch':1,'baseline_id':1,'revision':1,'visible':True,
                   'change_bp':800,'tile_max_bp':0,'stable_ms':2000,'visual_idle_ms':2000}
        self.meta_ok=True; self.frame_seq=0
        send=self.app.conn.send_json
        def receive(msg):
            send(msg)
            if msg['type']=='frame_request':
                from server.app.protocol import FrameIn
                self.frame_seq+=1
                self.app.on_frame_meta({'type':'frame_meta','req_id':msg['id'],'frame_seq':self.frame_seq,
                                        **self.meta,'revision':1 if self.meta_ok else 0})
                self.app.on_frame(FrameIn(self.frame_seq,__import__('time').time()*1000,640,480,800,5,msg['id'],b'fixture-jpeg'))
        self.app.conn.send_json=receive
        await self.app.on_observe({'type':'observe_set','enabled':True,'by':'page'})
        self.obs.user_last-=20; self.obs.assistant_last-=20
    async def asyncTearDown(self):
        await self.app.close()
        if self.acks: await asyncio.gather(*self.acks)

    async def test_frame_meta_real_bridge_ack_and_no_fake_user_final(self):
        await self.app.on_observe({'type':'observe_candidate',**self.meta,'frame_seq':None})
        await asyncio.wait_for(self.obs.task,fixtures.FIXTURE_TIMEOUT_S)
        self.assertEqual(len(self.provider.calls),1)
        self.assertEqual(len(self.tts.calls),1)
        self.assertTrue(self.audio)
        done=[m for m in self.sent if m['type']=='assistant_done'][-1]
        self.assertEqual(done['source'],'observe')
        row=self.brain._cost()['last']
        self.assertEqual(row['turn'],done['turn'])
        self.assertGreater(row['llm_vnd'],0); self.assertGreater(row['tts_vnd'],0)
        self.assertEqual(row['total_vnd'],self.ledger.snapshot()['total_vnd'])
        self.assertEqual(done['sentences_played'],1)
        self.assertNotIn('turn_final_ms',done['timing'])
        self.assertFalse([m for m in self.sent if m['type']=='user_text'])
        reset=[m for m in self.sent if m['type']=='observe_reset'][-1]
        self.assertEqual((reset['source_epoch'],reset['baseline_id'],reset['revision']),(1,1,1))

    async def test_app_rejects_metadata_wrong_revision_without_llm(self):
        self.meta_ok=False
        await self.app.on_observe({'type':'observe_candidate',**self.meta,'frame_seq':None})
        await asyncio.wait_for(self.obs.task,fixtures.FIXTURE_TIMEOUT_S)
        self.assertFalse(self.provider.calls)
        self.assertFalse(self.tts.calls)
        self.assertIsNone(self.app.latest_frame().observe)
