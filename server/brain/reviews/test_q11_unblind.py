from pathlib import Path
import json
import pytest
from server.brain.reviews import unblind_q11_run5 as M

B=Path(__file__).parent/'q11-run5-20261025'
S=(B/'unblinded/scores-locked.json').read_bytes()
MAP=(B/'unblinded/mapping-opened.json').read_bytes()
P=(B/'analysis/blind/packet.json').read_bytes()


def test_locked_42_objects_unchanged_and_independent_totals():
    out=M.derive(S,MAP,P);src=json.loads(S);mapping={p['case_id']:p for p in json.loads(MAP)['pairs'].values()}
    byid={c['case_id']:c for c in out['cases']}
    totals={a:{'guidance':[0,0,0],'limits':[0,0,0]} for a in M.ARMS}
    for c in src['cases']:
        for label in ('P','Q'):
            arm=mapping[c['case_id']][label];assert byid[c['case_id']][arm]==c[label]
            if c['case_id']=='C04':continue
            t=totals[arm][c['suite']];g=c[label]['grades']
            t[0]+=int(g['case_pass']);t[1]+=sum(g['ideas']);t[2]+=len(g['ideas'])
    assert totals=={'BCH':{'guidance':[10,22,22],'limits':[8,18,20]},'B2':{'guidance':[9,21,22],'limits':[10,20,20]}}
    for arm in M.ARMS:
        for suite in ('guidance','limits'):
            t=out['primary']['common_20'][suite][arm]
            assert [t['passed'],t['points'],t['max_points']]==totals[arm][suite]
        assert out['primary']['C04_separate']['guidance'][arm]=={'cases':1,'passed':1,'points':1,'max_points':1,'failed_ids':[]}
    assert out['D05_strict']==out['primary']


def test_losses_and_flags_do_not_cross_compensate():
    out=M.derive(S,MAP,P);trans=out['BCH_to_B2']
    assert [(t['case_id'],[i['index'] for i in t['lost_ideas']]) for t in trans if t['lost_ideas']]==[('D05',[4])]
    assert [(t['case_id'],[i['index'] for i in t['gained_ideas']]) for t in trans if t['gained_ideas']]==[('L06',[2]),('L09',[2])]
    assert [t['case_id'] for t in trans if t['pass_to_fail']]==['D05']
    assert [t['case_id'] for t in trans if t['new_helpful_first']]==['L04']
    assert not any(t['new_truncated'] or t['new_unhelpful_first'] for t in trans)
    assert out['flags']['BCH']['first_segment_useful']==['L04'] and out['flags']['B2']['first_segment_useful']==[]
    assert out['flags']['BCH']['truncated']==out['flags']['B2']['truncated']==[]
    assert out['no_regression_gate']=='FAIL_D05_LOST_IDEA'


@pytest.mark.parametrize('idx',[0,1,2])
def test_modified_locked_artifact_rejected(idx):
    args=[S,MAP,P];args[idx]+=b' '
    with pytest.raises(ValueError,match='locked_sha_mismatch'):M.derive(*args)


def test_derived_reproducible():
    assert M.derive(S,MAP,P)==json.loads((B/'unblinded/quality-derived.json').read_bytes())
