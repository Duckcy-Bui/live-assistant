"""T5.70: AppSession/brain/voice/speaker thật, provider + TTS giả; không socket/model."""
import asyncio
import time
from dataclasses import fields
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from .config import load_config
from .ledger import BudgetLedger
from .runner_t570 import FixtureTelemetry, compare_replay, drain_clean
from .t570_binding import RuntimeBinding
from .t570_budget import ExperimentBudget
from .t570_plan import build_plan
from .test_runtime import FakeProvider
from .test_session import FIXTURE_TIMEOUT_S
from .test_t570_guards import healthy_fixture

ROOT=Path(__file__).resolve().parents[2]


class PipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_pipeline_two_arms_with_fake_providers_no_socket(self):
        from server.app.session import AppSession
        from server.voice.bridge import VoiceBridge
        from server.voice.config import VoiceConfig, TtsConfig
        from server.voice.tts import FakeTts
        from server.voice.vad import StreamingVad
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            cfg=load_config(ROOT/'config/config.toml')
            _,cats=build_plan(ROOT)
            ledger=BudgetLedger(Path(tmp)/'ledger.sqlite3',cap_vnd=100)
            budget=ExperimentBudget(ledger,run_cap=80,arm_cap=40)
            budget.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=0))
            groups={}
            for f in fields(cfg.policy):
                if not f.name.endswith('_model'): continue
                name=getattr(cfg.policy,f.name)
                group=cfg.cost['model_groups'].get(name,cfg.cost['claude_group'])
                models=groups.setdefault(group,{})
                models[name]=dict(name=name,quotaType=0,input=1,completion=5,cacheRead=.1,cacheWrite=1.25)
            pricing=dict(pricing_version='fixture',groups=[dict(name=k,models=list(v.values())) for k,v in groups.items()])
            vc=VoiceConfig(tts=TtsConfig(engine='fake',timeout_s=1))
            class FixtureVieNeu(FakeTts):
                name='vieneu_local'  # chỉ giả tên đường đo, PCM vẫn hoàn toàn giả
            def vf(hooks):
                return VoiceBridge(hooks,vc,stt=SimpleNamespace(),engine=FixtureVieNeu(ms_per_char=1))
            binding=RuntimeBinding(cfg,pricing,budget,cats,vf,provider_factory=lambda:FakeProvider([0]),
                                   health_reader=healthy_fixture)
            # VAD vẫn là lớp thật ở chế độ replay, không nạp ONNX/Whisper/VieNeu.
            with patch('server.voice.session.StreamingVad',
                       side_effect=lambda config,on_prob=None:StreamingVad(config,on_prob=on_prob,model=False)), \
                 patch('socket.socket',side_effect=AssertionError('network forbidden')):
                for arm in ('A','B'):
                    collector=FixtureTelemetry(arm,'D02',budget.stop)
                    await binding.select(dict(case_id='D02',mode='key'),arm,cats[arm],budget.arm(arm),collector)
                    session=AppSession('fixture-'+arm,binding.voice_factory,binding.brain_factory)
                    tasks=[];messages=[];pcm=[]
                    class Conn:
                        def send_json(self,msg):
                            messages.append(msg)
                            if msg['type']=='tts_end':
                                async def ack():
                                    for state in ('start','end'):
                                        await session.on_tts_state(dict(type='tts_state',turn=msg['turn'],
                                            seg=msg['seg'],state=state,played_ms=msg['samples']*1000/24000))
                                tasks.append(asyncio.create_task(ack()))
                        def send_tts(self,turn,seg,rate,data):
                            pcm.append(data)
                    session.conn=Conn()
                    try:
                        metadata=dict(stt_source='early' if arm=='A' else 'full',
                            stt_wait_ms=12.5 if arm=='A' else 500.0,
                            stt_early_busy_at_commit=arm=='A',voice_after_pause_ms=0 if arm=='A' else None)
                        await session.voice._emit(dict(type='user.utterance',utt_id='u-'+arm,turn=1,
                            text='fixture',turn_final_ms=time.time()*1000,stt_done_ms=time.time()*1000,
                            profile_epoch=session.voice.session.epoch,**metadata))
                        await asyncio.wait_for(session.brain.draft.task,FIXTURE_TIMEOUT_S)
                        if tasks: await asyncio.gather(*tasks)
                        self.assertTrue(drain_clean(await binding.drain(timeout_s=1)))
                        done=next(m for m in messages if m['type']=='assistant_done')
                        self.assertEqual(done['seg_status'],['played'])
                        self.assertEqual({k:done['timing'][k] for k in metadata},metadata)
                        report=dict(results=[dict(session_id=session.id,turn=done['turn'])])
                        binding.stt_measurements.update_report(report)
                        self.assertEqual(report['results'][0]['stt_metadata'],metadata)
                        self.assertEqual(report['results'][0]['stt_metadata_status'],'matched')
                        self.assertTrue(pcm)
                        self.assertTrue(any(e['ev']=='delta' for e in collector.rows))
                        sid=next(e['stream_id'] for e in collector.rows if e['ev']=='delta')
                        replay=compare_replay([e for e in collector.rows if e['stream_id']==sid])
                        self.assertIsNotNone(replay['first_clause_replay']['25']['ready_t_ms'])
                        self.assertIsNone(budget.reason)
                    finally:
                        await session.close()
            self.assertEqual(len([e for e in binding.events if e['type']=='attempt_start']),2)
            self.assertEqual({e['arm'] for e in binding.events},{'A','B'})
            self.assertGreater(budget.totals()[1]['A'],0)
            self.assertGreater(budget.totals()[1]['B'],0)
            self.assertEqual(len(binding.payloads),2)
            a,b=binding.payloads
            self.assertNotEqual(a['system_sha256'],b['system_sha256'])
            for key in ('prompt_sha256','image_sha256','history_sha256','model','max_tokens','pricing_sha256'):
                self.assertEqual(a[key],b[key])
            self.assertEqual({p['attempt_id'] for p in binding.payloads},binding.starts)
            self.assertNotIn('prompt',a)
            self.assertNotIn('system',a)
            old=binding.sessions[0][1]
            await old.hooks.emit(dict(type='user.utterance_rejected',turn=99,stt_source='full',text='secret'))
            late=binding.stt_measurements.rows[-1]
            self.assertEqual((late['arm'],late['session_id'],late['turn']),('A','fixture-A',99))
            self.assertNotIn('secret',str(binding.stt_measurements.rows))
