"""T6.2b: chỉ đọc dumpsys battery/thermalservice, không lưu dump/serial/sensor name.

Mặc định chỉ in kế hoạch. --collect + serial do lead ghim mới đọc máy;
thư mục kết quả phải mới, file600/folder700. Không đổi trạng thái sạc/máy.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import time


class CollectorError(ValueError):
    pass


def value(text, key, pattern):
    """Thiếu/trùng/sai giữ null; không in hoặc giữ giá trị tự do."""
    values = re.findall(r'^[ \t]*' + re.escape(key) + r':[ \t]*(.*?)[ \t\r]*$', text or '', re.M)
    if len(values) != 1 or not re.fullmatch(pattern, values[0]):
        return None
    return values[0]


def battery(text):
    level = value(text, 'level', r'\d+')
    scale = value(text, 'scale', r'\d+')
    temperature = value(text, 'temperature', r'-?\d+')
    status = value(text, 'status', r'[1-5]')
    present = value(text, 'present', r'true|false')
    pct = None
    if level is not None and scale is not None and 0 < int(scale) <= 10000 and 0 <= int(level) <= int(scale):
        pct = 100 * int(level) / int(scale)
    temp = int(temperature) / 10 if temperature is not None and -1000 <= int(temperature) <= 2000 else None
    power = [value(text, k + ' powered', r'true|false') for k in ('AC', 'USB', 'Wireless')]
    dock = value(text, 'Dock powered', r'true|false')
    dock_valid = dock is not None or not re.search(r'^\s*Dock powered:', text or '', re.M)
    powered = True if 'true' in power or dock == 'true' else False if all(p == 'false' for p in power) and dock_valid else None
    charging = True if powered is True or status in ('2', '5') else False if powered is False and status in ('3', '4') else None
    if present == 'false':
        pct, temp, charging = None, None, None
    stopped = bool(re.search(r'UPDATES STOPPED|mUpdatesStopped\s*=\s*true', text or ''))
    if stopped:
        pct, temp, charging, status = None, None, None, None
    return {'battery_pct': pct, 'battery_temperature_c': temp,
            'charging_or_powered': charging, 'battery_status': int(status) if status else None,
            'battery_updates_stopped': stopped}


def thermal(text):
    raw = value(text, 'Thermal Status', r'[0-6]')
    return int(raw) if raw is not None else None


def query(adb, serial, service, timeout):
    if service not in ('battery', 'thermalservice'):
        raise CollectorError('service_not_allowed')
    # argv cố định, không shell=True, không devices/logcat/meminfo/settings/app/ảnh/tệp.
    try:
        r = subprocess.run([adb, '-s', serial, 'shell', 'dumpsys', service],
                           capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return None, service + '_timeout'
    except OSError:
        return None, service + '_unavailable'
    return (r.stdout, None) if r.returncode == 0 else (None, service + '_failed')


def summary(rows, duration, interrupted):
    valid = [r for r in rows if not r.get('skipped')]
    span = valid[-1]['sample_start_s'] - valid[0]['sample_start_s'] if len(valid) > 1 else 0
    complete = bool(not interrupted and duration > 0 and span >= duration)
    temperatures = [r['battery_temperature_c'] for r in valid if r['battery_temperature_c'] is not None]
    levels = [r['battery_pct'] for r in valid if r['battery_pct'] is not None]
    thermal_levels = [r['thermal_status'] for r in valid if r['thermal_status'] is not None]
    reason = None
    if not complete: reason = 'incomplete_duration'
    elif any(r.get('skipped') for r in rows): reason = 'schedule_missed'
    elif any(r['charging_or_powered'] is True for r in valid): reason = 'charging_or_powered'
    elif any(r['charging_or_powered'] is None for r in valid): reason = 'unknown_power'
    elif len(levels) != len(valid): reason = 'missing_level'
    elif levels[-1] > levels[0]: reason = 'level_increased'
    else: reason = 'drain_measurement_deferred'
    return {'schema_version': 1, 'duration_requested_s': duration, 'observed_span_s': span,
            'complete_duration': complete, 'interrupted': interrupted, 'scheduled_samples': len(rows),
            'measurements_complete': complete and all(not r['issues'] for r in rows),
            'observed_samples': len(valid), 'samples_with_issues': sum(bool(r['issues']) for r in rows),
            'battery_first_pct': valid[0]['battery_pct'] if valid else None,
            'battery_last_pct': valid[-1]['battery_pct'] if valid else None,
            # T6.2b là quan sát qua cáp; hao pin thật khi rút cáp để việc sau.
            'battery_drop_pp': None,
            'battery_drop_unavailable_reason': reason,
            'battery_temperature_max_c': max(temperatures) if temperatures else None,
            'battery_temperature_valid_samples': len(temperatures),
            'thermal_status_max': max(thermal_levels) if thermal_levels else None,
            'thermal_status_valid_samples': len(thermal_levels)}


def new_directory(path):
    """Không đi qua symlink/..; không sửa/xoá thư mục có sẵn của người khác."""
    path = Path(path)
    if not path.is_absolute() or '..' in path.parts or len(path.parts) < 2:
        raise CollectorError('output_unsafe')
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for component in path.parts[1:-1]:
            nxt = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd); fd = nxt
        os.mkdir(path.name, 0o700, dir_fd=fd)
        child = os.open(path.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        if stat.S_IMODE(os.fstat(child).st_mode) != 0o700:
            os.close(child)
            raise CollectorError('output_permissions')
        return child
    finally:
        os.close(fd)


def existing_directory(path):
    path = Path(path)
    if not path.is_absolute() or '..' in path.parts:
        raise CollectorError('output_unsafe')
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for component in path.parts[1:]:
            nxt = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd); fd = nxt
        if stat.S_IMODE(os.fstat(fd).st_mode) != 0o700:
            raise CollectorError('output_permissions')
        return fd
    except BaseException:
        os.close(fd)
        raise


def private_file(directory_fd, name, flags=os.O_RDONLY):
    # FIFO phải mở nonblocking TRƯỚC fstat, kể cả đường --mark đọc run.json.
    fd = os.open(name, flags | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory_fd)
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.getuid()
                or stat.S_IMODE(st.st_mode) != 0o600 or st.st_size > 65536):
            raise CollectorError('file_unsafe')
    except BaseException:
        os.close(fd)
        raise
    return fd


def marker_rows(directory_fd):
    with os.fdopen(private_file(directory_fd, 'activity.jsonl')) as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        rows = [json.loads(s) for s in f if s.strip()]
    if len(rows) > 128:
        raise CollectorError('markers_invalid')
    previous = -1
    for r in rows:
        if (not isinstance(r, dict) or set(r) != {'elapsed_s','state'} or r['state'] not in ('active','idle')
                or type(r['elapsed_s']) not in (int,float) or not math.isfinite(r['elapsed_s'])
                or not 0 <= r['elapsed_s'] or not previous <= r['elapsed_s']):
            raise CollectorError('markers_invalid')
        previous = r['elapsed_s']
    return rows


def mark(out, state, *, clock=time):
    """Mốc block đọc do lead ghi tại PC; không truy vấn điện thoại."""
    if state not in ('active','idle'):
        raise CollectorError('state_invalid')
    fd = existing_directory(out)
    try:
        try:
            os.stat('summary.json', dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise CollectorError('collection_finished')
        with os.fdopen(private_file(fd, 'run.json')) as f: info = json.load(f)
        if (not isinstance(info, dict) or set(info) != {'origin_monotonic_s','duration_requested_s'}
                or type(info['origin_monotonic_s']) not in (int,float)
                or not math.isfinite(info['origin_monotonic_s'])
                or type(info['duration_requested_s']) is not int):
            raise CollectorError('run_invalid')
        elapsed = clock.monotonic() - info['origin_monotonic_s']
        if not math.isfinite(elapsed) or not 0 <= elapsed <= info['duration_requested_s'] + 60:
            raise CollectorError('marker_outside_run')
        with os.fdopen(private_file(fd, 'activity.jsonl', os.O_WRONLY | os.O_APPEND), 'a') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(json.dumps({'elapsed_s': elapsed,'state': state})+'\n')
            f.flush(); os.fsync(f.fileno())
        return {'marked': state, 'elapsed_s': elapsed, 'adb_called': False}
    finally:
        os.close(fd)


def workload(directory_fd, first, last):
    totals = {'active':0.0,'idle':0.0,'unknown':0.0}
    current, at = 'unknown', first
    for r in marker_rows(directory_fd):
        if r['elapsed_s'] <= first:
            current = r['state']; continue
        if r['elapsed_s'] > last: break
        totals[current] += r['elapsed_s'] - at
        at, current = r['elapsed_s'], r['state']
    totals[current] += max(0, last-at)
    absent = last <= first or totals['unknown'] >= last-first
    return {'workload_label':'mixed, không liên tục', 'workload_timing_source':'manual_PC_block_markers',
            'active_minutes':None if absent else totals['active']/60,
            'idle_minutes':None if absent else totals['idle']/60,
            'unknown_minutes':totals['unknown']/60,
            'workload_timing_complete':last > first and totals['unknown'] < 0.001}


def write_new(directory_fd, name, data):
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory_fd)
    f = os.fdopen(fd, 'w')
    os.fchmod(f.fileno(), 0o600)
    if data is not None:
        with f:
            json.dump(data, f, ensure_ascii=True, allow_nan=False, indent=2)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        return None
    return f


def collect(adb, serial, out, duration=1800, interval=60, timeout=5, *, clock=time, getter=query, initial_state=None):
    if (not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', serial) or type(duration) is not int or not 0 <= duration <= 3600
            or type(interval) is not int or not 1 <= interval <= 3600 or not math.isfinite(timeout) or not 0 < timeout <= 30
            or initial_state not in (None,'active','idle')):
        raise CollectorError('invalid_arguments')
    fd = new_directory(out)
    rows, interrupted = [], False
    t0 = clock.monotonic()
    slots = list(range(0, duration + 1, interval))
    if slots[-1] != duration: slots.append(duration)
    try:
        write_new(fd, 'run.json', {'origin_monotonic_s':t0, 'duration_requested_s':duration})
        with write_new(fd, 'activity.jsonl', None) as markers:
            if initial_state is not None:
                markers.write(json.dumps({'elapsed_s':0,'state':initial_state})+'\n')
                markers.flush(); os.fsync(markers.fileno())
        with write_new(fd, 'samples.jsonl', None) as f:
            try:
                first_offset = None
                for scheduled in slots:
                    remaining = t0 + (first_offset or 0) + scheduled - clock.monotonic()
                    if remaining > 0: clock.sleep(remaining)
                    started_at = clock.monotonic()
                    start = started_at - t0
                    if first_offset is None: first_offset = start
                    row = {'scheduled_s': scheduled, 'sample_start_s': start,
                           'at_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                           'issues': [], 'skipped': start > first_offset + scheduled + interval,
                           'battery_pct': None, 'battery_temperature_c': None,
                           'charging_or_powered': None, 'battery_status': None,
                           'battery_updates_stopped': None, 'thermal_status': None}
                    if row['skipped']:
                        row['issues'].append('schedule_missed')
                    else:
                        for service in ('battery', 'thermalservice'):
                            text, error = getter(adb, serial, service, timeout)
                            if error: row['issues'].append(error)
                            if service == 'battery': row.update(battery(text))
                            else: row['thermal_status'] = thermal(text)
                        if row['battery_pct'] is None: row['issues'].append('level_unknown')
                        if row['battery_updates_stopped']: row['issues'].append('battery_updates_stopped')
                        if row['battery_temperature_c'] is None: row['issues'].append('battery_temperature_unknown')
                        if row['charging_or_powered'] is None: row['issues'].append('power_unknown')
                        if row['thermal_status'] is None: row['issues'].append('thermal_status_unknown')
                    row['sample_end_s'] = clock.monotonic() - t0
                    rows.append(row)
                    f.write(json.dumps(row, allow_nan=False) + '\n'); f.flush(); os.fsync(f.fileno())
            except KeyboardInterrupt:
                interrupted = True
        result = summary(rows, duration, interrupted)
        valid = [r for r in rows if not r['skipped']]
        result.update(workload(fd, valid[0]['sample_start_s'] if valid else 0,
                               valid[-1]['sample_start_s'] if valid else 0))
        write_new(fd, 'summary.json', result)
        return result
    finally:
        os.close(fd)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--collect', action='store_true')
    mode.add_argument('--mark', choices=('active','idle'), help='chỉ ghi mốc PC, không adb')
    ap.add_argument('--serial')
    ap.add_argument('--out', type=Path)
    ap.add_argument('--adb', default=str(Path.home() / 'Android/Sdk/platform-tools/adb'))
    ap.add_argument('--duration-s', type=int, default=1800)
    ap.add_argument('--interval-s', type=int, default=60)
    ap.add_argument('--timeout-s', type=float, default=5)
    ap.add_argument('--initial-state', choices=('active','idle'), help='trạng thái block lúc bắt đầu do lead khai báo')
    args = ap.parse_args(argv)
    if not args.collect and not args.mark:
        print(json.dumps({'mode': 'PLAN_ONLY', 'adb_called': False, 'default_duration_s': 1800,
                          'default_interval_s': 60, 'default_samples': 31,
                          'services': ['battery', 'thermalservice']}))
        return 0
    if args.mark and args.out is None:
        ap.error('--mark cần --out thư mục lượt đang chạy')
    if args.collect and (not args.serial or args.out is None):
        ap.error('--collect cần --serial lead ghim và --out thư mục mới')
    def stop(_signal, _frame): raise KeyboardInterrupt
    previous = signal.signal(signal.SIGTERM, stop)
    try:
        if args.mark:
            print(json.dumps(mark(args.out, args.mark)))
            return 0
        result = collect(args.adb, args.serial, args.out, args.duration_s, args.interval_s, args.timeout_s,
                         initial_state=args.initial_state)
        print(json.dumps(result, allow_nan=False))
        return 0 if result['measurements_complete'] and result['workload_timing_complete'] else 2
    except (CollectorError, OSError, ValueError):
        print(json.dumps({'error': 'collection_or_output_failed'}))
        return 2
    finally:
        signal.signal(signal.SIGTERM, previous)


if __name__ == '__main__':
    raise SystemExit(main())
