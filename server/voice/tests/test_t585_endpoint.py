import pytest

from server.voice.config import VoiceConfig
from server.voice.spike.t585_endpoint import build, dist, extract, replay


def phase(row, kind):
    return next((e['after_voice_ms'] for e in row['events_after_voice'] if e['kind'] == kind), None)


def test_default_endpoint_and_hint_are_not_700_or_enabled():
    c = VoiceConfig()
    assert c.end_of_turn_silence_ms == 5000 and c.vad.stt_hint_ms == 0


def test_actual_vad_quantization_and_hint():
    r = replay()
    assert phase(r, 'speech_pause') == 480
    assert phase(r, 'speech_settle') == 704
    assert phase(r, 'speech_end') == 5024
    assert phase(r, 'speech_hint') is None
    assert phase(replay(hint=250), 'speech_hint') == 256


def test_settle_700_to_500_does_not_commit_earlier():
    a, b = replay(), replay(settle=500)
    assert phase(a, 'speech_settle') - phase(b, 'speech_settle') == 192
    assert phase(a, 'speech_end') == phase(b, 'speech_end') == 5024


def test_brain_config_currently_rejects_settle_below_700():
    from pathlib import Path
    import tomllib
    from server.brain.config import ConfigError, parse_config
    path = Path(__file__).resolve().parents[3] / 'config/config.toml'
    data = tomllib.loads(path.read_text())
    data['brain']['policy']['settle_ms'] = 500
    with pytest.raises(ConfigError, match='settle_ms phải >=700'):
        parse_config(data, path)


def test_short_endpoint_splits_scripted_pause_and_preempts_settle():
    assert not replay(endpoint=5000, gap=640)['ended_before_continuation']
    assert not replay(endpoint=700, gap=640)['ended_before_continuation']
    assert replay(endpoint=500, gap=640)['ended_before_continuation']
    assert replay(endpoint=700, gap=704)['ended_before_continuation']
    assert phase(replay(endpoint=500), 'speech_settle') is None


def test_failed_or_unrun_stays_excluded_and_nonfinite_rejected():
    base = {'case_id': 'W01', 'arm': 'A', 'mode': 'key'}
    rows, excluded = extract({'results': [{**base, 'status': 'FAILED'}, {**base, 'status': 'UNRUN'}]}, 'fake')
    assert rows == [] and len(excluded) == 2
    with pytest.raises(ValueError, match='timing_missing'):
        extract({'results': [{**base, 'status': 'DONE', 'timing': {}}]}, 'fake')


def test_total_quantile_is_computed_per_row_not_sum_of_medians():
    # median([0,0,100]) + median([100,0,0]) =0; median des sommes=100.
    rows = []
    for pre, post in [(0, 100), (0, 0), (100, 0)]:
        rows.append({'case_id': 'W01', 'arm': 'A', 'mode': 'key', 'status': 'DONE',
                     'timing': {'speech_end_ms': 1000, 'turn_final_ms': 1000 + pre,
                                'tts_first_byte_ms': 1000 + pre + post, 'tts_api_first_byte_ms': 1000}})
    safe, _ = extract({'results': rows}, 'fake')
    assert dist([r['speech_end_to_tts_ms'] for r in safe])['p50'] == 100
    assert dist([r['pre_final_ms'] for r in safe])['p50'] + dist([r['post_final_ms'] for r in safe])['p50'] == 0
    assert not any(k in str(safe) for k in ('question', 'answer', 'text'))


def test_pinned_fixtures_counts_configs_and_no_private_fields():
    from pathlib import Path
    r = build(Path(__file__).resolve().parents[3])
    assert len(r['rows']) == 118 and len(r['excluded']) == 2
    assert {k: (v['endpoint_ms'], v['settle_ms'], v['base_hint_ms']) for k, v in r['sources'].items()} == {
        'q8': (5000, 700, 0), 'run3': (5000, 700, 0)}
    assert r['sources']['q8']['study_condition_hint_ms'] == {'B': 0, 'BC': 0, 'BCH': 250}
    assert r['groups']['q8/B/key']['pre_final_ms']['n'] == 20
    assert r['groups']['run3/A/silence']['pre_final_ms']['n'] == 9
    assert r['groups']['run3/B/silence']['pre_final_ms']['n'] == 10
    assert all(r['groups'][k]['backend_ready_by_ms']['3000'] == 0 for k in ('run3/A/silence', 'run3/B/silence'))
    assert not any(k in r['rows'][0] for k in ('text', 'question', 'answer', 'stt'))
