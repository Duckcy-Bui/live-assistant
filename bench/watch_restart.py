"""Chỉ quan sát /proc+nvidia-smi quanh restart soak; không signal/network/model."""
import argparse
import datetime
import json
from pathlib import Path
import subprocess
import time


def report_at(path):
    for _ in range(3):
        try:
            return json.loads(path.read_text())
        except json.JSONDecodeError:
            time.sleep(0.05)  # checkpoint đang ghi; không retry runtime.
    raise ValueError('Checkpoint chưa đọc được')


def alive(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[0] != 'Z'
    except (OSError, IndexError):
        return False


def gpu_rows():
    result = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory',
                             '--format=csv,noheader,nounits'], capture_output=True, text=True,
                            timeout=3, check=True)
    return [{'pid': int(line.split(',')[0]), 'mib': int(line.split(',')[1])}
            for line in result.stdout.splitlines() if line.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run_dir', type=Path)
    args = ap.parse_args()
    run = args.run_dir.resolve()
    report = run / 'report.json'
    initial = report_at(report)
    if initial['status'] != 'RUNNING' or not initial['samples']:
        raise SystemExit('Chỉ quan sát run đang chạy đã có mẫu')
    start = datetime.datetime.fromisoformat(initial['started_at']).timestamp()
    server = initial['server_generations'][0]['pid']
    worker = initial['samples'][0]['serverMetrics']['worker']['pid']
    wall0, mono0 = time.time(), time.monotonic()
    print(json.dumps({'observer': 'waiting', 'old_server': server, 'old_worker': worker,
                      'window_elapsed_s': [1785, 1845]}), flush=True)
    while time.time() - start < 1785:
        time.sleep(min(1, max(0.01, 1785 - (time.time() - start))))
    with (run / 'restart-watch.jsonl').open('x', buffering=1) as out:
        while time.time() - start <= 1845:
            gpu = gpu_rows()
            now = time.time()
            row = {'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   'elapsed_s': now - start, 'old_server_alive': alive(server),
                   'old_worker_alive': alive(worker), 'gpu': gpu,
                   'wall_mono_difference_s': (now - wall0) - (time.monotonic() - mono0)}
            out.write(json.dumps(row) + '\n')
            if not gpu:
                print(json.dumps({'gpu_zero_elapsed_s': row['elapsed_s'],
                                  'old_server_alive': row['old_server_alive'],
                                  'old_worker_alive': row['old_worker_alive']}), flush=True)
            time.sleep(0.2)
    rows = [json.loads(line) for line in (run / 'restart-watch.jsonl').read_text().splitlines()]
    latest = report_at(report)
    action = next((a for a in latest.get('actions', []) if a['type'] == 'server_restart'), None)
    zero = next((row for row in rows if row['elapsed_s'] >= 1800 and not row['gpu']), None)
    # Action bắt đầu TRƯỚC SIGTERM; GPU query kết thúc SAU lúc đo. Chênh là cận trên,
    # không giả là timestamp chính xác của syscall kill. Ghi clock drift để review.
    bound = zero['elapsed_s'] - action['actual_elapsed_s'] if zero and action else None
    summary = {'old_server': server, 'old_worker': worker, 'samples': len(rows),
               'first_gpu_zero': zero, 'restart_action': action,
               'gpu_clear_upper_bound_s': bound, 'within_5s_upper_bound': bound is not None and 0 <= bound <= 5,
               'max_abs_wall_mono_difference_s': max(abs(r['wall_mono_difference_s']) for r in rows),
               'method': 'first GPU-empty query completion minus pre-SIGTERM action start (upper bound)'}
    (run / 'restart-watch-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
