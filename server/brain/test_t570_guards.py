"""Cổng harness bằng dict/task giả; không health thật, model, socket hay key."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from . import t570_binding
from .t570_binding import RuntimeBinding
from .t570_tts_guard import TtsMeasurementGuard


def healthy_fixture():
    return dict(status='ready',models={m:'loaded' for m in ('whisper','silero','vieneu')},
                warmup={'whisper_text_ok':True},vieneu={'state':'ready','pid':123},
                gpu={'free_mib':500},problems=[])


class ReadinessTests(unittest.IsolatedAsyncioTestCase):
    def binding(self, reader):
        reasons=[]
        with patch.object(t570_binding,'RuntimeFactory',side_effect=lambda *a,**k:SimpleNamespace()):
            binding=RuntimeBinding(None,{},SimpleNamespace(arm=lambda arm:None,stop=reasons.append,reason=None),
                {'A':object(),'B':object()},None,health_reader=reader)
        return binding,reasons

    async def select(self,binding,arm='A',pair=1):
        await binding.select(dict(pair=pair,case_id='D02'),arm,binding.catalogs[arm],
                             SimpleNamespace(arm=arm),None)

    async def test_recheck_each_pair_and_arm_no_cached_startup(self):
        states=iter([healthy_fixture(),healthy_fixture(),{**healthy_fixture(),'status':'degraded'}])
        binding,reasons=self.binding(lambda:next(states))
        await self.select(binding)
        await self.select(binding,'B')
        with self.assertRaisesRegex(ValueError,'voice_not_ready_before_pair'):
            await self.select(binding,'A',2)
        self.assertIsNone(binding.active)
        self.assertEqual([r['ok'] for r in binding.readiness_checks],[True,True,False])
        self.assertEqual(reasons,['voice_not_ready_before_pair'])

    async def test_exception_invalid_or_missing_health_fail_closed(self):
        def fail():raise RuntimeError('private health detail')
        for reader in (fail,lambda:None,lambda:{},None):
            with self.subTest(reader=reader):
                binding,reasons=self.binding(reader)
                with self.assertRaisesRegex(ValueError,'voice_not_ready_before_pair'):
                    await self.select(binding)
                self.assertIsNone(binding.active)
                self.assertEqual(reasons,['voice_not_ready_before_pair'])
                self.assertNotIn('private health detail',str(binding.readiness_checks))


class TtsGuardTests(unittest.TestCase):
    def test_local_only_and_all_fallback_signal_paths(self):
        origin=dict(session_id='s',pair=1,arm='A',case_id='D02')
        for event in [
            {'type':'voice.cost','engine':'openai','vnd':0},
            {'type':'voice.cost','engine':'piper','vnd':0},
            *[{'type':kind,'code':code,'engine':'vieneu_local'} for kind,code in (
                ('voice.notice','provider_fallback'),('notice','tts_fallback'),
                ('notice','tts_fallback_local'),('voice.notice','tts_text_sent'))],
            {'type':'cost','last':{'turn':1,'tts_by_engine':{'openai':{'vnd':0}}}},
            {'type':'cost','rows':[{'turn':1,'tts_by_engine':{'piper':{'vnd':0}}}]},
        ]:
            with self.subTest(event=event):
                reasons=[];budget=SimpleNamespace(stop=reasons.append,reason='tts_measurement_invalid')
                guard=TtsMeasurementGuard(budget)
                guard.observe({'type':'voice.cost','engine':'vieneu_local'},origin)
                guard.observe({'type':'cost','last':{'tts_by_engine':{'vieneu_local':{'vnd':0}}}},origin)
                self.assertEqual(reasons,[])
                guard.observe(event,origin)
                self.assertEqual(reasons,['tts_measurement_invalid'])
                self.assertEqual(len(guard.events),1)

    def test_late_event_invalidates_original_turn_not_next_arm(self):
        reasons=[];guard=TtsMeasurementGuard(SimpleNamespace(stop=reasons.append,reason='tts_measurement_invalid'))
        report={'results':[dict(session_id='old',turn=1),dict(session_id='new',turn=1)],
                'schedule':[dict(pair=1,arm='A',status='DONE'),dict(pair=1,arm='B',status='UNRUN')]}
        guard.update_report(report)
        event=dict(type='voice.cost',turn_id=1,engine='openai',tts_request_id='late',vnd=3)
        origin=dict(session_id='old',pair=1,arm='A',case_id='D02')
        guard.observe(event,origin);guard.observe(event,origin)
        self.assertEqual(len(guard.events),1)
        self.assertFalse(report['results'][0]['measurement_valid'])
        self.assertNotIn('measurement_valid',report['results'][1])
        self.assertEqual([r['status'] for r in report['schedule']],['FAILED','UNRUN'])
        self.assertEqual(report['state'],'stopped')

    def test_unknown_is_pending_not_fallback_and_local_evidence_clears_it(self):
        reasons=[];guard=TtsMeasurementGuard(SimpleNamespace(stop=reasons.append,reason=None))
        origin=dict(session_id='s',pair=1,arm='A',case_id='D02')
        guard.observe(dict(type='cost',last={'turn':1,'tts_by_engine':{'unknown':{'vnd':0,'unknown':True}}}),origin)
        self.assertTrue(guard.pending)
        self.assertEqual(guard.events,[])
        self.assertEqual(reasons,[])
        guard.observe(dict(type='cost',last={'turn':1,'tts_by_engine':{'vieneu_local':{'vnd':0}}}),origin)
        guard.check_complete('drain_clean')
        self.assertFalse(guard.pending)
        self.assertEqual(reasons,[])

    def test_unknown_at_clean_gate_stops_without_claiming_fallback(self):
        for event in ({'type':'voice.cost','turn_id':1},
                      {'type':'cost','last':{'turn':1,'tts_by_engine':{'unknown':{'vnd':5}}}}):
            with self.subTest(event=event):
                reasons=[]
                budget=SimpleNamespace(reason=None)
                def stop(reason):reasons.append(reason);budget.reason=reason
                budget.stop=stop
                guard=TtsMeasurementGuard(budget)
                report={'results':[dict(session_id='s',turn=1)],
                        'schedule':[dict(pair=1,arm='A',status='DONE')]}
                guard.update_report(report)
                guard.observe(event,dict(session_id='s',pair=1,arm='A',case_id='D02'))
                self.assertEqual(reasons,[])
                guard.check_complete('drain_clean')
                self.assertEqual(reasons,['tts_evidence_incomplete'])
                self.assertEqual(guard.events,[])
                self.assertFalse(report['results'][0]['measurement_valid'])
                self.assertEqual(report['results'][0]['error'],'tts_evidence_incomplete')
                self.assertEqual(report['state'],'stopped')

    def test_audio_without_any_engine_evidence_cannot_pass(self):
        budget=SimpleNamespace(reason=None)
        def stop(reason):budget.reason=reason
        budget.stop=stop
        guard=TtsMeasurementGuard(budget)
        report={'results':[dict(session_id='s',turn=1,pair=1,arm='A',received_audio_samples=100)],
                'schedule':[dict(pair=1,arm='A',status='DONE')]}
        guard.update_report(report)
        guard.check_complete('drain_clean')
        self.assertEqual(budget.reason,'tts_evidence_incomplete')
        self.assertFalse(report['results'][0]['measurement_valid'])
        self.assertEqual(report['schedule'][0]['status'],'FAILED')
        self.assertEqual(guard.events,[])


class TtsDrainTests(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_money_remains_reserved_amount_after_clean_gate(self):
        from pathlib import Path
        import tempfile
        from .ledger import BudgetLedger
        from .t570_budget import ExperimentBudget
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
            ledger=BudgetLedger(Path(td)/'ledger.sqlite3',cap_vnd=100)
            budget=ExperimentBudget(ledger,run_cap=50,arm_cap=30)
            budget.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=0))
            gate=budget.arm('A')
            self.assertTrue(await gate.reserve('unresolved',20))
            gate.mark_unknown('unresolved')
            with patch.object(t570_binding,'RuntimeFactory',side_effect=lambda *a,**k:SimpleNamespace()):
                binding=RuntimeBinding(None,{},budget,{'A':object(),'B':object()},None,
                                       health_reader=lambda:(_ for _ in ()).throw(AssertionError('no new health')))
            binding.tts_guard.observe({'type':'cost','last':{'turn':1,'tts_by_engine':{'unknown':{'vnd':20}}}},
                dict(session_id='s',pair=1,arm='A',case_id='D02'))
            clean=await binding.drain()
            self.assertEqual(clean['reserved_count'],0)
            row=ledger.cost_snapshot(budget.owners)['requests']['unresolved']
            self.assertEqual(row['status'],'unknown')
            self.assertEqual(float(row['vnd']),20)
            self.assertEqual(binding.tts_guard.events,[])
            self.assertEqual(len(binding.tts_guard.unresolved),1)
            self.assertEqual(budget.reason,'unknown')  # không đổi lý do tiền đã có
            with self.assertRaisesRegex(ValueError,'measurement_stopped'):
                await binding.select(dict(pair=2,case_id='D02'),'B',binding.catalogs['B'],budget.arm('B'),None)

    async def test_raw_late_event_forwarded_and_paid_request_settles_after_stop(self):
        import asyncio
        from pathlib import Path
        import tempfile
        from .ledger import BudgetLedger
        from .t570_budget import ExperimentBudget
        from .runner_t570 import drain_clean
        for engine,notice_first in (('openai',False),('openai',True),('vieneu_local',False)):
            with self.subTest(engine=engine,notice_first=notice_first), tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
                ledger=BudgetLedger(Path(td)/'ledger.sqlite3',cap_vnd=100)
                budget=ExperimentBudget(ledger,run_cap=50,arm_cap=30)
                budget.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=0))
                gate=budget.arm('A');self.assertTrue(await gate.reserve('already-sent',5))
                received=[]
                async def emit(event):
                    received.append(event)
                    if event.get('type')=='voice.cost':
                        binding.tts_guard.observe(dict(type='cost',last={'turn':1,
                            'tts_by_engine':{event['engine']:{'vnd':3}}}),origin)
                session=SimpleNamespace(speech_telemetry=None,stream=None,_tasks=set(),state='idle')
                def vf(hooks):return SimpleNamespace(hooks=hooks,session=session)
                with patch.object(t570_binding,'RuntimeFactory',side_effect=lambda *a,**k:SimpleNamespace()):
                    binding=RuntimeBinding(None,{},budget,{'A':object(),'B':object()},vf,
                                           health_reader=healthy_fixture)
                pair=dict(pair=1,case_id='D02')
                await binding.select(pair,'A',binding.catalogs['A'],gate,None)
                hooks=SimpleNamespace(emit=emit)
                voice=binding.voice_factory(hooks)
                origin=binding.voice_origins[id(voice)]
                origin['session_id']='old'
                binding.sessions.append((SimpleNamespace(engine=SimpleNamespace(pending=[]),draft=None),voice))
                release=asyncio.Event();started=asyncio.Event()
                async def paid_request():
                    started.set();await release.wait()
                    gate.settle('already-sent',3,'estimated')
                    await voice.hooks.emit(dict(type='voice.cost',turn_id=1,engine=engine,
                                               tts_request_id='already-sent',vnd=3))
                task=asyncio.create_task(paid_request());session._tasks.add(task)
                await started.wait()
                binding.tts_guard.observe(dict(type='cost',last={'turn':1,
                    'tts_by_engine':{'unknown':{'vnd':5,'unknown':True}}}),origin)
                self.assertIsNone(budget.reason)
                self.assertEqual(binding.tts_guard.events,[])
                await voice.hooks.emit({'type':'assistant.speech_done','turn_id':1})
                if notice_first:
                    await voice.hooks.emit(dict(type='voice.notice',code='provider_fallback',engine='piper'))
                    self.assertEqual(budget.reason,'tts_measurement_invalid')
                    self.assertFalse(await gate.reserve('new-paid',1))
                draining=asyncio.create_task(binding.drain(timeout_s=1))
                await asyncio.sleep(0)
                self.assertFalse(draining.done())
                release.set()
                clean=await draining
                await task
                self.assertFalse(task.cancelled())
                self.assertTrue(drain_clean(clean))
                self.assertEqual(received[-1]['type'],'voice.cost')
                if engine=='vieneu_local':
                    self.assertIsNone(budget.reason)
                    self.assertFalse(binding.tts_guard.pending)
                else:
                    self.assertEqual(budget.reason,'tts_measurement_invalid')
                    self.assertFalse(await gate.reserve('new-paid-after',1))
                rows=ledger.cost_snapshot(budget.owners)['requests']
                self.assertEqual(len(rows),1)
                self.assertEqual(rows['already-sent']['status'],'estimated')
                self.assertEqual(float(rows['already-sent']['vnd']),3)
                if engine!='vieneu_local':
                    with self.assertRaisesRegex(ValueError,'measurement_stopped'):
                        await binding.select(pair,'B',binding.catalogs['B'],budget.arm('B'),None)
                else:
                    await binding.select(pair,'B',binding.catalogs['B'],budget.arm('B'),None)
                self.assertIs(hooks.emit,emit)  # không sửa callback app gốc
