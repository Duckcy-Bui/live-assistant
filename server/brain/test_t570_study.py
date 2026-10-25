"""L-63 CPU: cổng manifest/quỹ, không có key/socket/model thật."""
import asyncio
from copy import deepcopy
from decimal import Decimal
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from .ledger import BudgetLedger
from .stt_metadata import stt_metadata, SttMeasurements
from .t570_approval import validate_approval
from .t570_budget import ExperimentBudget
from .t570_plan import build_plan, canonical, digest
from .t570_preflight import schedule, build_preflight
from .t570_study import validate_study, conditions, warmups, catalogs_for_plan
from .config import load_config

ROOT=Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('study,count,arms', [('q7',4,{'A','B'}),('q8',72,{'B','BC','BCH'})])
def test_manifest_schedule_and_preflight(study,count,arms):
    plan,cats=build_plan(ROOT,study=study)
    assert validate_study(plan)==study
    assert set(cats)==arms
    cases=json.loads((ROOT/'tests/fixtures/g2/cases.json').read_text())
    indexed={c['id']:c for g in ('guidance','observation_limits') for c in cases[g]}
    assert len(schedule(plan,indexed))==count
    spec=json.loads((ROOT/'server/brain/t5.70-plan.json').read_text())
    reloaded=catalogs_for_plan(ROOT,spec,plan)
    assert {a:{k:p.system_prompt for k,p in c.profiles.items()} for a,c in cats.items()}=={
        a:{k:p.system_prompt for k,p in c.profiles.items()} for a,c in reloaded.items()}
    raw=(ROOT/'server/brain/reviews/t570-run3-20261025/pricing.raw.json').read_bytes()
    report=asyncio.run(build_preflight(load_config(ROOT/'config/config.toml'),plan,cats,raw))
    assert len(report['rows'])==count
    assert set(report['totals_by_arm'])==arms
    if study=='q8':
        assert len(warmups(plan))==3
        assert len({p['case_id'] for p in plan['pairs']})==20
        assert {r['primary_reserve_max_vnd'] for r in report['totals_by_arm'].values()}=={'1107.55125000'}
        assert all(cats[a].get('chung').system_prompt==cats['B'].get('chung').system_prompt for a in arms)
    else:
        assert warmups(plan)==[]
        assert [r['image'] for r in report['rows']]==['general-01.png',None,'general-01.png',None]


def test_study_mutations_rejected_even_after_rehash():
    plan,_=build_plan(ROOT,study='q8')
    mutations=[lambda p:p['study']['conditions']['BC'].update(cache_system_prompt=1),
        lambda p:p['study']['conditions']['BCH'].update(stt_hint_ms=251),
        lambda p:p['study']['conditions'].update(extra={}),
        lambda p:p['study'].update(shared_lock=True),
        lambda p:p['pairs'].pop(),lambda p:p['pairs'][0]['order'].reverse(),
        lambda p:p['warmups'].pop(),lambda p:p.update(max_run_vnd=3001),
        lambda p:p.update(max_arm_vnd=999),lambda p:p.update(study=None)]
    for change in mutations:
        bad=deepcopy(plan);change(bad)
        bad['sha256']=digest(canonical({k:v for k,v in bad.items() if k!='sha256'}))
        with pytest.raises(ValueError):validate_study(bad)
        doc=dict(task='T5.70',approved_by='la-lead',decision='GO',day='fixture',go_ref='fixture',
            plan_sha256=bad['sha256'],max_run_vnd=bad['max_run_vnd'],max_arm_vnd=bad['max_arm_vnd'])
        with pytest.raises(ValueError):validate_approval(doc,bad,'fixture')


def test_3000_requires_named_study_and_cannot_borrow_condition(tmp_path):
    async def run():
        ledger=BudgetLedger(tmp_path/'ledger.db',20000)
        with pytest.raises(ValueError):ExperimentBudget(ledger,run_cap=3000)
        b=ExperimentBudget(ledger,study='q8',run_cap=3000,arm_cap=1000)
        b.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=0))
        for a in b.arms:
            assert await b.arm(a).reserve(a,900)
            b.arm(a).settle(a,900,'final')
        assert not await b.arm('B').reserve('too-big',101)
        assert b.reason=='experiment_cap'
        assert not await b.arm('BCH').reserve('after-stop',1)
        assert not ledger.cost_snapshot(['too-big','after-stop'])['requests']
        with pytest.raises(ValueError):b.arm('A')
    asyncio.run(run())


def test_q8_exposure_monotonic_and_unknown_stops_all(tmp_path):
    async def run():
        ledger=BudgetLedger(tmp_path/'ledger.db',20000)
        b=ExperimentBudget(ledger,study='q8',run_cap=60,arm_cap=40)
        b.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=100))
        assert await b.arm('BC').reserve('a',40)
        b.arm('BC').settle('a',1,'final')
        b.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=101))
        assert b.totals()[0]==40
        assert not await b.arm('BCH').reserve('b',21)
        assert b.totals()[0]==40
        other=ExperimentBudget(ledger,study='q8',run_cap=100,arm_cap=100)
        other.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=101))
        assert await other.arm('B').reserve('unknown',10)
        other.arm('B').mark_unknown('unknown')
        assert not await other.arm('BC').reserve('late',1)
        assert Decimal(ledger.cost_snapshot(['unknown'])['requests']['unknown']['vnd'])==10
    asyncio.run(run())


def test_hint_metadata_uses_origin_and_keeps_flag_off_shape():
    old=stt_metadata(dict(stt_source='early',stt_wait_ms=0,stt_early_busy_at_commit=False,voice_after_pause_ms=0))
    assert set(old)=={'stt_source','stt_wait_ms','stt_early_busy_at_commit','voice_after_pause_ms'}
    event=dict(type='user.utterance',turn=2,stt_source='hint',stt_hint_used=True,stt_wait_ms=0,
        stt_early_busy_at_commit=False,voice_after_pause_ms=0,text='not recorded')
    m=SttMeasurements();m.observe(event,dict(arm='BCH',session_id='old'))
    m.observe(dict(event,turn=3),dict(arm='B',session_id='new'))
    report=dict(results=[dict(arm='BCH',session_id='old',turn=2)])
    m.update_report(report)
    assert report['results'][0]['stt_metadata']['stt_hint_used'] is True
    assert report['results'][0]['stt_metadata']['stt_source']=='hint'
    assert 'not recorded' not in repr(m.rows)
    assert stt_metadata(dict(event,stt_hint_used=1))['stt_hint_used'] is None
    assert stt_metadata(dict(stt_source='hint'))['stt_hint_used'] is None


def test_reject_manifest_before_entrypoint_external_ports(tmp_path):
    from .t570_entrypoint import WSExperiment,EntryPorts
    plan,cats=build_plan(ROOT,study='q8')
    plan['study']['conditions']['BCH']['stt_hint_ms']=0
    plan['sha256']=digest(canonical({k:v for k,v in plan.items() if k!='sha256'}))
    cfg=load_config(ROOT/'config/config.toml')
    with patch.object(EntryPorts,'validate'),patch('server.brain.t570_entrypoint.verify_pins') as pins:
        experiment=WSExperiment(cfg,{},plan,cats,SimpleNamespace())
        with pytest.raises(ValueError,match='study_manifest_changed'):
            asyncio.run(experiment.run(output=tmp_path/'never',go_ref='fixture',expected_plan=plan['sha256'],clean_before=True))
    pins.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_approved_q8_slot_and_parent_restore_preserve_all_three_owners(tmp_path):
    from .t570_slot import RunSlot
    from .t570_parent import restored_budget
    plan,_=build_plan(ROOT,study='q8')
    ledger=BudgetLedger(tmp_path/'ledger.db',20000)
    slot=RunSlot(tmp_path/'slot.json',day=ledger.day)
    kwargs=dict(go_ref='fixture',plan_sha256=plan['sha256'],port=18770,
        ledger_day=ledger.day(),clean_before=True,daily_remaining_vnd=20000,max_run_vnd=3000)
    with pytest.raises(ValueError):slot.acquire(**kwargs)
    assert not slot.path.exists()
    try:
        slot.acquire(**kwargs,study='q8')
        assert slot.record['study']=='q8'
    finally:slot.abandon_handle()
    async def seed():
        for a in ('B','BC','BCH'):
            assert await ledger.reserve(a,1)
            ledger.settle(a,1,'final')
    asyncio.run(seed())
    report=dict(plan=plan,ledger_requests=ledger.cost_snapshot(('B','BC','BCH'))['requests'],
        budget_state=dict(day=ledger.day(),owners={a:a for a in ('B','BC','BCH')},
                          shop_baseline='100',shop_delta='3',reason=None))
    b=restored_budget(None,plan,ledger,report)
    assert b.arms==('B','BC','BCH') and b.run_cap==3000
    exposure,arms,rows=b.totals()
    assert exposure>=3  # Parent chỉ settle; giữ exposure bảo thủ, không mở admission.
    assert sum(arms.values())==3 and len(rows)==3 and b.shop_delta==3
    report['budget_state']['owners']['B']='A'
    with pytest.raises(ValueError,match='child_owners_invalid'):restored_budget(None,plan,ledger,report)


def test_condition_summary_requires_pair_provenance_and_does_not_fill_failures():
    from .t570_analysis import summarize
    plan,_=build_plan(ROOT,study='q8')
    report=dict(plan=plan,results=[])
    for p in plan['pairs']:
        for a in p['order']:
            report['results'].append(dict(pair=p['pair'],arm=a,status='DONE',seg_status=['played'],
                stt='fixture',model='haiku',timing=dict(turn_final_ms=0,llm_first_text_ms=100,
                    first_sentence_ready_ms=200,tts_first_byte_ms=300)))
    result=summarize(report)
    assert result['complete_triples']==[]
    reviews={name:{str(p['pair']):dict(setup_same=True,history_same=True,revision_provenance=True)
                   for p in plan['pairs']} for name in ('BC-minus-B','BCH-minus-BC','BCH-minus-B')}
    result=summarize(report,pair_review=reviews)
    assert len(result['complete_triples'])==20
    report['results'][0]['status']='FAILED'
    result=summarize(report,pair_review=reviews)
    assert len(result['complete_triples'])==19
    assert result['latency_gate'] is None and result['acceptance']=='NOT_EVALUATED'
    assert result['device_roundtrip_ms'] is None


def test_voice_condition_factory_clones_config_without_reload_or_mutating_other_condition(tmp_path):
    from .t570_startup import prepare_real_voice
    from .test_t570_entrypoint import healthy
    cfg=load_config(ROOT/'config/config.toml')
    built=[]
    def factory(c,**kw):
        built.append((c,kw));return object()
    sup=SimpleNamespace(proc=None,stop=lambda:None)
    with patch('server.voice.health._state',{'status':'cold'}), \
         patch('server.voice.bridge.preload') as preload, \
         patch('server.voice.bridge.voice_health',healthy), \
         patch('server.voice.bridge.make_voice_factory',factory), \
         patch('server.voice.tts.vieneu_local.supervisor_for',return_value=sup):
        v=asyncio.run(prepare_real_voice(cfg,lambda: (_ for _ in ()).throw(AssertionError('key read')),tmp_path))
        v.condition_factory(250);v.condition_factory(0)
        assert preload.call_count==1
        assert [c.vad.stt_hint_ms for c,_ in built]==[0,250,0]
        assert len({id(c.vad) for c,_ in built})==3
        assert all(c.stt.shared_lock is False for c,_ in built)
        assert len({c.tts.worker_socket for c,_ in built})==1
        assert all(k['load_models'] is False for _,k in built)
        with pytest.raises(ValueError):v.condition_factory(True)
        assert asyncio.run(v.close())['stopped']


@pytest.mark.parametrize('bad', ['prefix','hint'])
def test_condition_factory_mismatch_blocks_before_any_request(tmp_path,bad):
    from .t570_binding import RuntimeBinding
    from .t570_startup import harness_config
    from .test_t570_guards import healthy_fixture
    from server.voice.config import VoiceConfig
    plan,cats=build_plan(ROOT,study='q8')
    ledger=BudgetLedger(tmp_path/'ledger.db',20000)
    budget=ExperimentBudget(ledger,study='q8',run_cap=3000,arm_cap=1000)
    made=[]
    class Factory:
        def __init__(self,cfg,pricing,**kw):self.create=kw['provider_factory']
        def __call__(self,ctx,voice):
            return SimpleNamespace(engine=SimpleNamespace(provider=self.create(),trace=lambda e:None),
                costs=SimpleNamespace(requests={}))
    def provider(**kw):
        made.append(kw)
        return SimpleNamespace(system_cache_prefixes=())  # Cố ý bỏ prefix đã được truyền.
    def wrong_voice(hooks):
        return SimpleNamespace(session=SimpleNamespace(cfg=VoiceConfig()))  # hint=0 thay vì250.
    with patch.object(sys.modules[RuntimeBinding.__module__],'RuntimeFactory',Factory):
        binding=RuntimeBinding(harness_config(load_config(ROOT/'config/config.toml')),{},budget,cats,None,
            provider_factory=provider,health_reader=healthy_fixture,study=plan['study'],
            voice_condition_factory=lambda hint:wrong_voice)
    binding.active=(dict(pair=1,case_id='D02'),'BCH',lambda e:None)
    if bad=='prefix':
        with pytest.raises(ValueError,match='condition_provider_prefix_mismatch'):
            binding.brain_factory(SimpleNamespace(id='fixture'),object())
        assert made[0]['system_cache_prefixes']==tuple(p.system_prompt for p in cats['BCH'].profiles.values())
    else:
        with pytest.raises(ValueError,match='condition_voice_mismatch'):
            binding.voice_factory(SimpleNamespace(emit=lambda e:None))
        assert made==[]
    assert not ledger.cost_snapshot([])['requests'] and not budget.owners
    assert budget.reason=='condition_'+('provider_prefix_mismatch' if bad=='prefix' else 'voice_mismatch')
