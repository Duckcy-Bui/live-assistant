"""Review e856425: AppSession/VoiceBridge/SpeechStream thật, provider/TTS giả."""
import asyncio
from dataclasses import fields, replace
from pathlib import Path
from types import SimpleNamespace
import tempfile
import time
import unittest
from unittest.mock import patch

from server.app.session import AppSession
from server.brain.config import load_config
from server.brain.costs import Usage
from server.brain.providers import StreamEvent
from server.brain.runner_t570 import FixtureTelemetry, drain_clean
from server.brain.t570_binding import RuntimeBinding
from server.brain.t570_budget import ExperimentBudget
from server.brain.ledger import BudgetLedger
from server.brain.t570_plan import build_plan
from server.brain.t570_startup import harness_config
from server.brain.test_t570_guards import healthy_fixture
from server.voice.bridge import VoiceBridge
from server.voice.config import VoiceConfig, TtsConfig
from server.voice.tts import FakeTts
from server.voice.vad import StreamingVad

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = {}


class VoicePolicyReview(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='t570-voice-policy-')
        self.root = Path(self.tmp.name)
        self.sessions, self.acks, self.providers, self.engines = [], [], [], []
        self.messages, self.pcm = [], []
        self.release = asyncio.Event()
        self.notice = asyncio.Event()
        self.audio_end = asyncio.Event()
        self.auto_ack = True
        self.vad_patch = patch('server.voice.session.StreamingVad',
            side_effect=lambda cfg,on_prob=None: StreamingVad(cfg,on_prob=on_prob,model=False))
        self.vad_patch.start()

    async def asyncTearDown(self):
        self.release.set()
        for session in self.sessions:
            await session.close()
        if self.acks:
            await asyncio.gather(*self.acks, return_exceptions=True)
        self.vad_patch.stop()
        self.tmp.cleanup()

    def setup_binding(self, mode='late', *, final_timeout=1):
        cfg = harness_config(load_config(ROOT/'config/config.toml'))
        cfg = replace(cfg, main_root=self.root,
            policy=replace(cfg.policy, hedge_enabled=False, attempt_first_text_timeout_s=.03,
                           total_turn_timeout_s=2),
            session_policy=replace(cfg.session_policy, final_audio_timeout_s=final_timeout))
        _, self.cats = build_plan(ROOT)
        self.ledger = BudgetLedger(self.root/'ledger.sqlite', cap_vnd=20000)
        self.budget = ExperimentBudget(self.ledger, run_cap=60, arm_cap=60)
        self.budget.checkpoint(dict(day=self.ledger.day(), scope='live-assistant-key', total_vnd=0))
        groups = {}
        for field in fields(cfg.policy):
            if field.name.endswith('_model'):
                model = getattr(cfg.policy, field.name)
                group = cfg.cost['model_groups'].get(model, cfg.cost['claude_group'])
                groups.setdefault(group, {})[model] = dict(name=model, quotaType=0,
                    input=1, completion=5, cacheRead=.1, cacheWrite=1.25)
        pricing = dict(pricing_version='fixture', groups=[dict(name=g,models=list(m.values()))
                                                         for g,m in groups.items()])
        outer = self
        class LocalFakeTts(FakeTts):
            name = 'vieneu_local'
        def voice_factory(hooks):
            engine = LocalFakeTts(ms_per_char=1, fail='hang' if mode=='final_audio' else None)
            outer.engines.append(engine)
            vc = VoiceConfig(tts=TtsConfig(engine='fake',timeout_s=1))
            return VoiceBridge(hooks, vc, stt=SimpleNamespace(), engine=engine)
        class Provider:
            def __init__(self): self.calls = 0; outer.providers.append(self)
            async def aclose(self): pass
            async def stream(self,*args,**kwargs):
                self.calls += 1
                if mode == 'late':
                    await outer.release.wait()
                yield StreamEvent('text',text='Một câu trả lời giả đủ để cắt đoạn đầu. ')
                if mode == 'final_audio':
                    await outer.release.wait()
                yield StreamEvent('usage',usage=Usage(100,10),usage_source='message_delta')
                yield StreamEvent('done')
        self.binding = RuntimeBinding(cfg, pricing, self.budget, self.cats, voice_factory,
            provider_factory=Provider, health_reader=healthy_fixture)

    async def select(self, arm='A', pair=1):
        await self.binding.select(dict(pair=pair,case_id='D02',mode='key'), arm,
            self.cats[arm], self.budget.arm(arm), FixtureTelemetry(arm,'D02',self.budget.stop))

    async def start_turn(self, sid):
        session = AppSession(sid, self.binding.voice_factory, self.binding.brain_factory)
        self.sessions.append(session)
        session.controls['vision'] = 'off'
        outer = self
        class Connection:
            def send_json(self,msg):
                outer.messages.append(msg)
                if msg['type']=='notice' and msg.get('code')=='provider_error':
                    outer.notice.set()
                if msg['type']=='tts_end':
                    outer.audio_end.set()
                    if outer.auto_ack:
                        outer.acks.append(asyncio.create_task(outer.ack(session,msg)))
            def send_tts(self,turn,seg,rate,data): outer.pcm.append(bytes(data))
        session.conn = Connection()
        now = time.time()*1000
        await session.voice._emit(dict(type='user.utterance',utt_id='fixture',turn=1,text='Câu hỏi giả.',
            turn_final_ms=now,stt_done_ms=now,profile_epoch=session.voice.session.epoch))
        return session

    async def ack(self, session, msg):
        for state in ('start','end'):
            await session.on_tts_state(dict(type='tts_state',turn=msg['turn'],seg=msg['seg'],state=state,
                                            played_ms=msg['samples']*1000/24000))

    async def test_late_provider_usage_drains_before_next_arm_no_late_tts(self):
        self.setup_binding()
        await self.select()
        session = await self.start_turn('voice-late')
        await asyncio.wait_for(self.notice.wait(), 2)
        self.assertIsNone(self.budget.reason)
        with self.assertRaisesRegex(ValueError, 'previous_arm_still_active'):
            await self.select('B')
        draining = asyncio.create_task(self.binding.drain(timeout_s=1))
        await asyncio.sleep(0)
        self.assertFalse(draining.done())
        self.release.set()
        clean = await asyncio.wait_for(draining, 2)
        self.assertTrue(drain_clean(clean))
        self.assertEqual(self.pcm, [])
        self.assertEqual(self.engines[0].calls, [])
        self.assertEqual(session.voice.session.state, 'idle')
        self.assertEqual(self.providers[0].calls, 1)
        rows = self.ledger.cost_snapshot(self.budget.owners)['requests']
        self.assertTrue(all(r['status']=='estimated' for r in rows.values()))
        total = sum(float(r['vnd']) for r in rows.values())
        self.budget.checkpoint(dict(day=self.ledger.day(),scope='live-assistant-key',total_vnd=total))
        await self.select('B')
        self.assertIsNone(self.budget.reason)
        EVIDENCE['late_usage'] = dict(clean=clean, provider_calls=1, pcm_chunks=0,
            voice_state=session.voice.session.state, ledger=rows,
            failure_events=self.binding.provider_failures.events)

    async def test_third_real_voice_provider_failure_stops_fourth_arm(self):
        self.setup_binding()
        for n in range(3):
            self.release.clear(); self.notice.clear()
            await self.select('A' if n%2==0 else 'B',pair=n+1)
            await self.start_turn(f'voice-error-{n}')
            await asyncio.wait_for(self.notice.wait(),2)
            self.release.set()
            self.assertTrue(drain_clean(await self.binding.drain(timeout_s=1)))
        self.assertEqual(len(self.binding.provider_failures.events), 3)
        self.assertEqual(self.budget.reason, 'provider_error_limit')
        with self.assertRaisesRegex(ValueError, 'measurement_stopped'):
            await self.select('B',4)
        self.assertEqual(sum(p.calls for p in self.providers), 3)
        self.assertEqual(self.pcm, [])
        EVIDENCE['third_failure'] = dict(reason=self.budget.reason, provider_calls=3, fourth_selected=False)

    async def test_final_audio_timeout_remains_global_stop_even_with_provider_notice(self):
        self.setup_binding(mode='final_audio',final_timeout=.03)
        await self.select()
        session = await self.start_turn('voice-final-audio')
        await asyncio.wait_for(self.notice.wait(),2)
        self.assertEqual(self.budget.reason, 'final_audio_timeout')
        self.release.set()
        clean = await self.binding.drain(timeout_s=1)
        self.assertTrue(drain_clean(clean))
        self.assertEqual(self.pcm, [])
        with self.assertRaisesRegex(ValueError, 'measurement_stopped'):
            await self.select('B')
        EVIDENCE['final_audio'] = dict(reason=self.budget.reason, clean=clean,
            events=self.binding.provider_failures.events, voice_state=session.voice.session.state)

    async def test_audio_waiting_for_ack_blocks_next_arm(self):
        self.setup_binding(mode='success')
        self.auto_ack = False
        await self.select()
        session = await self.start_turn('voice-ack')
        await asyncio.wait_for(self.audio_end.wait(),2)
        with self.assertRaisesRegex(ValueError, 'previous_speech_still_active'):
            await self.select('B')
        clean = await self.binding.drain(timeout_s=.03)
        self.assertFalse(drain_clean(clean))
        self.assertTrue(clean['speech_pending'])
        self.assertEqual(self.budget.reason, 'drain_deadline')
        for msg in self.messages:
            if msg['type']=='tts_end': await self.ack(session,msg)
        self.assertTrue(drain_clean(await self.binding.drain(timeout_s=1)))
        self.assertEqual(self.budget.reason, 'drain_deadline')
        EVIDENCE['ack_pending'] = dict(first_drain=clean, sticky_reason=self.budget.reason)

    async def test_late_tts_fallback_after_provider_failure_still_stops_run(self):
        self.setup_binding()
        await self.select()
        session = await self.start_turn('voice-late-fallback')
        await asyncio.wait_for(self.notice.wait(),2)
        await session.voice.hooks.emit(dict(type='voice.notice', code='provider_fallback',
            engine='piper', turn=1, tts_request_id='fixture-late'))
        self.assertEqual(self.budget.reason, 'tts_measurement_invalid')
        self.release.set()
        self.assertTrue(drain_clean(await self.binding.drain(timeout_s=1)))
        with self.assertRaisesRegex(ValueError,'measurement_stopped'):
            await self.select('B')
        EVIDENCE['late_fallback'] = dict(reason=self.budget.reason,
            tts_events=self.binding.tts_guard.events, calls=sum(p.calls for p in self.providers))
