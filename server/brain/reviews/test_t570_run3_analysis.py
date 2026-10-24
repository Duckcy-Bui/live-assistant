"""CPU-only controls for post-run joins, exclusions and blind export."""
import copy
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('run3_analysis', HERE / 'analyze_t570_run3.py')
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
RAW = gzip.decompress((HERE / 't570-run3-20261025/result.json.gz').read_bytes())
REPORT = json.loads(RAW)
ROOT = HERE.parents[2]


def test_raw_source_and_paired_exclusions():
    assert hashlib.sha256(RAW).hexdigest() == '59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361'
    out, _ = M.analyze(REPORT)
    assert [p['case_id'] for p in out['pairs'] if p['excluded']] == ['N05', 'L02']
    assert {p['case_id'] for p in out['pairs'] if p['confounds']} == {'L03', 'G05', 'C05'}
    assert out['groups']['both_DONE']['all/all']['used_pairs'] == 28
    assert out['groups']['matched_provenance']['all/all']['used_pairs'] == 25
    assert out['groups']['both_DONE']['all/key']['used_pairs'] == 19
    # Independently calculate pair7, not a difference between group medians.
    a, b = [next(r for r in REPORT['results'] if r['pair'] == 7 and r['arm'] == arm)['timing']
            for arm in ('A', 'B')]
    delta = (b['first_sentence_ready_ms'] - b['llm_first_text_ms']) - (a['first_sentence_ready_ms'] - a['llm_first_text_ms'])
    assert next(p for p in out['pairs'] if p['pair'] == 7)['metrics']['B_minus_A']['text_to_segment_ms'] == delta


def test_missing_arm_or_ready_does_not_become_zero():
    d = copy.deepcopy(REPORT)
    d['results'][0]['timing'].pop('first_sentence_ready_ms')
    with pytest.raises(ValueError, match='non_unique_first_segment'):
        M.analyze(d)


def test_different_winner_turn_rejected():
    d = copy.deepcopy(REPORT)
    row = d['results'][0]
    event = next(e for e in d['attempt_trace'] if e['type'] == 'attempt_selected'
                 and e['session_id'] == row['session_id'])
    event['turn'] += 1
    with pytest.raises(ValueError, match='winner_provenance_mismatch'):
        M.analyze(d)


def test_duplicate_ready_segment_rejected():
    d = copy.deepcopy(REPORT)
    event = next(e for e in d['telemetry'][0]['events'] if e['ev'] == 'segment')
    d['telemetry'][0]['events'].append(copy.deepcopy(event))
    with pytest.raises(ValueError, match='non_unique_first_segment'):
        M.analyze(d)


def test_quantile_and_negative_speculative_time():
    assert M.dist(list(range(1, 11))) == {'n': 10, 'p50': 5.5, 'p90': 9, 'max': 10}
    out, _ = M.analyze(REPORT)
    g01 = next(p for p in out['pairs'] if p['case_id'] == 'G01')
    assert g01['metrics']['A']['final_to_first_text_ms'] < 0
    assert g01['metrics']['A']['final_to_tts_ms'] >= 0


def test_blind_no_arm_timing_price_or_order_and_original_text(tmp_path):
    out, private = tmp_path / 'out', tmp_path / 'mapping.json'
    _, packet = M.export(RAW, ROOT, out, private)
    secret = json.loads(private.read_bytes())
    original = {(r['pair'], r['arm']): r for r in REPORT['results']}
    forbidden = {'arm', 'order', 'timing', 'stream_id', 'system_sha256', 'prompt_sha256',
                 'cost', 'vnd', 'at_ms', 't_ms', 't_mono_ns', 'started_at', 'finished_at'}
    def check(value):
        if isinstance(value, dict):
            assert not forbidden.intersection(value)
            for child in value.values(): check(child)
        elif isinstance(value, list):
            for child in value: check(child)
    check(packet)
    assert len(packet['cases']) == 30
    for p in packet['cases']:
        for label in ('P', 'Q'):
            arm = secret['pairs'][str(p['pair'])][label]
            assert p[label]['answer'] == original[(p['pair'], arm)].get('answer')
            assert all(x is None for x in p[label]['grades'].values())
    # Re-export must preserve mapping and every public byte, not silently reshuffle.
    before = (out / 'blind/packet.json').read_bytes()
    M.export(RAW, ROOT, out, private)
    assert before == (out / 'blind/packet.json').read_bytes()
    assert private.stat().st_mode & 0o777 == 0o600
    assert not (out / 'mapping.json').exists()
    secret['report_sha256'] = '0' * 64
    private.write_bytes(M.encoded(secret))
    with pytest.raises(ValueError, match='mapping_source_mismatch'):
        M.export(RAW, ROOT, out, private)
