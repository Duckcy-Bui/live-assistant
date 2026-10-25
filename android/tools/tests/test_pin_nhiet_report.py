"""Log giả T6.2c: tính theo elapsed, không dùng tên/mtime/cadence bù dữ liệu."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from unittest.mock import patch

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'pin_nhiet_report.py'
spec = importlib.util.spec_from_file_location('pin_nhiet_report', SCRIPT)
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def sample(at=0, level=80, **changes):
    row = dict(schema_version=2, elapsed_ms=at, wall_ms=1_800_000_000_000 + at,
               level=level, temperature=312, plugged=0, thermal_status=0)
    row.update(changes)
    return row


def encoded(rows):
    return ('\n'.join(json.dumps(row) for row in rows) + '\n').encode()


def analyze(rows):
    return P.summarize(*P.parse_rows(encoded(rows)))


def test_new_schema_measured_span_and_percentage_points_per_hour():
    rows = [sample(i * 60_000, 80 - i // 10) for i in range(31)]
    report = analyze(rows)
    assert report['schema'] == 'timed'
    assert report['observed_duration_s'] == 1800
    assert report['battery'] == dict(first_pct=80, last_pct=77, drop_pp=3,
                                   drop_pp_per_hour=6.0, unavailable_reasons=[])
    assert report['gaps'] == [] and report['gap_count'] == 0


def test_legacy_duration_rate_and_gaps_stay_unknown_despite_rows_and_file_metadata(tmp_path):
    rows = [dict(level=i, temperature=300, plugged=0, thermal_status=0) for i in (80, 79, 78)]
    path = tmp_path / 'pin-1800000000000-30minutes.jsonl'
    path.write_bytes(encoded(rows)); os.utime(path, (1_800_000_000, 1_800_001_800))
    r = P.analyze_file(path)
    assert r['observed_duration_s'] is None
    assert r['duration_unavailable_reason'] == 'timestamps_not_recorded'
    assert r['battery']['drop_pp_per_hour'] is None
    assert r['gaps'] is None and r['gap_count'] is None
    assert r['temperature_c']['min'] == 30 and r['valid_samples'] == 3


def test_temperature_units_nearest_rank_and_thermal_sample_counts():
    rows = [sample(i * 60_000, temperature=300 + i * 10, thermal_status=i % 3) for i in range(9)]
    rows.append(sample(9 * 60_000, temperature=900, thermal_status=None))
    r = analyze(rows)
    assert r['temperature_c'] == dict(min=30.0, max=90.0, p90=38.0, p90_method='nearest_rank',
                                      valid_samples=10, null_samples=0)
    assert r['thermal_status']['max'] == 2
    assert r['thermal_status']['counts'] == {'0': 3, '1': 3, '2': 3, '3': 0, '4': 0, '5': 0, '6': 0}
    assert r['thermal_status']['null_samples'] == 1


def test_null_sensors_do_not_become_zero_or_fill_from_neighbor():
    r = analyze([sample(0), sample(60_000, level=None, temperature=None, thermal_status=None), sample(120_000)])
    assert r['observed_duration_s'] == 120
    assert r['battery']['drop_pp_per_hour'] is None
    assert r['battery']['unavailable_reasons'] == ['missing_level']
    assert r['temperature_c']['valid_samples'] == 2 and r['temperature_c']['null_samples'] == 1
    empty = analyze([sample(0, level=None, temperature=None, thermal_status=None)])
    assert empty['temperature_c']['min'] is None and empty['temperature_c']['p90'] is None
    assert empty['thermal_status']['max'] is None and empty['thermal_status']['first'] is None


@pytest.mark.parametrize('plugged,reason', [(None, 'power_unknown'), (1, 'power_connected'), (2, 'power_connected'),
                                         (4, 'power_connected'), (8, 'power_connected')])
def test_no_battery_rate_when_any_sample_is_charging_or_unknown(plugged, reason):
    r = analyze([sample(0, 80), sample(60_000, 79, plugged=plugged), sample(120_000, 78)])
    assert r['battery']['drop_pp_per_hour'] is None
    assert reason in r['battery']['unavailable_reasons']


def test_level_increase_in_middle_blocks_rate_even_when_final_level_is_lower():
    r = analyze([sample(0, 80), sample(60_000, 81), sample(120_000, 78)])
    assert r['battery']['drop_pp'] is None
    assert 'level_increased' in r['battery']['unavailable_reasons']


def test_zero_is_a_real_recorded_level_drop_not_missing():
    r = analyze([sample(0, 0), sample(60_000, 0)])
    assert r['battery']['drop_pp_per_hour'] == 0
    assert r['thermal_status']['max'] == 0


@pytest.mark.parametrize('end,code,delta', [(0, 'elapsed_duplicate', 0), (-1, 'elapsed_backwards', -1),
                                        (120_000, 'elapsed_jump', 120_000)])
def test_elapsed_duplicate_backwards_and_jump_break_series(end, code, delta):
    # Gốc 1000 để ca lùi vẫn là timestamp không âm/hợp lệ.
    r = analyze([sample(1000, 80), sample(1000 + end, 79)])
    assert r['observed_duration_s'] is None and r['battery']['drop_pp_per_hour'] is None
    assert r['gaps'] == [dict(line=2, code=code, delta_ms=delta)]


def test_missing_sample_gap_has_observed_delta_but_no_inferred_missing_count():
    r = analyze([sample(0), sample(60_000), sample(240_000), sample(300_000)])
    assert r['gap_count'] == 1
    assert r['gaps'] == [dict(line=3, code='elapsed_jump', delta_ms=180_000)]
    assert r['observed_duration_s'] is None
    assert 'missing_samples' not in r


def test_wall_clock_rollback_only_displays_no_change_to_elapsed_duration():
    r = analyze([sample(0, 80, wall_ms=100_000), sample(60_000, 79, wall_ms=1)])
    assert r['observed_duration_s'] == 60 and r['battery']['drop_pp_per_hour'] == 60
    assert r['wall_clock_backwards'] == [dict(line=2, delta_ms=-99_999)]
    assert r['wall_ms_first'] == 100_000 and r['wall_ms_last'] == 1


def test_large_int64_elapsed_is_subtracted_exactly_before_float_conversion():
    at = 2**63 - 1 - 60_000
    r = analyze([sample(at, 80, wall_ms=1), sample(at + 60_000, 79, wall_ms=1)])
    assert r['observed_duration_s'] == 60


def test_mixed_schema_does_not_join_across_legacy_row():
    old = dict(level=80, temperature=300, plugged=0, thermal_status=0)
    r = analyze([sample(0), old, sample(120_000)])
    assert r['schema'] == 'mixed' and r['observed_duration_s'] is None
    assert r['gaps'] == [dict(line=2, code='missing_elapsed', delta_ms=None)]


@pytest.mark.parametrize('raw', [b'{bad', b'\xff', b'[]', b'null', b'', b'{"secret":"PRIVATE_SENTINEL"}',
                                  b'{"level":NaN}', b'{"level":1,"level":2}', b'[' * 2000])
def test_corrupt_line_is_reported_without_echoing_payload_or_bridging(raw):
    data = encoded([sample(0)]) + raw + b'\n' + encoded([sample(120_000)])
    r = P.summarize(*P.parse_rows(data))
    assert r['invalid_rows'] == 1 and r['valid_samples'] == 2
    assert r['issues'][0]['line'] == 2
    assert r['observed_duration_s'] is None
    assert 'PRIVATE_SENTINEL' not in json.dumps(r)


@pytest.mark.parametrize('field,value', [('level', True), ('level', 101), ('temperature', 'private'),
                                       ('thermal_status', 7), ('plugged', -1), ('elapsed_ms', None),
                                       ('elapsed_ms', 1.0), ('wall_ms', -1), ('wall_ms', None)])
def test_invalid_field_stays_null_with_fixed_code(field, value):
    r = analyze([sample(0, **{field: value})])
    assert dict(line=1, code='invalid_field', field=field) in r['issues']
    assert value != 'private' or 'private' not in json.dumps(r)


@pytest.mark.parametrize('change', [{'schema_version': 1}, {'schema_version': True}, {'other': 'private'}])
def test_new_schema_requires_explicit_version2_exact_keys(change):
    r = analyze([sample(**change)])
    assert r['invalid_rows'] == 1


def test_empty_file_and_single_sample_are_not_zero_duration():
    for data in (b'', encoded([sample(0)])):
        r = P.summarize(*P.parse_rows(data))
        assert r['observed_duration_s'] is None and r['battery']['drop_pp_per_hour'] is None


def test_files_remain_separate_and_no_duration_is_added_between_runs(tmp_path):
    a, b = tmp_path / 'a.jsonl', tmp_path / 'b.jsonl'
    a.write_bytes(encoded([sample(0), sample(60_000)])); b.write_bytes(encoded([sample(0), sample(60_000)]))
    r = P.report_files([a, b])
    assert [f['observed_duration_s'] for f in r['files']] == [60, 60]
    assert 'observed_duration_s' not in r and not r['has_issues']


def test_unsafe_inputs_reject_fifo_directory_symlink_and_close_fd(tmp_path):
    fifo, sym = tmp_path / 'pipe', tmp_path / 'sym'
    os.mkfifo(fifo); sym.symlink_to(fifo)
    seen = []
    real_open, real_close = os.open, os.close
    def opening(path, flags, *args, **kwargs):
        if path == 'pipe':
            assert flags & os.O_NONBLOCK  # Fail trước open nếu regression, không treo suite.
        fd = real_open(path, flags, *args, **kwargs)
        seen.append((fd, flags))
        return fd
    with patch.object(P.os, 'open', side_effect=opening), patch.object(P.os, 'close', wraps=real_close) as closed:
        for path in (fifo, tmp_path, sym):
            r = P.report_files([path]); assert r['has_issues']
            assert r['files'][0]['error'] == 'input_unreadable_or_unsafe'
        assert seen and all(any(c.args[0] == fd for c in closed.call_args_list) for fd, _ in seen)
        assert any(flags & os.O_NONBLOCK for _, flags in seen)


def test_cli_output_is_new_private_json_and_never_overwrites(tmp_path):
    source, out = tmp_path / 'input.jsonl', tmp_path / 'report.json'
    data = encoded([sample(0, 80), sample(60_000, 79)]); source.write_bytes(data)
    cmd = [sys.executable, str(SCRIPT), str(source), '--output', str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    assert r.returncode == 0 and stat.S_IMODE(out.stat().st_mode) == 0o600
    original = out.read_bytes(); assert json.loads(original)['files'][0]['battery']['drop_pp_per_hour'] == 60
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    assert r.returncode == 2 and out.read_bytes() == original and source.read_bytes() == data


def test_cli_corrupt_file_prints_sanitized_report_and_nonzero(tmp_path):
    source = tmp_path / 'input.jsonl'; source.write_text('PRIVATE_SENTINEL\n')
    r = subprocess.run([sys.executable, str(SCRIPT), str(source)], capture_output=True, text=True, timeout=10)
    assert r.returncode == 2 and json.loads(r.stdout)['has_issues']
    assert 'PRIVATE_SENTINEL' not in r.stdout + r.stderr
