import importlib.util
import json
from pathlib import Path
import pytest

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('unblind_run3', HERE / 'unblind_t570_run3.py')
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
BASE = HERE / 't570-run3-20261025'
INPUTS = [(BASE / p).read_bytes() for p in ('unblinded/scores-locked-original.json',
    'unblinded/mapping-revealed-original.json', 'analysis/blind/packet.json')]


@pytest.mark.parametrize('which', range(3))
def test_modified_lock_or_mapping_or_packet_rejected(which):
    raw = INPUTS.copy(); raw[which] += b'\n'
    with pytest.raises(ValueError, match='mismatch'):
        M.unblind(*raw)


def test_frozen_scores_preserved_and_null_not_invented():
    out = M.unblind(*INPUTS)
    originals = {c['case_id']: c for c in json.loads(INPUTS[0])['cases']}
    for c in out['cases']:
        for arm in ('A', 'B'):
            assert c[arm] == originals[c['case_id']][c['blind_labels'][arm]]
    l02 = next(c for c in out['cases'] if c['case_id'] == 'L02')
    assert l02['B']['points'] is None
    assert l02['primary_delta']['A_has_B_loses'] == []
    assert len(l02['primary_delta']['unresolved']) == 2
    assert out['gates']['idea_preservation_fully_verified'] is False
    assert out['primary']['guidance']['A']['passed_cases'] == 18
    assert out['primary']['guidance']['B']['passed_cases'] == 19
    assert out['primary']['limits']['B']['known_points'] == 18
    assert out['primary']['limits']['B']['unassessed_points'] == 2
    assert out['D01_count_only_sensitivity']['guidance']['B']['passed_cases'] == 20
    assert out['D05_strict']['guidance']['A']['passed_cases'] == 17


def test_equal_total_cannot_hide_idea_loss_or_null():
    a = [{'criterion': 'nhãn', 'score': 1}, {'criterion': 'số', 'score': 0}]
    b = [{'criterion': 'nhãn', 'score': 0}, {'criterion': 'số', 'score': 1}]
    d = M.idea_delta(a, b)
    assert d['A_has_B_loses'] == ['nhãn'] and d['A_lacks_B_gains'] == ['số']
    b[0]['score'] = None
    d = M.idea_delta(a, b)
    assert d['A_has_B_loses'] == [] and d['unresolved'] == ['nhãn']
