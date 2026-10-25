import copy
import gzip
import json
from pathlib import Path
from statistics import median
import pytest
from server.brain.reviews import analyze_q11_run5 as M

HERE=Path(__file__).parent
RAW=gzip.decompress((HERE/'q11-run5-20261025/result.json.gz').read_bytes())
OLD=gzip.decompress((HERE/'q8-20261025/result.json.gz').read_bytes())
R=json.loads(RAW);Q8=json.loads(OLD)


def test_pinned_raw_cohorts_and_independent_quantiles():
    assert M.sha(RAW)=='8599ab5847ef1f73a18aa0796bd59e210ddeea699cb094ea90b43df202fe9547'
    a,_=M.analyze(R,Q8)
    g=a['groups']['common_Q8_20']['both_DONE']['all']
    assert g['n']==20 and a['groups']['C04_separate']['both_DONE']['all']['case_ids']==['C04']
    values={}
    for arm in M.ARMS:
        values[arm]={r['case_id']:r['timing']['tts_first_byte_ms']-r['timing']['turn_final_ms']
                     for r in R['results'] if r['arm']==arm and r['case_id']!='C04'}
        assert g[arm]['final_to_tts_ms']['p50']==median(values[arm].values())
        assert g[arm]['final_to_tts_ms']['p90']==sorted(values[arm].values())[17]
        assert g[arm]['tts_proxy_le_3500']['passed']==sum(v<=3500 for v in values[arm].values())
    assert g['B2_minus_BCH']['final_to_tts_ms']['p50']==median(values['B2'][c]-v for c,v in values['BCH'].items())
    assert {p['case_id'] for p in a['pairs'] if p['confounds']}=={'C05','L02','L03'}
    assert a['groups']['common_Q8_20']['matched_provenance']['all']['n']==17
    assert max(abs(p['metrics'][arm]['clock_join_residual_ms']) for p in a['pairs'] for arm in M.ARMS)<.3


def test_phase_body_header_independent_and_no_prelude_in_latency():
    a,_=M.analyze(R,Q8)
    assert len(a['requests'])==50 and sum(x['scored'] for x in a['requests'])==42
    for e in a['requests']:
        phases=[p for p in R['attempt_trace'] if p['type']=='attempt_transport_phase' and p['attempt_id']==e['attempt_id'] and p['phase_state']=='complete']
        times={p['phase']:p['elapsed_ms'] for p in phases}
        assert e['phases']['body_sent_to_headers_complete_ms']==times['response_headers']-times['request_body']
    assert all(a['usage'][arm]['scored_21']['requests']==21 for arm in M.ARMS)
    assert a['usage']['B2']['all_payloads']['output_gt_240']==[]
    assert a['usage']['B2']['all_payloads']['max_output_tokens']==178
    assert a['usage']['B2']['all_payloads']['stop_reasons']=={'end_turn':25}


@pytest.mark.parametrize('failure',['missing','duplicate','failed','order'])
def test_corrupt_phase_does_not_become_zero_or_get_hidden(failure):
    r=copy.deepcopy(R)
    e=next(e for e in r['attempt_trace'] if e['type']=='attempt_transport_phase')
    if failure=='missing':r['attempt_trace'].remove(e)
    elif failure=='duplicate':r['attempt_trace'].append(copy.deepcopy(e))
    elif failure=='failed':e['phase_state']='failed'
    else:e['elapsed_ms']=999999
    with pytest.raises(ValueError,match='phase_'):M.analyze(r,Q8)


def test_failed_pair_excluded_without_changing_planned_cohort():
    r=copy.deepcopy(R);r['results'][0]['status']='FAILED'
    a,_=M.analyze(r,Q8)
    assert len(a['pairs'])==21
    assert a['groups']['common_Q8_20']['both_DONE']['all']['n']==19
    assert a['pairs'][0]['excluded']=='FAILED_or_UNRUN'


def test_missing_arm_or_duplicate_rejected():
    r=copy.deepcopy(R);r['results'].pop()
    with pytest.raises(ValueError,match='missing_case_arm'):M.analyze(r,Q8)
    r=copy.deepcopy(R);r['results'].append(r['results'][0])
    with pytest.raises(ValueError,match='duplicate_case_arm'):M.analyze(r,Q8)


def test_historical_matching_case_not_schedule_position():
    a,_=M.analyze(R,Q8)
    q=copy.deepcopy(Q8);q['results'].reverse();q['attempt_trace'].reverse()
    b,_=M.analyze(R,q)
    assert a==b
    assert a['historical_Q8_BCH']['groups']['all_DONE']['n']==20
    assert a['historical_Q8_BCH']['groups']['matched_provenance']['n']==17


def test_rebuild_outputs_match(tmp_path):
    M.export(RAW,OLD,tmp_path)
    # JSON/CSV are fully reproducible, no current clock or random state.
    for name in ('latency-phases-cost.json','latency.csv'):
        assert (tmp_path/name).read_bytes()==(HERE/'q11-run5-20261025/analysis'/name).read_bytes()
