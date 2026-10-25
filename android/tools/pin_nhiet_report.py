"""Đọc bản sao JSONL T6.2c trên PC; không adb, không sửa log hoặc suy thời gian."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import stat

METRICS = {'level', 'temperature', 'plugged', 'thermal_status'}
TIMES = {'elapsed_ms', 'wall_ms'}
DEFAULT_MAX_GAP_MS = 90_000  # Nhịp app 60 s; quá 90 s tách chuỗi, không bù mẫu.
MAX_FILE_BYTES = 1_048_576


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate_key')
        result[key] = value
    return result


def _constant(_value):
    raise ValueError('nonfinite_json')


def _number(value, low, high):
    return value is None or type(value) is int and low <= value <= high


def parse_rows(data):
    """Giữ vị trí dòng hỏng bằng None, tuyệt đối không nối hai mẫu qua dòng đó."""
    rows, issues = [], []
    for line, raw in enumerate(data.splitlines(), 1):
        try:
            row = json.loads(raw.decode('utf-8'), object_pairs_hook=_object, parse_constant=_constant)
        except (ValueError, UnicodeError, RecursionError):
            rows.append(None)
            issues.append({'line': line, 'code': 'invalid_json'})
            continue
        if (not isinstance(row, dict) or set(row) not in (METRICS, METRICS | TIMES | {'schema_version'})
                or ('schema_version' in row and (type(row['schema_version']) is not int or row['schema_version'] != 2))):
            rows.append(None)
            issues.append({'line': line, 'code': 'invalid_schema'})
            continue
        row = dict(row)
        bounds = {'level': (0, 100), 'temperature': (-2**31, 2**31 - 1),
                  'plugged': (0, 15), 'thermal_status': (0, 6),
                  'elapsed_ms': (0, 2**63 - 1), 'wall_ms': (0, 2**63 - 1)}
        for name in row.keys() & bounds.keys():
            if not _number(row[name], *bounds[name]) or (name in TIMES and row[name] is None):
                row[name] = None
                issues.append({'line': line, 'code': 'invalid_field', 'field': name})
        rows.append(row)
    return rows, issues


def summarize(rows, issues, *, max_gap_ms=DEFAULT_MAX_GAP_MS):
    if type(max_gap_ms) is not int or max_gap_ms < 60_000:
        raise ValueError('max_gap_must_be_at_least_60000')
    valid = [row for row in rows if row is not None]
    timed = sum('elapsed_ms' in row for row in valid)
    schema = ('timed' if timed == len(valid) else 'mixed') if timed else 'legacy' if valid else None
    gaps = [] if timed else None
    wall_backwards = []
    if gaps is not None:
        for i, row in enumerate(rows):
            if row is None or row.get('elapsed_ms') is None:
                gaps.append({'line': i + 1, 'code': 'missing_elapsed', 'delta_ms': None})
                continue
            before = rows[i - 1] if i else None
            if before is None or before.get('elapsed_ms') is None:
                continue
            delta = row['elapsed_ms'] - before['elapsed_ms']
            code = 'elapsed_backwards' if delta < 0 else 'elapsed_duplicate' if delta == 0 else (
                'elapsed_jump' if delta > max_gap_ms else None)
            if code:
                gaps.append({'line': i + 1, 'code': code, 'delta_ms': delta})
    for i in range(1, len(rows)):
        left, right = rows[i - 1], rows[i]
        if left is not None and right is not None and left.get('wall_ms') is not None and right.get('wall_ms') is not None:
            if right['wall_ms'] < left['wall_ms']:
                wall_backwards.append({'line': i + 1, 'delta_ms': right['wall_ms'] - left['wall_ms']})
    duration_ms, duration_reason = None, None
    if not valid:
        duration_reason = 'no_samples'
    elif not timed:
        duration_reason = 'timestamps_not_recorded'
    elif len(rows) < 2:
        duration_reason = 'insufficient_samples'
    elif gaps:
        duration_reason = 'elapsed_series_invalid'
    else:
        duration_ms = rows[-1]['elapsed_ms'] - rows[0]['elapsed_ms']
    first = rows[0] if rows and rows[0] is not None else {}
    last = rows[-1] if rows and rows[-1] is not None else {}
    rate_reasons = []
    if duration_ms is None:
        rate_reasons.append('duration_unavailable')
    if any(row is None for row in rows):
        rate_reasons.append('invalid_rows')
    if not valid or any(row['level'] is None for row in valid):
        rate_reasons.append('missing_level')
    if not valid or any(row['plugged'] is None for row in valid):
        rate_reasons.append('power_unknown')
    if any(row['plugged'] not in (0, None) for row in valid):
        rate_reasons.append('power_connected')
    if any(left['level'] is not None and right['level'] is not None and right['level'] > left['level']
           for left, right in zip(valid, valid[1:])):
        rate_reasons.append('level_increased')
    drop = first['level'] - last['level'] if not rate_reasons else None
    temperatures = sorted(row['temperature'] / 10 for row in valid if row['temperature'] is not None)
    thermal = [row['thermal_status'] for row in valid if row['thermal_status'] is not None]
    counts = Counter(row['thermal_status'] for row in valid)
    return {
        'schema': schema, 'lines': len(rows), 'valid_samples': len(valid),
        'invalid_rows': len(rows) - len(valid), 'issues': issues,
        'observed_duration_s': duration_ms / 1000 if duration_ms is not None else None,
        'duration_unavailable_reason': duration_reason,
        'elapsed_ms_first': first.get('elapsed_ms'), 'elapsed_ms_last': last.get('elapsed_ms'),
        'wall_ms_first': first.get('wall_ms'), 'wall_ms_last': last.get('wall_ms'),
        'wall_clock_backwards': wall_backwards,
        'gaps': gaps, 'gap_count': len(gaps) if gaps is not None else None,
        'max_gap_ms': max_gap_ms,
        'battery': {
            'first_pct': first.get('level'), 'last_pct': last.get('level'), 'drop_pp': drop,
            'drop_pp_per_hour': round(drop * 3_600_000 / duration_ms, 6) if drop is not None else None,
            'unavailable_reasons': rate_reasons,
        },
        'temperature_c': {
            'min': temperatures[0] if temperatures else None,
            'max': temperatures[-1] if temperatures else None,
            'p90': temperatures[math.ceil(.9 * len(temperatures)) - 1] if temperatures else None,
            'p90_method': 'nearest_rank', 'valid_samples': len(temperatures),
            'null_samples': len(valid) - len(temperatures),
        },
        'thermal_status': {
            'first': first.get('thermal_status'), 'last': last.get('thermal_status'),
            'max': max(thermal) if thermal else None,
            'counts': {str(i): counts[i] for i in range(7)}, 'null_samples': counts[None],
        },
    }


def _open_path(path, flags):
    """Không đi qua symlink ở cả thư mục cha; FIFO mở nonblocking trước fstat."""
    if '..' in Path(path).parts:
        raise ValueError('parent_path_not_allowed')
    path = Path(os.path.abspath(path))
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        return os.open(path.name, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=fd)
    finally:
        os.close(fd)


def analyze_file(path, *, max_gap_ms=DEFAULT_MAX_GAP_MS):
    fd = _open_path(path, os.O_RDONLY)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE_BYTES:
            raise ValueError('input_not_regular_or_too_large')
        with os.fdopen(fd, 'rb') as stream:
            fd = None
            data = stream.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError('input_too_large')
    finally:
        if fd is not None:
            os.close(fd)
    rows, issues = parse_rows(data)
    report = summarize(rows, issues, max_gap_ms=max_gap_ms)
    report['sha256'] = hashlib.sha256(data).hexdigest()
    return report


def report_files(paths, *, max_gap_ms=DEFAULT_MAX_GAP_MS):
    files = []
    for path in paths:
        try:
            item = analyze_file(path, max_gap_ms=max_gap_ms)
        except (OSError, ValueError):
            item = {'error': 'input_unreadable_or_unsafe'}
        # Chỉ thứ tự input, không in path hoặc nội dung dòng hỏng.
        files.append({'input_index': len(files) + 1, **item})
    return {'schema_version': 1, 'files': files,
            'has_issues': any(row.get('error') or row.get('issues') or row.get('gaps') for row in files)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path, help='Bản sao JSONL đã lấy về PC; có thể dùng glob của shell')
    parser.add_argument('--max-gap-ms', type=int, default=DEFAULT_MAX_GAP_MS)
    parser.add_argument('--output', type=Path, help='File JSON mới, 0600, không ghi đè; mặc định stdout')
    args = parser.parse_args(argv)
    if args.max_gap_ms < 60_000:
        parser.error('--max-gap-ms phải >= 60000')
    report = report_files(args.files, max_gap_ms=args.max_gap_ms)
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.output is not None:
        try:
            fd = _open_path(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                stream.write(data)
        except (OSError, ValueError):
            parser.exit(2, 'output_unavailable_or_exists\n')
    else:
        print(data, end='')
    return 2 if report['has_issues'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
