"""Chỉ fake driver/HTTP, ledger và request_body thật; không GPU/API/server."""
import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from .ledger import BudgetLedger, TurnBudgetGate
from .t570_budget import ExperimentBudget
from .t570_plan import build_plan, catalogs, canonical, digest, require_voice_hooks, B_SHA
from .runner_t570 import execute, delivery_failure, FixtureTelemetry, QACaseDriver, compare_replay
from .providers import request_body

ROOT = Path(__file__).resolve().parents[2]


class PlanTests(unittest.TestCase):
    def test_prepare_offline_pins_60_targets_and_8_preludes(self):
        with patch('socket.socket', side_effect=AssertionError('network forbidden')):
            plan, cats = build_plan(ROOT)
        self.assertEqual(len(plan['pairs']), 30)
        self.assertEqual(sum(p['prelude'] for p in plan['pairs']) * 2, 8)
        self.assertEqual(sum(p['order'] == 'AB' for p in plan['pairs']), 15)
        self.assertEqual(plan['prompt_B_sha256'], B_SHA)
        self.assertFalse(plan['live_binding_reviewed'])
        self.assertEqual(digest(canonical({k:v for k,v in plan.items() if k != 'sha256'})), plan['sha256'])
        spec = json.loads((Path(__file__).parent / 't5.70-plan.json').read_text())
        for key in cats['A'].profiles:
            a, b = cats['A'].get(key), cats['B'].get(key)
            self.assertEqual(a.initial_prompt, b.initial_prompt)
            self.assertEqual(a.system_prompt.replace(spec['prompt_A_replace_exact'], spec['prompt_B_replacement'], 1), b.system_prompt)
            body_a = request_body('anthropic', plan['pairs'][0].get('model','claude-haiku-5-5'), 'fixture',
                                  system=a.system_prompt, image=b'fixture', max_tokens=240,
                                  model_requests={'claude-haiku-5-5':{'thinking':{'type':'disabled'}}})
            body_b = request_body('anthropic', 'claude-haiku-5-5', 'fixture', system=b.system_prompt,
                                  image=b'fixture', max_tokens=240,
                                  model_requests={'claude-haiku-5-5':{'thinking':{'type':'disabled'}}})
            body_a.pop('system'); body_b.pop('system')
            self.assertEqual(body_a, body_b)

    def test_wrong_B_rejected(self):
        spec = json.loads((Path(__file__).parent / 't5.70-plan.json').read_text())
        spec['prompt_B_replacement'] += ' '
        with self.assertRaisesRegex(ValueError,'PO_pin'): catalogs(ROOT,spec)

    def test_missing_hook_rejected_and_real_hook_accepted(self):
        from server.voice.textnorm import SentenceSplitter
        from server.voice.speaker import SpeechStream
        require_voice_hooks(SentenceSplitter, SpeechStream, SimpleNamespace(speech_telemetry=None))
        with self.assertRaisesRegex(ValueError,'missing'):
            require_voice_hooks(SentenceSplitter, SpeechStream, SimpleNamespace())


class BudgetTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.ledger = BudgetLedger(self.root/'ledger.sqlite3', cap_vnd=100)
        self.run = ExperimentBudget(self.ledger, run_cap=50, arm_cap=30)
        self.run.checkpoint(self.usage(0))
        self.a, self.b = self.run.arm('A'), self.run.arm('B')

    def usage(self, total):
        return dict(day=self.ledger.day(), scope='live-assistant-key', total_vnd=total)

    async def test_atomic_arm_cap_and_no_double_count(self):
        results = await asyncio.gather(self.a.reserve('a',20), self.a.reserve('b',20))
        self.assertEqual(sum(results),1)
        self.assertEqual(self.run.totals()[0],20)
        rid = 'a' if results[0] else 'b'
        self.a.settle(rid,10,'estimated')
        self.a.settle(rid,10,'estimated')
        self.assertEqual(self.run.totals()[0],10)
        self.assertFalse(await self.a.reserve(rid,1))
        self.assertTrue(await self.b.reserve('local',0))
        self.b.settle('local',0,'final')

    async def test_run_cap_across_arms(self):
        self.assertTrue(await self.a.reserve('a',30))
        self.assertFalse(await self.b.reserve('b',21))
        self.assertEqual(self.run.reason,'experiment_cap')

    async def test_day_cap_preserved(self):
        await self.ledger.reserve('prior',95)
        self.ledger.settle('prior',95,'final')
        self.assertFalse(await self.a.reserve('a',6))
        self.assertEqual(self.run.reason,'daily_cap')
        self.assertTrue(await self.a.reserve('zero',0))

    async def test_speculative_denial_deferred_after_promote(self):
        gate=TurnBudgetGate(self.a,'turn',cap_vnd=10)
        self.assertTrue(await gate.reserve('primary',10))
        called=asyncio.Event()
        task=asyncio.create_task(gate.reserve_hedge('hedge',10,on_deferred=called.set))
        await called.wait()
        self.assertIsNone(self.run.reason)
        gate.promote()
        self.assertTrue(await task)
        self.assertEqual(self.run.totals()[0],20)

    async def test_unknown_keeps_reserve_and_stops_new_paid(self):
        await self.a.reserve('a',20)
        self.a.mark_unknown('a')
        self.assertEqual(self.run.totals()[0],20)
        self.assertFalse(await self.b.reserve('b',1))
        with self.assertRaisesRegex(ValueError,'unknown'): self.run.checkpoint(self.usage(0))

    async def test_checkpoint_delta_not_added_twice(self):
        await self.a.reserve('a',20); self.a.settle('a',10,'estimated')
        self.run.checkpoint(self.usage(10))
        await self.b.reserve('b',20)
        self.assertEqual(self.run.totals()[0],30)
        self.b.settle('b',5,'estimated')
        self.run.checkpoint(self.usage(15))
        self.assertEqual(self.run.totals()[0],15)

    async def test_bad_usage_stops_without_zero_fallback(self):
        for sample in [{},self.usage('NaN'),self.usage(-1),{**self.usage(0),'day':'old'},
                       {**self.usage(0),'scope':'other'}, self.usage(1)]:
            with self.subTest(sample=sample):
                self.run.reason=None
                with self.assertRaises((ValueError,KeyError)): self.run.checkpoint(sample)
                self.assertIsNotNone(self.run.reason)


class RunTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = BudgetTests.asyncSetUp
    usage = BudgetTests.usage
    # Fixtures nhỏ dùng SQLite thật; driver chỉ mô phỏng lịch điều khiển.
    async def test_full_schedule_fence_and_first_failure(self):
        plan,cats=build_plan(ROOT)
        plan['max_run_vnd']=50;plan['max_arm_vnd']=30
        plan['sha256']=digest(canonical({k:v for k,v in plan.items() if k!='sha256'}))
        class Driver:
            offline_fixture=True
            def __init__(inner): inner.calls=[];inner.fail=None
            async def select(inner,pair,arm,catalog,ledger,collector): inner.arm=arm
            async def drain(inner): return dict(pending_ids=[],reserved_count=0,reserved_vnd=0)
            def validate_fixture(inner,row): return None
            async def run(inner,pair,report,after,admitted):
                inner.calls.append((pair['pair'],inner.arm))
                row=dict(answer='fixture',received_audio_samples=1,seg_status=['played'],
                    timing={k:1 for k in ('turn_final_ms','llm_first_text_ms','first_sentence_ready_ms','tts_first_byte_ms')})
                if pair['prelude']:
                    report['prelude_results'].append(dict(row))
                    if not await after(row): return dict(row,error='prelude')
                if len(inner.calls)==inner.fail: row['error']='no_text'
                return row
        driver=Driver()
        async def usage(): return self.usage(0)
        result=await execute(plan,cats,self.run,driver,usage,output=self.root/'out.json',
                             fence=self.root/'fence.json',expected_plan=plan['sha256'],go_ref='offline-fixture')
        self.assertEqual(result['state'],'complete')
        self.assertEqual(len(driver.calls),60)
        self.assertEqual(len(result['prelude_results']),8)
        self.assertEqual(driver.calls,[(p['pair'],a) for p in plan['pairs'] for a in p['order']])
        with self.assertRaises(FileExistsError):
            await execute(plan,cats,self.run,driver,usage,output=self.root/'out2.json',
                          fence=self.root/'fence.json',expected_plan=plan['sha256'],go_ref='offline-fixture')
        driver=Driver();driver.fail=1
        result=await execute(plan,cats,self.run,driver,usage,output=self.root/'fail.json',
                             fence=self.root/'fence2.json',expected_plan=plan['sha256'],go_ref='offline-fixture')
        self.assertEqual(result['state'],'stopped')
        self.assertEqual(len(driver.calls),1)
        self.assertEqual(sum(r['status']=='UNRUN' for r in result['schedule']),59)

    async def test_real_speech_hook_exact_delta_and_cut(self):
        from server.voice.tests.test_speech_telemetry import _speak, TEXT
        reasons=[];collector=FixtureTelemetry('B','D02',reasons.append)
        _,stream,_=await _speak(collector,step=3)
        artifact=collector.artifact()
        self.assertFalse(reasons)
        self.assertEqual(artifact['raw_answers'][stream.stream_id]['text'],TEXT)
        segments=[e for e in artifact['events'] if e['ev']=='segment' and e['say']]
        self.assertEqual(segments[0]['t_ms'],stream.timing['first_sentence_ready_ms'])
        self.assertTrue(all('reason' in e for e in artifact['events'] if e['ev']=='cut'))
        replay=compare_replay(artifact['events'])
        self.assertFalse(replay['measured_TTS_or_CPU'])
        broken=copy.deepcopy(artifact['events'])
        next(e for e in broken if e['ev']=='delta')['text']='khác'
        with self.assertRaisesRegex(ValueError,'does_not_match'): compare_replay(broken)

    async def test_telemetry_missing_delta_fails_closed(self):
        reasons=[];collector=FixtureTelemetry('A','C01',reasons.append)
        collector(dict(ev='delta',stream_id=1,turn_id=1,t_ms=0,t_mono_ns=0,len=3))
        self.assertEqual(reasons,['telemetry_delta_text_missing'])

    async def test_delivery_flags_never_pass(self):
        row=dict(answer='fixture',received_audio_samples=1,seg_status=['played'],
                 timing={k:1 for k in ('turn_final_ms','llm_first_text_ms','first_sentence_ready_ms','tts_first_byte_ms')})
        self.assertIsNone(delivery_failure(row))
        for change in [dict(error='timeout'),dict(answer=''),dict(received_audio_samples=0),
                       dict(seg_status=['unacked']),dict(seg_status=['partial']),dict(timing={})]:
            with self.subTest(change=change): self.assertIsNotNone(delivery_failure({**row,**change}))

    async def test_QA_adapter_routes_limits_and_preserves_guidance_prelude(self):
        from contextlib import asynccontextmanager
        calls=[]
        @asynccontextmanager
        async def connection(report): yield 'same-session'
        async def guidance(conn,case,mode,report,**kw):
            calls.append(('guidance',conn,case['id'],mode,kw)); return {}
        async def limit(api,case,mode,report,**kw):
            calls.append(('limits',api,case['id'],mode,kw)); return {}
        api=SimpleNamespace(CASES={'C05':{'id':'C05'},'L02':{'id':'L02'},'L03':{'id':'L03'}},
                            page_connection=connection,run_guidance_case=guidance)
        cache={};after=lambda _:None;admitted=lambda:True
        driver=QACaseDriver(api,SimpleNamespace(run_limit_case=limit),None,cache)
        for cid in ('C05','L02','L03'):
            await driver.run(dict(case_id=cid,suite='guidance' if cid=='C05' else 'limits',mode='key'),
                             {},after,admitted)
        self.assertEqual([r[0] for r in calls],['guidance','limits','limits'])
        for row in calls:
            self.assertIs(row[-1]['after_prelude'],after)
            self.assertIs(row[-1]['admitted'],admitted)
            self.assertIs(row[-1]['audio_cache'],cache)
            self.assertEqual(row[-1]['jpeg_quality'],90)

    async def test_binding_real_brain_and_ledger_injected_provider_voice(self):
        from dataclasses import fields
        from .config import load_config
        from .t570_binding import RuntimeBinding
        from .test_session import FakeContext, FakeVoice
        from .test_runtime import FakeProvider
        cfg=load_config(ROOT/'config/config.toml')
        plan,cats=build_plan(ROOT)
        names={getattr(cfg.policy,f.name) for f in fields(cfg.policy) if f.name.endswith('_model')}
        groups={}
        for name in names:
            group=cfg.cost['model_groups'].get(name,cfg.cost['claude_group'])
            groups.setdefault(group,[]).append(dict(name=name,quotaType=0,input=1,completion=5,cacheRead=.1,cacheWrite=1.25))
        pricing={'pricing_version':'offline','groups':[dict(name=g,models=m) for g,m in groups.items()]}
        binding=RuntimeBinding(cfg,pricing,self.run,cats,lambda hooks:None,
                               provider_factory=lambda:FakeProvider([.001]*10))
        collector=FixtureTelemetry('B','D02',self.run.stop)
        await binding.select(dict(case_id='D02',mode='key'),'B',cats['B'],self.b,collector)
        ctx,voice=FakeContext(),FakeVoice()
        ctx.controls['vision']='off'
        voice.session=SimpleNamespace(speech_telemetry=None,stream=None)
        brain=binding.brain_factory(ctx,voice);voice.brain=brain
        try:
            await brain.on_client(dict(type='text_in',text='fixture'))
            await brain.draft.task
            clean=await binding.drain(timeout_s=1)
            self.assertEqual(clean['pending_ids'],[])
            self.assertEqual(clean['reserved_count'],0)
            self.assertIs(brain.catalog,cats['B'])
            self.assertGreater(self.run.totals()[1]['B'],0)
            self.assertEqual(self.run.totals()[1]['A'],0)
            self.assertTrue(all(e['arm']=='B' for e in binding.events))
        finally:
            await brain.close()
