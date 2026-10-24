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
from .stt_metadata import SttMeasurements

ROOT = Path(__file__).resolve().parents[2]


class PlanTests(unittest.TestCase):
    def test_changed_tts_guard_rejected_after_plan_without_changing_head(self):
        from .t570_plan import verify_pins
        plan,_=build_plan(ROOT)
        self.assertIn('t570_tts_guard.py',plan['runner_pins'])
        original=Path.read_bytes
        def edited(path):
            raw=original(path)
            return raw+b'\n# fixture change' if path.name=='t570_tts_guard.py' else raw
        with patch.object(Path,'read_bytes',edited):
            with self.assertRaisesRegex(ValueError,'runner_changed_since_plan'):
                verify_pins(ROOT,plan)

    def test_core_ledger_change_same_head_is_rejected(self):
        from .t570_plan import verify_pins
        plan,_=build_plan(ROOT)
        original=Path.read_bytes
        ledger=ROOT/'server/brain/ledger.py'
        def changed(path):
            raw=original(path)
            return raw+b'\n# changed core code' if path==ledger else raw
        with patch.object(Path,'read_bytes',changed):
            with self.assertRaisesRegex(ValueError,'source_code_changed_since_plan'):
                verify_pins(ROOT,plan)


    def test_any_comma_must_remain_false_in_both_arms(self):
        from dataclasses import replace
        from . import t570_plan
        cfg=t570_plan.load_config(ROOT/'config/config.toml')
        for value in (True,None,0,1,'false'):
            with self.subTest(value=value), patch.object(t570_plan,'load_config',return_value=
                    replace(cfg,tts={**cfg.tts,'first_clause_any_comma':value})):
                with self.assertRaisesRegex(ValueError,'measurement_policy_changed'):
                    build_plan(ROOT)
        for tts in ({**cfg.tts,'first_clause_any_comma':False},
                    {k:v for k,v in cfg.tts.items() if k!='first_clause_any_comma'}):
            with self.subTest(tts=tts), patch.object(t570_plan,'load_config',return_value=replace(cfg,tts=tts)):
                plan,_=build_plan(ROOT)
                self.assertIs(plan['first_clause_any_comma'],False)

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
        self.assertEqual(self.run.totals()[0],20)  # high-water giữ reservation20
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
        self.assertEqual(self.run.totals()[0],30)  # settle/checkpoint không trả headroom

    async def test_bad_usage_stops_without_zero_fallback(self):
        for sample in [{},self.usage('NaN'),self.usage(-1),{**self.usage(0),'day':'old'},
                       {**self.usage(0),'scope':'other'}, self.usage(50)]:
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
            def __init__(inner):
                inner.calls=[];inner.fail=None
                inner.binding=SimpleNamespace(stt_measurements=SttMeasurements())
            async def select(inner,pair,arm,catalog,ledger,collector): inner.arm=arm
            async def drain(inner): return dict(pending_ids=[],reserved_count=0,reserved_vnd=0)
            def validate_fixture(inner,row): return None
            async def run(inner,pair,report,after,admitted):
                inner.calls.append((pair['pair'],inner.arm))
                inner.binding.stt_measurements.observe(
                    dict(type='user.utterance',turn=len(inner.calls),stt_source='given',stt_wait_ms=0),
                    dict(session_id='fixture',arm=inner.arm))
                row=dict(answer='fixture',received_audio_samples=1,seg_status=['played'],
                    session_id='fixture',turn=len(inner.calls),stt='fixture transcript',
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
        self.assertEqual(len(driver.calls),61)
        self.assertEqual(len(result['stt_measurements']),61)
        for section in ('results','prelude_results','warmup_results'):
            for row in result[section]:
                self.assertEqual(row['stt_metadata_status'],'matched')
                self.assertEqual(row['stt_metadata']['stt_source'],'given')
                self.assertEqual(row['stt_metadata']['stt_wait_ms'],0)
                self.assertIsNone(row['stt_metadata']['voice_after_pause_ms'])
                self.assertEqual(row['stt'],'fixture transcript')
        self.assertEqual(json.loads((self.root/'out.json').read_text())['stt_measurements'],result['stt_measurements'])
        self.assertEqual(len(result['warmup_results']),1)
        self.assertIs(result['warmup_results'][0]['scored'],False)
        self.assertEqual(len(result['prelude_results']),8)
        self.assertEqual(driver.calls,[(-1,'A')]+[(p['pair'],a) for p in plan['pairs'] for a in p['order']])
        with self.assertRaises(FileExistsError):
            await execute(plan,cats,self.run,driver,usage,output=self.root/'out2.json',
                          fence=self.root/'fence.json',expected_plan=plan['sha256'],go_ref='offline-fixture')
        driver=Driver();driver.fail=1
        result=await execute(plan,cats,self.run,driver,usage,output=self.root/'fail.json',
                             fence=self.root/'fence2.json',expected_plan=plan['sha256'],go_ref='offline-fixture')
        self.assertEqual(result['state'],'stopped')
        self.assertEqual(len(driver.calls),1)
        self.assertEqual(sum(r['status']=='UNRUN' for r in result['schedule']),60)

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
        from .test_t570_guards import healthy_fixture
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
                               provider_factory=lambda:FakeProvider([.001]*10),
                               health_reader=healthy_fixture)
        collector=FixtureTelemetry('B','D02',self.run.stop)
        await binding.select(dict(case_id='D02',mode='key'),'B',cats['B'],self.b,collector)
        class TelemetryVoice(FakeVoice):
            def speak(self, turn, **kwargs):
                stream = super().speak(turn, **kwargs)
                self.session.speech_telemetry(dict(ev='stream_start', stream_id=id(stream),
                                                  turn_id=turn, t_ms=0, t_mono_ns=0, prefetch=True))
                return stream
        ctx,voice=FakeContext(),TelemetryVoice()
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
            # Hai revision cùng turn; sự kiện stream cũ tới sau khi winner mới đã chọn.
            from .cost_tracker import TrackedGate
            first = brain.costs.run(99, 1)
            second = brain.costs.run(99, 2)
            streams=[]
            for n, run in enumerate((first, second)):
                speech = voice.speak(99, prefetch=True,
                    budget=TrackedGate(TurnBudgetGate(self.b, 'fixture', 30),brain.costs,run,'tts'))
                streams.append(speech)
                rid='fixture-selected-'+str(n)
                brain.costs.register(rid,run,'llm')
                brain.engine.trace(dict(type='attempt_selected',attempt_id=rid,model=cfg.policy.light_model))
            voice.session.speech_telemetry(dict(ev='cancel',stream_id=id(streams[0]),turn_id=99,
                                                t_ms=1,t_mono_ns=1,reason='superseded'))
            late=collector.rows[-1]
            self.assertEqual(late['revision'],1)
            self.assertEqual(late['winner_attempt_id'],'fixture-selected-0')
            for stream in streams: await stream.cancel('fixture')
            await binding.drain(timeout_s=1)
        finally:
            await brain.close()


class StopGateTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = BudgetTests.asyncSetUp
    usage = BudgetTests.usage

    async def setup_driver(self):
        self.plan, self.cats = build_plan(ROOT)
        self.plan.pop('warmup')  # cô lập cổng lỗi từng ca; mồi được kiểm trong RunTests
        self.plan['sha256']=digest(canonical({k:v for k,v in self.plan.items() if k!='sha256'}))
        self.good = dict(answer='fixture', received_audio_samples=1, seg_status=['played'],
                         timing={k: 1 for k in ('turn_final_ms', 'llm_first_text_ms',
                                               'first_sentence_ready_ms', 'tts_first_byte_ms')})
        owner = self
        class Driver:
            offline_fixture = True
            calls = 0
            drains = 0
            fail_prelude = False
            dirty_final = False
            async def select(inner, *args): pass
            async def drain(inner):
                inner.drains += 1
                # baseline + 60 checkpoints + final
                dirty = inner.dirty_final and inner.drains == 62
                return dict(pending_ids=['late'] if dirty else [], reserved_count=int(dirty),
                            reserved_vnd=1 if dirty else 0)
            def validate_fixture(inner, row): return None
            async def run(inner, pair, report, after, admitted):
                inner.calls += 1
                # Các trường page_connection của QA thực sự sử dụng.
                report['session_ids'].append(str(inner.calls))
                report['microphone_packets_sent'] += 1
                report['ack_callback_errors'].extend([])
                if inner.fail_prelude:
                    row = {**owner.good, 'received_audio_samples': 0}
                    report['prelude_results'].append(row)
                    if not await after(row):
                        return dict(error=row['error'], no_target_turn=True)
                return copy.deepcopy(owner.good)
        self.driver = Driver()
        self.usage_calls = 0
        async def usage():
            self.usage_calls += 1
            return self.usage(0)
        self.get_usage = usage

    async def execute(self):
        return await execute(self.plan, self.cats, self.run, self.driver, self.get_usage,
                             output=self.root/'result.json', fence=self.root/'fence.json',
                             expected_plan=self.plan['sha256'], go_ref='offline-fixture')

    async def test_unreviewed_driver_rejected_before_fence_or_usage(self):
        await self.setup_driver()
        self.driver.offline_fixture = False
        with self.assertRaisesRegex(ValueError, 'live_binding_not_reviewed'):
            await self.execute()
        self.assertEqual(self.usage_calls, 0)
        self.assertEqual(self.driver.calls, 0)
        self.assertFalse((self.root/'fence.json').exists())

    async def test_usage_baseline_error_stops_every_target_and_drains(self):
        await self.setup_driver()
        async def failed(): raise OSError('fixture usage unavailable')
        self.get_usage = failed
        result = await self.execute()
        self.assertEqual(result['state'], 'stopped')
        self.assertEqual(self.driver.calls, 0)
        self.assertTrue(all(r['status'] == 'UNRUN' for r in result['schedule']))
        self.assertEqual(self.driver.drains, 2)
        self.assertNotIn('shop_snapshots', result)

    async def test_usage_after_first_target_error_never_retries(self):
        await self.setup_driver()
        async def usage():
            self.usage_calls += 1
            if self.usage_calls > 1: raise TimeoutError('fixture')
            return self.usage(0)
        self.get_usage = usage
        result = await self.execute()
        self.assertEqual(self.driver.calls, 1)
        self.assertEqual(self.usage_calls, 2)
        self.assertEqual(sum(r['status'] == 'UNRUN' for r in result['schedule']), 59)
        self.assertEqual(result['state'], 'stopped')

    async def test_failed_prelude_leaves_target_unrun(self):
        await self.setup_driver()
        self.driver.fail_prelude = True
        result = await self.execute()
        self.assertEqual(result['stop_reason'], 'prelude_no_audio')
        self.assertTrue(all(r['status'] == 'UNRUN' for r in result['schedule']))
        self.assertFalse(result['results'][0]['scored'])
        self.assertEqual(self.driver.calls, 1)

    async def test_dirty_final_drain_never_complete(self):
        await self.setup_driver()
        self.driver.dirty_final = True
        result = await self.execute()
        self.assertEqual(self.driver.calls, 60)
        self.assertEqual(result['state'], 'stopped')
        self.assertEqual(result['stop_reason'], 'final_drain_not_clean')
        self.assertEqual(result['final_drain']['pending_ids'], ['late'])
        self.assertEqual(result['financial_finalization'], 'PENDING_POST_SHUTDOWN_SNAPSHOT_AND_DIFF')

    async def test_day_rollover_stops_paid_but_local_still_allowed(self):
        with patch.object(self.ledger, 'day', return_value='next-day'):
            self.assertFalse(await self.a.reserve('paid', 1))
            self.assertEqual(self.run.reason, 'day_changed')
            self.assertTrue(await self.a.reserve('local', 0))

    async def test_delta_offset_gap_not_silently_reconstructed(self):
        failures = []
        collector = FixtureTelemetry('A', 'C01', failures.append)
        collector(dict(ev='delta', stream_id=1, turn_id=1, t_ms=0, t_mono_ns=0,
                       text='mẫu', len=3, offset=2))
        self.assertEqual(failures, ['telemetry_delta_offset_mismatch'])
        self.assertEqual(collector.rows, [])

    async def test_real_limits_adapter_keeps_L02_paused_and_L03_resume(self):
        from contextlib import asynccontextmanager
        from bench import limits_selftest
        await self.setup_driver()
        for cid in ('L02', 'L03'):
            with self.subTest(cid=cid):
                connections, requests = [], []
                @asynccontextmanager
                async def connection(report, **kwargs):
                    inbox = asyncio.Queue()
                    page = SimpleNamespace(setup_events=[], local_image=None, frame_seq=-1)
                    async def send(message):
                        page.setup_events.append(dict(direction='sent', message=message))
                        await inbox.put(message)
                    page.send = send
                    page.snapshot_setup = lambda: {}
                    c = SimpleNamespace(page=page, session_id='same', inbox=inbox, profile=['chung'],
                                        stop_on_exit=True, welcome=dict(controls=kwargs.get('controls'),
                                                                       resumed='resume' in kwargs))
                    connections.append((c, kwargs))
                    yield c
                async def ask(page, target, mode, profile, inbox, **kwargs):
                    requests.append((target['id'], kwargs.get('send_frame', True), page.local_image))
                    return {**copy.deepcopy(self.good), 'turn':1, 'id':target['id'], 'mode':mode}
                api = SimpleNamespace(CASES={cid:dict(id=cid,image='B.png')}, page_connection=connection,
                    run_case=ask, limits_prelude=lambda _:dict(id='previous-image',image='A.png'))
                driver = QACaseDriver(api, limits_selftest, None, {})
                async def after(row): return True
                row = await driver.run(dict(case_id=cid,mode='key',suite='limits'),
                                       dict(prelude_results=[]),after,lambda:True)
                self.assertEqual(requests[0][0], 'previous-image')
                self.assertEqual(requests[1][:2], (cid, False))
                if cid == 'L02':
                    self.assertEqual(requests[1][2], 'B.png')
                    self.assertEqual(len(connections), 1)
                    self.assertTrue(any(e.get('action')=='change_window_while_paused'
                                        and e.get('frame_sent') is False for e in row['setup_before_question']))
                else:
                    self.assertFalse(connections[0][0].stop_on_exit)
                    self.assertEqual(connections[1][1]['resume'],dict(session_id='same',last_turn=1))
                    self.assertTrue(row['resumed'])
                    self.assertTrue(row['no_new_frame_after_resume'])

    async def test_real_limits_adapter_prelude_no_audio_returns_unrun(self):
        from contextlib import asynccontextmanager
        from bench import limits_selftest
        await self.setup_driver()
        calls=[]
        @asynccontextmanager
        async def connection(report, **kwargs):
            page=SimpleNamespace(setup_events=[],snapshot_setup=lambda:{})
            yield SimpleNamespace(page=page,session_id='fixture',profile=[],inbox=None)
        async def ask(*args, **kwargs):
            calls.append('prelude')
            return {**self.good,'received_audio_samples':0}
        api=SimpleNamespace(CASES={'L02':dict(id='L02',image='B.png')},page_connection=connection,
            run_case=ask,limits_prelude=lambda _:dict(id='previous-image'))
        driver=QACaseDriver(api,limits_selftest,None,{})
        async def after(row):
            failure=delivery_failure(row)
            row['error']=failure
            return failure is None
        row=await driver.run(dict(case_id='L02',mode='key',suite='limits'),
                             dict(prelude_results=[]),after,lambda:True)
        self.assertTrue(row['no_target_turn'])
        self.assertEqual(row['error'],'no_audio')
        self.assertEqual(calls,['prelude'])
