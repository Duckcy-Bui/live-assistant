"""Q11 manifest/GO/cap/catalog/analysis fail-closed; chỉ dữ liệu và SQLite tạm."""
import asyncio
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from .config import load_config
from .ledger import BudgetLedger
from .t570_approval import validate_approval
from .t570_plan import build_plan,canonical,digest,verify_pins
from .t570_preflight import build_preflight,schedule
from .t570_study import validate_study,conditions,catalogs_for_plan
from .t570_budget import ExperimentBudget
from .t570_analysis import summarize
from .t581_analysis import token_report
ROOT=Path(__file__).resolve().parents[2]


def test_q11_exact_selected_schedule_caps_and_preflight():
    plan,cats=build_plan(ROOT,study='q11')
    from .reviews.q11_plan_bounds import layout
    assert plan['pairs']==layout(ROOT)[0]
    assert (plan['max_run_vnd'],plan['max_arm_vnd'])==(2500,1250)
    assert conditions(plan)['B2']['max_output_tokens']==320
    assert conditions(plan)['BCH']['max_output_tokens']==240
    assert all(s['cache_system_prompt'] and s['stt_hint_ms']==250 for s in conditions(plan).values())
    spec=json.loads((ROOT/'server/brain/t5.70-plan.json').read_text())
    loaded=catalogs_for_plan(ROOT,spec,plan)
    assert loaded==cats
    assert plan['pins']['server/brain/t581-b2.json']==digest((ROOT/'server/brain/t581-b2.json').read_bytes())
    raw=(ROOT/'server/brain/reviews/q8-20261025/pricing.raw.json').read_bytes()
    report=asyncio.run(build_preflight(load_config(ROOT/'config/config.toml'),plan,cats,raw))
    assert len(report['rows'])==50
    assert {r['max_tokens'] for r in report['rows'] if r['arm']=='B2'}=={320}
    assert {r['max_tokens'] for r in report['rows'] if r['arm']=='BCH'}=={240}
    assert report['totals_by_arm']['B2']['primary_reserve_max_vnd']=='1213.33875000'
    assert report['totals_by_arm']['BCH']['primary_reserve_max_vnd']=='1129.91531250'
    assert all(len(cats['B2'].get(k).system_prompt.encode())>2400 for k in cats['B2'].profiles)
    verify_pins(ROOT,plan)


@pytest.mark.parametrize('change',[
 lambda p:p['study']['conditions']['B2'].update(max_output_tokens=240),
 lambda p:p['study']['conditions']['BCH'].update(max_output_tokens=320),
 lambda p:p['study']['conditions']['B2'].update(max_output_tokens=True),
 lambda p:p['study']['conditions']['B2'].update(prompt='B'),
 lambda p:p['study']['conditions']['B2'].update(stt_hint_ms=0),
 lambda p:p['study']['conditions']['B2'].update(cache_system_prompt=False),
 lambda p:p['study']['conditions'].update(B={}),
 lambda p:p.update(max_arm_vnd=1251),lambda p:p.update(max_run_vnd=2501),
 lambda p:p['pairs'].pop(),lambda p:p['warmups'].pop(),
 lambda p:p['pairs'][-1].update(comparison='common_Q8_20'),
 lambda p:p['study']['b2_text_sha256'].update({'profiles/system.md':'0'*64}),
])
def test_mutation_after_rehash_rejected_before_external_ports(tmp_path,change):
    from .t570_entrypoint import WSExperiment,EntryPorts
    plan,cats=build_plan(ROOT,study='q11');change(plan)
    plan['sha256']=digest(canonical({k:v for k,v in plan.items() if k!='sha256'}))
    doc=dict(task='T5.70',approved_by='la-lead',decision='GO',day='fixture',go_ref='fixture',
        plan_sha256=plan['sha256'],max_run_vnd=plan['max_run_vnd'],max_arm_vnd=plan['max_arm_vnd'])
    with pytest.raises(ValueError):validate_approval(doc,plan,'fixture')
    cfg=load_config(ROOT/'config/config.toml')
    with patch.object(EntryPorts,'validate'),patch('server.brain.t570_entrypoint.verify_pins') as pins:
        exp=WSExperiment(cfg,{},plan,cats,SimpleNamespace())
        with pytest.raises(ValueError):asyncio.run(exp.run(output=tmp_path/'never',go_ref='fixture',
            expected_plan=plan['sha256'],clean_before=True))
    pins.assert_not_called();assert not list(tmp_path.iterdir())


def test_named_q11_budget_arm_no_borrow_and_approval():
    plan,_=build_plan(ROOT,study='q11')
    doc=dict(task='T5.70',approved_by='la-lead',decision='GO',day='fixture',go_ref='fixture',
        plan_sha256=plan['sha256'],max_run_vnd=2500,max_arm_vnd=1250)
    assert validate_approval(doc,plan,'fixture')==doc
    bad=deepcopy(doc);bad['max_arm_vnd']=1251
    with pytest.raises(ValueError):validate_approval(bad,plan,'fixture')


@pytest.mark.parametrize('case',['arm_cap','run_high_water','unknown'])
def test_q11_exposure_limit_and_unknown(tmp_path,case):
    async def run():
        ledger=BudgetLedger(tmp_path/'money.db',20000)
        with pytest.raises(ValueError):ExperimentBudget(ledger,run_cap=2500,arm_cap=1250)
        budget=ExperimentBudget(ledger,study='q11',run_cap=2500,arm_cap=1250)
        budget.checkpoint(dict(day=ledger.day(),scope='live-assistant-key',total_vnd=0))
        assert await budget.arm('B2').reserve('a',1250)
        if case=='arm_cap':
            assert not await budget.arm('B2').reserve('b',Decimal('.01'))
            assert budget.reason=='experiment_cap'
        elif case=='run_high_water':
            budget.arm('B2').settle('a',1,'final')
            assert budget.totals()[0]==1250
            assert await budget.arm('BCH').reserve('b',1250)
            budget.arm('BCH').settle('b',1,'final')
            assert budget.totals()[0]==1251
            assert not await budget.arm('B2').reserve('c',1250)
        else:
            budget.arm('B2').mark_unknown('a')
            assert not await budget.arm('BCH').reserve('c',1)
            row=ledger.cost_snapshot(['a'])['requests']['a']
            assert row['status']=='unknown' and Decimal(str(row['vnd']))==1250
        assert 'c' not in ledger.cost_snapshot(['a','b','c'])['requests']
    asyncio.run(run())


def result_fixture():
    plan,_=build_plan(ROOT,study='q11');rows=[]
    for p in plan['pairs']:
        for a in p['order']:
            rows.append(dict(pair=p['pair'],arm=a,case_id=p['case_id'],status='DONE',seg_status=['played'],
                stt='fixture',model='haiku',session_id=f'{a}-{p["pair"]}',turn=1,
                timing=dict(turn_final_ms=0,llm_first_text_ms=100,first_sentence_ready_ms=200,tts_first_byte_ms=300)))
    return dict(plan=plan,results=rows)


def test_pair_summary_keeps_c04_separate_and_missing_failure_unscored():
    report=result_fixture();review={str(p['pair']):dict(setup_same=True,history_same=True,revision_provenance=True) for p in report['plan']['pairs']}
    out=summarize(report,pair_review=review)
    assert out['common_Q8_20']['all']['eligible']==20 and out['extra_C04']['eligible']==1
    assert out['common_Q8_20']['guidance']['expected']==10
    report['results'][-1]['status']='FAILED'
    out=summarize(report,pair_review=review)
    assert out['common_Q8_20']['all']['eligible']==20 and out['extra_C04']['eligible']==0
    assert out['latency_gate'] is None and out['quality_gate']=='UNASSESSED'
    assert summarize(report)['common_Q8_20']['all']['eligible']==0


def test_tokens_from_usage_not_cap_text_or_discarded_attempt():
    report=result_fixture();row=report['results'][0];row['arm']='B2'
    e=dict(type='attempt_end',attempt_id='chosen',arm='B2',case_id=row['case_id'],session_id=row['session_id'],turn=1,
        revision=1,outcome='complete',discard_reason=None,usage=dict(output_tokens=241),stop_reason='end_turn')
    report['attempt_trace']=[e,dict(e,attempt_id='loser',discard_reason='superseded',usage=dict(output_tokens=320))]
    report['request_payloads']=[dict(attempt_id='chosen',max_tokens=320)]
    out=token_report(report);first=out['scored'][0]
    assert first['output_tokens']==241 and first['above_240'] is True
    report['attempt_trace'][0]['usage']={}
    assert token_report(report)['scored'][0]['above_240'] is None
    report['attempt_trace'][0]['usage']={'output_tokens':True}
    assert token_report(report)['scored'][0]['above_240'] is None
    report['attempt_trace'][1]['discard_reason']=None
    assert token_report(report)['scored'][0]['evidence']=='missing_or_ambiguous_or_failed'


def test_q11_b2_overlay_is_pinned_even_when_head_does_not_change():
    plan,_=build_plan(ROOT,study='q11');read=Path.read_bytes
    def changed(p):
        raw=read(p)
        return raw+b' ' if p==ROOT/'server/brain/t581-b2.json' else raw
    with patch.object(Path,'read_bytes',changed):
        with pytest.raises(ValueError,match='changed'):verify_pins(ROOT,plan)


def test_q11_slot_and_parent_restore_keep_condition_owners(tmp_path):
    from .t570_slot import RunSlot
    from .t570_parent import restored_budget
    plan,_=build_plan(ROOT,study='q11');ledger=BudgetLedger(tmp_path/'ledger.db',20000)
    slot=RunSlot(tmp_path/'slot.json',day=ledger.day)
    args=dict(go_ref='fixture',plan_sha256=plan['sha256'],port=18770,
        ledger_day=ledger.day(),clean_before=True,daily_remaining_vnd=20000,max_run_vnd=2500)
    with pytest.raises(ValueError):slot.acquire(**args)
    assert not slot.path.exists()
    try:
        slot.acquire(**args,study='q11')
        assert slot.record['study']=='q11'
    finally:slot.abandon_handle()
    async def seed():
        for a in ('BCH','B2'):
            assert await ledger.reserve(a,1)
            ledger.settle(a,1,'final')
    asyncio.run(seed())
    report=dict(plan=plan,ledger_requests=ledger.cost_snapshot(('BCH','B2'))['requests'],
        budget_state=dict(day=ledger.day(),owners={a:a for a in ('BCH','B2')},
                          shop_baseline='100',shop_delta='2',reason=None))
    budget=restored_budget(None,plan,ledger,report)
    assert budget.arms==('BCH','B2') and budget.run_cap==2500 and budget.arm_cap==1250
    assert budget.totals()[1]=={'BCH':1,'B2':1}
    report['budget_state']['owners']['B2']='B'
    with pytest.raises(ValueError,match='child_owners_invalid'):restored_budget(None,plan,ledger,report)
