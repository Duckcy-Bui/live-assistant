"""CPU giả: lỗi từng lượt, không retry, giữ cổng tiền/drain/nguồn TTS."""
import asyncio
from dataclasses import fields, replace
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from .t570_provider_policy import POLICY, ProviderFailures
from .runner_t570 import execute, FixtureTelemetry
from .t570_plan import build_plan, canonical, digest
from . import test_runner_t570 as fixtures

ROOT = Path(__file__).resolve().parents[2]
GOOD = dict(answer='Câu giả.', received_audio_samples=1, seg_status=['played'],
    timing={k:1 for k in ('turn_final_ms','llm_first_text_ms','first_sentence_ready_ms','tts_first_byte_ms')})


class PolicyTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.BudgetTests.asyncSetUp
    usage = fixtures.BudgetTests.usage

    async def exercise(self, *, failures=(), preludes=(), warmup=False, guard=None, unknown=False,
                       dirty=False, usage_error=False, duplicates=False,
                       report_guard=None, guard_phase='run'):
        plan,cats=build_plan(ROOT)
        plan.update(max_run_vnd=50,max_arm_vnd=30,pairs=[{**p,'prelude':False} for p in plan['pairs'][:3]])
        if not warmup:plan['warmup']=None
        plan['sha256']=digest(canonical({k:v for k,v in plan.items() if k!='sha256'}))
        policy=ProviderFailures(self.run);calls=[];settled=[];checkpoints=[]
        pending={};outer=self;reports=[]
        def flag():
            reports[-1][report_guard]=(['fixture'] if report_guard in
                ('health_not_ready','ack_callback_errors') else True)
        class Driver:
            offline_fixture=True
            binding=SimpleNamespace(provider_failures=policy)
            async def select(self,pair,arm,*args):
                assert not pending, 'must drain before opening next arm'
                if report_guard and guard_phase=='select' and calls:flag()
                self.origin=dict(pair=pair['pair'],case_id=pair['case_id'],arm=arm,session_id=f's{len(calls)+1}')
            async def drain(self):
                for rid in list(pending):
                    if unknown:outer.ledger.mark_unknown(rid)
                    else:outer.ledger.settle(rid,1,'estimated')
                    settled.append(rid);pending.pop(rid)
                return dict(pending_ids=['stuck'] if dirty and calls else [],reserved_count=0,reserved_vnd=0)
            def validate_fixture(self,row):return None
            async def run(self,pair,report,after,admitted):
                reports.append(report)
                self.origin['turn']=1; n=len(calls)+1;calls.append((pair['pair'],self.origin['arm']))
                rid=f'call{n}';assert admitted()
                if not await outer.run.arm(self.origin['arm']).reserve(rid,2):return dict(GOOD,error='budget')
                pending[rid]=True
                row={**GOOD,**self.origin}
                if n in failures or n in preludes:
                    reason='first_text_timeout' if n%2 else 'http_503'
                    policy.observe(self.origin,1,reason)
                    if duplicates:policy.observe(self.origin,1,reason)
                    row.update(answer='',interrupted=True)
                if guard and n==1:outer.run.stop(guard)
                if report_guard and guard_phase=='run' and n==1:flag()
                if n in preludes:
                    row.update(id='previous-image',scored=False)
                    report['prelude_results'].append(row)
                    assert not await after(row)
                    return dict(no_target_turn=True,error=row['error'])
                return row
        async def usage():
            checkpoints.append(len(calls))
            if report_guard and guard_phase=='usage' and calls:flag()
            if usage_error and calls:raise ValueError('usage_failed')
            total=sum(float(r['vnd']) for r in self.ledger.cost_snapshot(self.run.owners)['requests'].values())
            return self.usage(total)
        result=await execute(plan,cats,self.run,Driver(),usage,output=self.root/'out.json',
            fence=self.root/'fence.json',expected_plan=plan['sha256'],go_ref='CPU fixture')
        self.assertEqual(len(calls),len(set(calls)))
        return result,calls,settled,checkpoints

    async def test_two_failed_turns_continue_with_exact_money_and_no_retry(self):
        r,c,s,_=await self.exercise(failures={1,3},duplicates=True)
        self.assertEqual(len(c),6);self.assertEqual(len(s),6)
        self.assertEqual(r['provider_error_count'],2)
        self.assertEqual([x['status'] for x in r['schedule']],['FAILED','DONE','FAILED','DONE','DONE','DONE'])
        self.assertEqual([x['status'] for x in r['results']],['FAILED','DONE','FAILED','DONE','DONE','DONE'])
        self.assertEqual(sum(float(x['vnd']) for x in r['ledger_requests'].values()),6)
        self.assertIsNone(r['stop_reason']);self.assertEqual(r['final_drain']['reserved_count'],0)

    async def test_third_provider_failure_stops_before_fourth_and_counts_turns(self):
        r,c,_,_=await self.exercise(failures={1,2,3},duplicates=True)
        self.assertEqual(len(c),3);self.assertEqual(r['stop_reason'],'provider_error_limit')
        self.assertEqual(r['provider_error_count'],3)
        self.assertEqual([x['status'] for x in r['schedule']],['FAILED']*3+['UNRUN']*3)

    async def test_prelude_failure_marks_target_unrun_then_next_arm_continues(self):
        r,c,_,_=await self.exercise(preludes={1})
        self.assertEqual(len(c),6);self.assertEqual(r['provider_error_count'],1)
        self.assertEqual(r['prelude_results'][0]['status'],'FAILED')
        self.assertEqual(r['schedule'][0]['status'],'UNRUN')
        self.assertEqual(r['schedule'][0]['reason'],'prelude_provider_error')
        self.assertTrue(all(x['status']=='DONE' for x in r['schedule'][1:]))

    async def test_failed_warmup_counts_once_and_does_not_retry(self):
        r,c,_,_=await self.exercise(failures={1},warmup=True)
        self.assertEqual(len(c),7);self.assertEqual(r['warmup_results'][0]['status'],'FAILED')
        self.assertEqual(r['provider_error_count'],1)
        self.assertTrue(all(x['status']=='DONE' for x in r['schedule']))

    async def test_warmup_provider_ack_error_blocks_next_call(self):
        r,c,s,checks=await self.exercise(warmup=True,failures={1},report_guard='ack_callback_errors')
        self.assertEqual(len(c),1);self.assertEqual(len(s),1)
        self.assertEqual(checks,[0,1]);self.assertEqual(r['stop_reason'],'transport_or_health_error')
        self.assertTrue(all(x['status']=='UNRUN' for x in r['schedule']))

    async def test_warmup_provider_connection_error_blocks_next_call(self):
        r,c,_,_=await self.exercise(warmup=True,failures={1},report_guard='connection_closed_early')
        self.assertEqual(len(c),1);self.assertEqual(r['stop_reason'],'transport_or_health_error')

    async def test_successful_warmup_health_error_blocks_next_call(self):
        r,c,_,_=await self.exercise(warmup=True,report_guard='health_not_ready')
        self.assertEqual(len(c),1);self.assertEqual(r['warmup_results'][0]['status'],'FAILED')

    async def test_cleanup_flag_arrives_during_warmup_usage_blocks_next_call(self):
        r,c,_,_=await self.exercise(warmup=True,report_guard='cleanup_error',guard_phase='usage')
        self.assertEqual(len(c),1);self.assertEqual(r['stop_reason'],'transport_or_health_error')

    async def test_report_flag_during_select_blocks_driver_before_admission(self):
        r,c,_,_=await self.exercise(failures={1},report_guard='ack_callback_errors',guard_phase='select')
        self.assertEqual(len(c),1);self.assertEqual(r['stop_reason'],'transport_or_health_error')
        self.assertEqual(r['schedule'][1]['status'],'UNRUN')

    async def test_prelude_provider_with_transport_error_never_opens_next_arm(self):
        r,c,_,_=await self.exercise(preludes={1},report_guard='ack_callback_errors')
        self.assertEqual(len(c),1);self.assertEqual(r['prelude_results'][0]['status'],'FAILED')
        self.assertEqual(r['stop_reason'],'transport_or_health_error')

    async def test_unknown_still_stops_after_one_failed_turn(self):
        r,c,_,_=await self.exercise(failures={1},unknown=True)
        self.assertEqual(len(c),1);self.assertEqual(r['stop_reason'],'usage_checkpoint_failed')
        self.assertEqual(next(iter(r['ledger_requests'].values()))['vnd'],'2')

    async def test_pending_drain_stops_after_one(self):
        r,c,_,_=await self.exercise(failures={1},dirty=True)
        self.assertEqual(len(c),1);self.assertEqual(r['stop_reason'],'drain_not_clean')

    async def test_usage_failure_stops_after_one(self):
        r,c,_,_=await self.exercise(failures={1},usage_error=True)
        self.assertEqual(len(c),1);self.assertEqual(r['state'],'stopped')

    async def test_guards_are_never_cleared_by_provider_policy(self):
        # Một run/fixture riêng cho mỗi guard, không sửa reason của run thật.
        for guard in ('experiment_cap','arm_cap','daily_cap','tts_measurement_invalid',
                      'parent_stop_requested','final_audio_timeout','voice_not_ready_before_pair'):
            policy=ProviderFailures(SimpleNamespace(reason=guard,stop=lambda _:None))
            policy.observe(dict(session_id='s'),1,'http_503')
            self.assertEqual(policy.budget.reason,guard)
        r,c,_,_=await self.exercise(failures={1},guard='tts_measurement_invalid')
        self.assertEqual(len(c),1);self.assertEqual(r['stop_reason'],'tts_measurement_invalid')

    async def test_unbound_or_internal_errors_stop_without_logging_free_text(self):
        for reason in ('key_unavailable','invalid_key','budget_denied','runtime_error','private detail'):
            reasons=[];policy=ProviderFailures(SimpleNamespace(stop=reasons.append))
            policy.observe(dict(session_id='s'),1,reason)
            self.assertEqual(reasons,['provider_error_not_classified']);self.assertEqual(policy.events,[])
        policy=ProviderFailures(self.run);policy.observe(dict(session_id='s'),None,'first_text_timeout')
        self.assertEqual(self.run.reason,'provider_error_not_classified')

    async def test_duplicate_session_turn_and_old_session_do_not_match_new_turn(self):
        policy=ProviderFailures(self.run)
        for _ in range(2):policy.observe(dict(session_id='old',pair=1,arm='A'),1,'first_text_timeout')
        self.assertEqual(len(policy.events),1)
        self.assertIsNone(policy.failure(dict(session_id='new',turn=1)))
        self.assertIsNone(policy.failure(dict(session_id='old',turn=2)))

    async def test_plan_pins_policy_and_resealed_relaxation_is_rejected_before_fence(self):
        plan,cats=build_plan(ROOT)
        self.assertEqual(plan['provider_error_policy'],POLICY)
        self.assertIn('t570_provider_policy.py',plan['runner_pins'])
        for value in (None,{}, {**POLICY,'max_failed_turns':4},{**POLICY,'retry':True}):
            altered={**plan,'provider_error_policy':value}
            altered['sha256']=digest(canonical({k:v for k,v in altered.items() if k!='sha256'}))
            with self.assertRaisesRegex(ValueError,'provider_error_policy_not_pinned'):
                await execute(altered,cats,self.run,None,None,output=self.root/'out',fence=self.root/'f',
                              expected_plan=altered['sha256'],go_ref='fake')
            self.assertFalse((self.root/'f').exists())

    async def test_real_brain_notice_late_usage_drains_then_known(self):
        from .config import load_config
        from .t570_binding import RuntimeBinding
        from .test_t570_guards import healthy_fixture
        from .test_session import FakeContext, FakeVoice, FIXTURE_TIMEOUT_S
        from .providers import StreamEvent
        from .costs import Usage
        cfg=load_config(ROOT/'config/config.toml')
        cfg=replace(cfg, main_root=self.root,policy=replace(cfg.policy,hedge_enabled=False,
            attempt_first_text_timeout_s=.02))
        _,cats=build_plan(ROOT)
        groups={}
        for f in fields(cfg.policy):
            if f.name.endswith('_model'):
                model=getattr(cfg.policy,f.name);g=cfg.cost['model_groups'].get(model,cfg.cost['claude_group'])
                groups.setdefault(g,{})[model]=dict(name=model,quotaType=0,input=1,completion=5,cacheRead=.1,cacheWrite=1.25)
        pricing={'groups':[dict(name=g,models=list(m.values())) for g,m in groups.items()]}
        release=asyncio.Event();calls=[]
        class Provider:
            async def aclose(self):
                calls.append('closed')
            async def stream(self,*a,**kw):
                calls.append('sent')
                await release.wait()  # Chỉ mở khi BrainSession đã báo timeout, không đua sleep.
                yield StreamEvent('text',text='Chữ về muộn.')
                yield StreamEvent('usage',usage=Usage(100,10),usage_source='message_delta')
                yield StreamEvent('done')
        binding=RuntimeBinding(cfg,pricing,self.run,cats,lambda _:None,
            provider_factory=Provider,health_reader=healthy_fixture)
        collector=FixtureTelemetry('A','D01',self.run.stop)
        await binding.select(dict(pair=1,case_id='D01',mode='key'),'A',cats['A'],self.a,collector)
        ctx,voice=FakeContext(),FakeVoice();ctx.controls['vision']='off'
        voice.session=SimpleNamespace(speech_telemetry=None,stream=None)
        brain=binding.brain_factory(ctx,voice);voice.brain=brain
        observe=binding.provider_failures.observe
        def observed(*args):
            observe(*args);release.set()
        binding.provider_failures.observe=observed
        try:
            await brain.on_client(dict(type='text_in',text='fixture'))
            await asyncio.wait_for(brain.draft.task,FIXTURE_TIMEOUT_S)
            clean=await binding.drain(timeout_s=1)
            self.assertEqual(calls,['sent']);self.assertEqual(clean['pending_ids'],[])
            self.assertEqual(len(binding.provider_failures.events),1)
            self.assertEqual(binding.provider_failures.events[0]['reason'],'first_text_timeout')
            self.assertIsNone(self.run.reason)
            rows=self.ledger.cost_snapshot(self.run.owners)['requests']
            self.assertTrue(rows);self.assertTrue(all(x['status']!='unknown' for x in rows.values()))
            self.assertGreater(sum(float(x['vnd']) for x in rows.values()),0)
        finally:
            release.set();await brain.close()
