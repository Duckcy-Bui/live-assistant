"""T5.1 offline: BrainSession/Engine/Ledger thật; fake cổng WS, voice và HTTP."""
import asyncio
from dataclasses import replace
import time
import unicodedata
import unittest

from server.brain.commands import parse_command
from server.brain import test_session as fixtures


class ParserTests(unittest.TestCase):
    def test_every_command_and_politeness_nfd(self):
        cases = {
            'Chuyển sang chế độ code.': ('profile', 'code'),
            'Đổi sang hồ sơ NestWidget nhé.': ('profile', 'nestwidget'),
            'Dùng chế độ soạn tài liệu.': ('profile', 'viet-tai-lieu'),
            'Quay lại hồ sơ chung nhé.': ('profile', 'chung'),
            'Đừng nghe nữa.': ('pause_listen', None),
            'Bật micro trở lại.': ('resume_listen', None),
            'Tắt nhìn giúp tôi.': ('pause_vision', None),
            'Bạn xem lại cửa sổ đi.': ('resume_vision', None),
            'Nghĩ kĩ đi.': ('deep_next', None),
            'Suy nghĩ kỹ trước khi trả lời nhé.': ('deep_next', None),
            'Nghĩ kỹ đi, vì sao bước này sai?': ('deep_content', None),
            'Nói lại câu cuối giúp tôi.': ('repeat_last', None),
            'Tôi muốn nghe lại câu trả lời.': ('repeat', None),
            'Hủy câu trả lời này.': ('interrupt', None),
            'Im đi.': ('short_stop', None),
            'Dừng phiên giúp tôi nhé.': ('stop_session', None),
            'Lần trước mình dừng ở đâu?': ('memory_recall', None),
            'Tóm tắt buổi': ('memory_summary', None),
            'Tóm tắt rồi dừng phiên': ('memory_summary_stop', None),
            'Tổng kết cuộc trò chuyện hôm nay': ('memory_summary_day', None),
            'Chuyển chế độ': ('clarify', None),
            'Chuyển sang hồ sơ không tồn tại': ('clarify', None),
            'Nghe lại giúp tôi': ('clarify', None),
            'Chuyển sang code rồi nghĩ kỹ câu này: tại sao?': ('profile_content', 'code'),
            'Tạm dừng nhìn, nhưng cứ nghe tôi': ('pause_vision', None),
            'Tạm dừng nhìn rồi tiếp tục nhìn ngay': ('pause_vision_clarify', None),
            'Dừng phiên rồi bật nghe lại': ('stop_session', None),
        }
        for text, expected in cases.items():
            for variant in (text, unicodedata.normalize('NFD', text.upper())):
                with self.subTest(text=variant):
                    result = parse_command(variant)
                    self.assertIsNotNone(result)
                    self.assertEqual((result.action, result.target), expected)

    def test_no_keyword_matching(self):
        for text in ['Đừng nghĩ kỹ, trả lời ngắn thôi', 'Cụm từ nghĩ kỹ đi có tự nhiên không?',
                     'Đừng tạm dừng nghe', 'Tạm dừng nghe là gì?', 'Đừng tạm dừng nhìn',
                     'Nút dừng nằm ở đâu?', 'Gõ chữ dừng phiên vào tài liệu',
                     'Đừng kết thúc phiên', 'Để tôi nói lại câu hỏi', 'Đừng nói lại nữa',
                     'Nếu tiếp tục nghe thì tốn bao nhiêu?', 'NestWidget có những phần nào?',
                     'Viết tài liệu hướng dẫn cho đoạn này', 'Vĩ kĩ câu này',
                     'Tóm tắt tài liệu này', 'Cụm từ lần trước mình dừng ở đâu có tự nhiên không?']:
            with self.subTest(text=text): self.assertIsNone(parse_command(text))
        for text in ['“Dừng phiên”', '"Nghĩ kỹ"', '“Dừng phiên”.', 'Nói lại và nghĩ kỹ hơn']:
            self.assertEqual(parse_command(text).action, 'clarify')


class CommandTests(unittest.IsolatedAsyncioTestCase):
    setUp = fixtures.SessionTests.setUp
    asyncTearDown = fixtures.SessionTests.asyncTearDown
    partial = fixtures.SessionTests.partial

    async def asyncSetUp(self):
        await fixtures.SessionTests.asyncSetUp(self)
        self.brain.policy.voice_commands = True
        self.ctx.controls['listen'] = 'on'
        self.ctx.sharing = {'active': True}
        self.controls_calls = []
        self.stops = []
        self.finished_controls = []
        self.voice.finish_control = lambda turn: self.finished_controls.append(turn)
        self.models = []
        original = self.provider.stream
        async def stream(model, *args, **kwargs):
            self.models.append((model, args, kwargs))
            async for event in original(model, *args, **kwargs): yield event
        self.provider.stream = stream
        self.engine.rates[self.engine.policy.heavy_model] = self.rates[next(iter(self.rates))]
        async def controls(**kwargs):
            self.controls_calls.append(kwargs)
            self.ctx.controls.update({k:v for k,v in kwargs.items() if k in {'listen','vision'}})
            if kwargs.get('vision') == 'paused': self.ctx.frame = None
            # Giống AppSession: gọi lại brain trong cùng task, không deadlock.
            await self.brain.on_client({'type':'controls', **self.ctx.controls, 'by':kwargs['by']})
        async def stop(**kwargs):
            self.ctx.active = False
            self.ctx.frame = None
            self.stops.append(kwargs)
            await self.brain.on_client({'type':'session_stop', **kwargs})
            await self.ctx.send({'type':'state','state':'stopped'})
        self.ctx.set_controls, self.ctx.stop_session = controls, stop

    async def command(self, text, turn=1, was_speaking=False):
        # Chờ handler/task/TTS thật; 10s chỉ chống fixture treo khi máy bận.
        async with asyncio.timeout(fixtures.FIXTURE_TIMEOUT_S):
            await self.brain.on_voice_event({'type':'user.speech_start','turn':turn,'utt_id':turn,
                                             'was_speaking':was_speaking})
            event = {**self.partial(text=text,turn=turn), 'type':'user.utterance',
                     'turn_final_ms':time.time()*1000, 'from_partial_revision':None,
                     'profile_epoch':self.voice.epoch}
            await self.brain.on_voice_event(event)
            await self.drain()
        return event

    async def drain(self):
        async with asyncio.timeout(fixtures.FIXTURE_TIMEOUT_S):
            if self.brain.control_task:
                await asyncio.shield(self.brain.control_task)
            if self.brain.draft:
                await asyncio.shield(self.brain.draft.task)
            for stream in self.voice.streams:
                if stream.tts: await asyncio.shield(stream.tts)

    def messages(self):
        return ' '.join(m.get('message',m.get('delta','')) for m in self.ctx.messages)

    async def test_controls_only_after_final_idempotent_and_no_llm(self):
        partial = self.partial(text='Tạm dừng nhìn')
        await self.brain.on_voice_event(partial)
        self.assertEqual(self.ctx.controls['vision'],'on')
        self.assertFalse(self.voice.streams)
        self.assertEqual(self.provider.calls,0)
        event = await self.command('Tạm dừng nhìn')
        self.assertEqual(self.ctx.controls['vision'],'paused')
        self.assertIsNone(self.ctx.frame)
        self.assertEqual(self.controls_calls,[{'vision':'paused','by':'voice'}])
        before = self.ledger.snapshot()['total_vnd']
        await self.brain.on_voice_event(event)
        self.assertEqual(len(self.controls_calls),1)
        self.assertEqual(self.ledger.snapshot()['total_vnd'],before)
        self.assertEqual(before,2)
        self.assertEqual(self.provider.calls,0)

    async def test_all_profiles_new_prompt_no_permission_or_money_reset(self):
        for i,(text,pid) in enumerate([('Chuyển sang code','code'),('Đổi sang hồ sơ NestWidget','nestwidget'),
                                      ('Dùng chế độ viết tài liệu','viet-tai-lieu'),('Quay lại hồ sơ chung','chung')],1):
            await self.command(text,i)
            self.assertEqual(self.brain.profile.id,pid)
            self.assertEqual(self.voice.prompt,self.catalog.get(pid).initial_prompt)
            self.assertEqual(self.ctx.controls,{'listen':'on','vision':'on'})
            self.assertTrue(any(m.get('type')=='profile' and m.get('id')==pid and m.get('by')=='voice'
                                for m in self.ctx.messages))
        await self.command('Chuyển sang chế độ chung',5)
        self.assertIn('Bạn đang dùng hồ sơ Chung.',self.messages())
        self.assertEqual(self.provider.calls,0)
        self.assertEqual(self.ledger.snapshot()['total_vnd'],10)
        self.assertEqual(self.brain._context(self.brain.profile),[])
        self.assertNotIn('kind',str(self.brain.resume_messages()))

    async def test_pause_listen_and_stale_voice_cannot_resume(self):
        await self.command('Tạm dừng nghe')
        self.assertEqual(self.ctx.controls['listen'],'paused')
        self.assertIn('Đã tạm dừng nghe.',self.messages())
        count=len(self.voice.streams)
        await self.command('Tiếp tục nghe',2)
        self.assertEqual(self.ctx.controls['listen'],'paused')
        self.assertEqual(len(self.voice.streams),count)
        self.assertEqual(self.provider.calls,0)

    async def test_resume_already_listening_keeps_sources(self):
        await self.command('Tiếp tục nghe')
        self.assertIn('Tôi vẫn đang nghe bạn.',self.messages())
        self.assertFalse(self.controls_calls)

    async def test_resume_vision_missing_source_never_enables(self):
        self.ctx.sharing=None; self.ctx.controls['vision']='off'
        await self.command('Tiếp tục nhìn')
        self.assertFalse(self.controls_calls)
        self.assertIn('chọn cửa sổ',self.messages())
        self.assertEqual(self.provider.calls,0)

    async def test_resume_vision_waits_for_confirmation(self):
        self.ctx.controls['vision']='paused'
        await self.command('Tiếp tục nhìn')
        self.assertEqual(self.ctx.frame_requests,1)
        self.assertIn('Đã tiếp tục nhìn cửa sổ',self.messages())
        self.assertEqual(self.provider.calls,0)
        self.ctx.confirm=False
        await self.command('Tiếp tục nhìn',2)
        self.assertIn('Đang chờ hình mới.',self.voice.streams[-1].text)
        self.assertNotIn('Đã tiếp tục',self.voice.streams[-1].text)

    async def test_short_stop_uses_pre_barge_state_and_no_tts(self):
        await self.command('Dừng',was_speaking=True)
        self.assertEqual(self.finished_controls,[1])
        self.assertFalse(self.voice.streams)
        self.assertTrue(self.ctx.active)
        await self.command('Dừng',2)
        self.assertEqual(self.voice.streams[-1].text,'Bạn muốn hủy câu trả lời hay dừng phiên?')
        await self.command('Hủy câu trả lời này',3)
        self.assertEqual(len(self.voice.streams),1)
        self.assertEqual(self.provider.calls,0)

    async def test_stop_after_effect_and_never_new_api(self):
        self.brain.next_heavy=True
        await self.command('Dừng phiên rồi bật nghe lại')
        self.assertFalse(self.ctx.active)
        self.assertFalse(self.brain.next_heavy)
        self.assertEqual(self.stops,[{'by':'voice'}])
        self.assertFalse(self.voice.streams)
        self.assertEqual(self.provider.calls,0)
        stopped=next(i for i,m in enumerate(self.ctx.messages) if m.get('state')=='stopped')
        confirmed=next(i for i,m in enumerate(self.ctx.messages) if 'Đã dừng phiên.' in m.get('message',''))
        self.assertLess(stopped,confirmed)
        self.assertEqual(self.ctx.messages[-1]['type'],'cost')
        await self.command('Nghĩ kỹ câu hỏi mới',2)
        self.assertEqual(self.provider.calls,0)

    async def test_one_shot_survives_controls_only_next_content(self):
        await self.command('Nghĩ kĩ')
        self.assertTrue(self.brain.next_heavy)
        self.assertEqual(self.provider.calls,0)
        await self.command('Tiếp tục nghe',2)
        self.assertTrue(self.brain.next_heavy)
        await self.command('Giải thích lỗi này',3)
        self.assertFalse(self.brain.next_heavy)
        await self.command('Câu hỏi sau',4)
        self.assertEqual([x[0] for x in self.models],[self.engine.policy.heavy_model,self.engine.policy.light_model])
        await self.command('Nghĩ kỹ vì sao sai?',5)
        self.assertEqual(self.models[-1][0],self.engine.policy.heavy_model)
        self.assertEqual(len(self.voice.streams),5) # Không thêm câu đệm cho câu hỏi nghĩ kỹ.

    async def test_one_shot_reset_profile_disconnect_and_stop(self):
        await self.command('Nghĩ kỹ')
        await self.command('Chuyển sang code',2)
        self.assertFalse(self.brain.next_heavy)
        await self.command('Nghĩ kỹ',3)
        await self.brain.on_disconnect()
        self.assertFalse(self.brain.next_heavy)
        await self.command('Nghĩ kỹ',4)
        await self.brain.on_client({'type':'profile_set','id':'chung'})
        self.assertFalse(self.brain.next_heavy)
        await self.command('Nghĩ kỹ',5)
        await self.brain.on_client({'type':'session_stop'})
        self.assertFalse(self.brain.next_heavy)

    async def test_profile_compound_exactly_one_heavy_answer(self):
        await self.command('Chuyển sang code rồi nghĩ kỹ câu này: Vì sao sai?')
        self.assertEqual(self.brain.profile.id,'code')
        self.assertEqual(self.provider.calls,1)
        self.assertEqual(self.models[0][0],self.engine.policy.heavy_model)
        self.assertEqual(self.models[0][2]['system'],self.catalog.get('code').system_prompt)
        self.assertEqual(len(self.voice.streams),1)

    async def test_repeat_only_heard_current_profile_excludes_controls(self):
        self.brain.history=[{'turn':0,'role':'assistant','profile':'chung','text':'Mở foo.py. Kiểm tra lỗi.',
                             'interrupted':True},
                            {'turn':0,'role':'assistant','profile':'code','text':'Khác hồ sơ.'}]
        await self.command('Tiếp tục nghe')
        await self.command('Nói lại',2)
        self.assertEqual(self.voice.streams[-1].text,'Mở foo.py. Kiểm tra lỗi.')
        await self.command('Nói lại câu cuối',3)
        self.assertEqual(self.voice.streams[-1].text,'Kiểm tra lỗi.')
        self.assertEqual(self.provider.calls,0)
        self.assertEqual(self.ledger.snapshot()['total_vnd'],6)
        await self.command('Chuyển sang chế độ viết tài liệu',4)
        await self.command('Nói lại',5)
        self.assertEqual(self.voice.streams[-1].text,'Chưa có câu trả lời đã đọc để nhắc lại.')

    async def test_budget_exhausted_controls_still_work_without_paid_tts(self):
        self.assertTrue(await self.ledger.reserve('spent',100)); self.ledger.mark_unknown('spent')
        await self.command('Nghĩ kỹ')
        self.assertFalse(self.brain.next_heavy)
        await self.command('Tạm dừng nhìn',2)
        self.assertEqual(self.ctx.controls['vision'],'paused')
        await self.command('Dừng phiên',3)
        self.assertFalse(self.ctx.active)
        # L-47 tạo stream để thử TTS trong máy; fake này đòi 3đ nên không reserve được.
        self.assertTrue(self.voice.streams)
        self.assertEqual(set(self.ledger.snapshot()['requests']), {'spent'})
        self.assertEqual(self.provider.calls,0)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],100)

    async def test_no_tts_budget_still_confirms_resume_frame(self):
        self.assertTrue(await self.ledger.reserve('spent',100)); self.ledger.mark_unknown('spent')
        self.ctx.controls['vision']='paused'
        await self.command('Tiếp tục nhìn')
        self.assertEqual(self.ctx.frame_requests,1)
        self.assertEqual(self.ctx.controls['vision'],'on')
        self.assertIn('Đã tiếp tục nhìn cửa sổ',self.messages())
        self.assertTrue(self.voice.streams)
        self.assertEqual(set(self.ledger.snapshot()['requests']), {'spent'})
        self.assertEqual(self.provider.calls,0)

    async def test_flag_false_preserves_prefix_behavior(self):
        self.brain.policy.voice_commands=False
        await self.command('Dừng phiên')
        self.assertTrue(self.ctx.active)
        self.assertEqual(self.provider.calls,1)
        await self.command('Nghĩ kĩ',2)
        self.assertEqual(self.models[-1][0],self.engine.policy.heavy_model)
        self.assertFalse(self.brain.next_heavy)

    async def test_control_failure_never_claims_success_or_calls_llm(self):
        async def failed(**kwargs): raise RuntimeError('fixture failure')
        self.ctx.stop_session=failed
        await self.command('Dừng phiên')
        self.assertTrue(self.ctx.active)
        self.assertNotIn('Đã dừng phiên',self.messages())
        self.assertEqual(self.provider.calls,0)
        self.assertFalse(self.voice.streams)

    async def test_live_attempt_cancelled_by_command_settles_estimated(self):
        self.provider.delays=[10]
        started=asyncio.Event()
        original=self.provider.stream
        async def stream(*args, **kwargs):
            started.set()
            async for event in original(*args, **kwargs): yield event
        self.provider.stream=stream
        await self.brain.on_voice_event(self.partial(text='Câu hỏi đang soạn'))
        await asyncio.wait_for(started.wait(),fixtures.FIXTURE_TIMEOUT_S)
        await self.command('Dừng phiên',2)
        self.assertEqual(self.provider.active,1)
        self.assertEqual(len(self.engine.draining),1)
        self.provider.release.set(); await self.engine.wait_drained()
        self.assertEqual(self.provider.active,0)
        self.assertEqual(self.provider.closed,1)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        self.assertGreater(self.ledger.snapshot()['total_vnd'],0)
        self.assertTrue(all(r['status']=='estimated' for r in self.ledger.snapshot()['requests'].values()))
        self.assertFalse(self.voice.outputs)

    async def test_heavy_partial_does_not_consume_flag_and_promotes_once(self):
        await self.command('Nghĩ kỹ')
        p=self.partial(text='Giải thích lỗi này',turn=2)
        await self.brain.on_voice_event(p)
        await fixtures.SessionTests.draft_ready(self)
        self.assertTrue(self.brain.next_heavy)
        self.assertTrue(self.brain.draft.heavy)
        event={**p,'type':'user.utterance','turn_final_ms':time.time()*1000,'from_partial_revision':1}
        await self.brain.on_voice_event(event)
        await self.drain()
        self.assertFalse(self.brain.next_heavy)
        self.assertEqual(self.provider.calls,1)

    async def test_resume_frame_wait_can_be_cancelled_by_stop(self):
        started=asyncio.Event()
        async def frame(*args, **kwargs):
            started.set()
            await asyncio.Future()
        self.ctx.request_frame=frame
        event={**self.partial(text='Tiếp tục nhìn'),'type':'user.utterance','turn_final_ms':time.time()*1000}
        await self.brain.on_voice_event(event)
        await asyncio.wait_for(started.wait(),fixtures.FIXTURE_TIMEOUT_S)
        await self.command('Dừng phiên',2)
        self.assertFalse(self.ctx.active)
        self.assertEqual(self.provider.calls,0)
        self.assertFalse([s for s in self.voice.streams if s.tts])

    async def test_conflict_pause_does_not_resume_and_ambiguous_replay_has_no_tts(self):
        await self.command('Tạm dừng nhìn rồi tiếp tục nhìn ngay')
        self.assertEqual(self.controls_calls,[{'vision':'paused','by':'voice'}])
        self.assertEqual(self.ctx.controls['vision'],'paused')
        n=len(self.voice.streams)
        await self.command('Nói lại và nghĩ kỹ hơn',2)
        self.assertEqual(len(self.voice.streams),n)
        self.assertEqual(self.provider.calls,0)


class AppCommandTests(unittest.IsolatedAsyncioTestCase):
    """AppSession + VoiceBridge + SpeechStream thật, inject VAD/STT/TTS/LLM offline."""
    setUp = fixtures.SessionTests.setUp

    async def asyncSetUp(self):
        from unittest.mock import patch
        from server.app.session import AppSession
        from server.brain.session import BrainSession, SessionPolicy
        from server.voice.bridge import VoiceBridge
        from server.voice.config import VoiceConfig, TtsConfig
        from server.voice.tts import FakeTts
        from server.voice.vad import StreamingVad
        from types import SimpleNamespace
        await fixtures.SessionTests.asyncSetUp(self)
        await self.brain.close()
        self.engine = fixtures.BrainEngine(self.provider,self.ledger,self.rates,self.engine.policy)
        self.tts = FakeTts(ms_per_char=1)
        self.tts.cost_vnd = lambda *args, **kwargs: .5
        cfg = VoiceConfig(tts=TtsConfig(engine='fake',timeout_s=1))
        def make_voice(hooks):
            with patch('server.voice.session.StreamingVad', lambda cfg, **kw: StreamingVad(cfg, model=False)):
                return VoiceBridge(hooks,cfg,stt=object(),engine=self.tts)
        self.app = AppSession('command-app', make_voice, lambda ctx,voice:
                             BrainSession(ctx,voice,self.engine,self.catalog,policy=SessionPolicy(voice_commands=True)))
        self.brain = self.app.brain
        self.sent, self.audio, self.acks = [], [], []
        def send_json(msg):
            self.sent.append(msg)
            if msg['type']=='tts_end':
                self.acks.append(asyncio.create_task(self.app.voice.on_client(
                    {'type':'tts_state','turn':msg['turn'],'seg':msg['seg'],'state':'end',
                     'played_ms':1000,'t_ms':time.time()*1000})))
        self.app.conn = SimpleNamespace(send_json=send_json,send_tts=lambda *args:self.audio.append(args))

    async def asyncTearDown(self):
        await self.app.close()
        if self.acks: await asyncio.gather(*self.acks)

    async def final(self,text,turn):
        self.app.voice.session.turn=turn
        self.app.voice.session.state='thinking'
        event={'type':'user.utterance','turn':turn,'utt_id':turn,'text':text,
               'profile_epoch':self.app.voice.session.epoch,'turn_final_ms':time.time()*1000}
        async with asyncio.timeout(fixtures.FIXTURE_TIMEOUT_S):
            await self.app.voice._emit(event)
            if self.brain.draft:
                await asyncio.shield(self.brain.draft.task)
            await asyncio.sleep(0)

    async def test_real_pause_reentry_ack_cost_and_text_stop(self):
        await self.final('Tạm dừng nghe',1)
        self.assertFalse(self.app.voice.session.listening)
        self.assertEqual(self.app.controls['listen'],'paused')
        self.assertTrue(self.audio)
        done=[m for m in self.sent if m['type']=='assistant_done'][-1]
        self.assertIn('Đã tạm dừng nghe.',done['text'])
        self.assertEqual(done['sentences_total'],done['sentences_played'])
        self.assertIsNone(done['model'])
        self.assertIsNone(done['timing']['llm_first_text_ms'])
        self.assertGreater(self.ledger.snapshot()['total_vnd'],0)
        await self.app.set_controls(listen='on',by='button')
        n=len(self.tts.calls)
        await self.final('Hủy câu trả lời này',2)
        self.assertEqual(self.app.voice.state,'idle')
        self.assertEqual(len(self.tts.calls),n)
        await self.final('Dừng phiên',3)
        self.assertFalse(self.app.active)
        self.assertFalse(self.app.voice.session.listening)
        self.assertEqual(len(self.tts.calls),n)
        self.assertEqual(self.provider.calls,0)
        stopped=next(i for i,m in enumerate(self.sent) if m['type']=='session_stop')
        confirm=next(i for i,m in enumerate(self.sent) if 'Đã dừng phiên.' in m.get('message',''))
        self.assertLess(stopped,confirm)
