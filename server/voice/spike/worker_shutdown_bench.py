"""T4.43: đo worker VieNeu THẬT có trả GPU khi máy chủ chết không (lỗi RETRY1 T5.20).

Mỗi lần: mở một máy chủ uvicorn nhỏ (supervisor + worker thật, giọng Ngọc Huyền) như server/app và bench/soak_server,
chờ worker sẵn sàng, rồi:
  1. SIGTERM máy chủ, đo tới lúc nvidia-smi không còn tiến trình compute;
  2. SIGKILL máy chủ, đo như trên;
  3. khởi động lại nhanh 3 lần (SIGTERM rồi mở ngay cái mới), lấy mẫu nvidia-smi mỗi 50 ms: số worker tối đa.
Cần GPU trống (xin la-lead trước). Không gọi API. Khoảng 1 phút.

  .venv/bin/python -m server.voice.spike.worker_shutdown_bench [--out kết_quả.json]
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from server.voice.config import REPO_ROOT


def serve(sock: str) -> None:
    import uvicorn
    from starlette.applications import Starlette

    from server.voice.config import TtsConfig
    from server.voice.tts.vieneu_local import supervisor_for
    sup = supervisor_for(TtsConfig(engine='vieneu_local', voice='Ngọc Huyền', worker_socket=sock, worker_device='cuda'))
    sup.start()
    if not sup.wait_ready(120):
        raise SystemExit(f'worker không sẵn sàng: {sup.health()}')
    print('WORKER', sup.health()['pid'], flush=True)
    uvicorn.run(Starlette(), host='127.0.0.1', port=0, log_level='warning')


def gpu() -> list[tuple[int, int]]:
    r = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True)
    return [tuple(int(x) for x in ln.split(',')) for ln in r.stdout.strip().splitlines() if ln.strip()]


def start(sock: str) -> tuple[subprocess.Popen, int]:
    p = subprocess.Popen([sys.executable, '-m', 'server.voice.spike.worker_shutdown_bench', '--serve', sock],
                         cwd=REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        if line.startswith('WORKER'):
            threading.Thread(target=lambda: [None for _ in p.stdout], daemon=True).start()   # xả log còn lại
            return p, int(line.split()[1])
    raise SystemExit(f'máy chủ thử không lên (mã {p.wait()})')


def until_clear(t0: float, limit: float = 15.0) -> float | None:
    while time.monotonic() - t0 < limit:
        if not gpu():
            return round(time.monotonic() - t0, 2)
        time.sleep(0.05)
    return None


def run() -> dict:
    sock = os.path.join(os.environ.get('XDG_RUNTIME_DIR') or '/tmp', f'la-t443-{os.getpid()}.sock')
    if gpu():
        raise SystemExit(f'GPU chưa trống: {gpu()}')
    out = {}
    for sig in ('SIGTERM', 'SIGKILL'):
        p, w = start(sock)
        before = gpu()
        t0 = time.monotonic()
        p.send_signal(getattr(signal, sig))
        p.wait(15)
        out[sig] = {'worker_pid': w, 'gpu_before': before, 'server_exit': p.returncode, 'gpu_clear_s': until_clear(t0)}
        print(json.dumps(out[sig]), flush=True)
    maxn, stop = 0, threading.Event()

    def sample():
        nonlocal maxn
        while not stop.is_set():
            maxn = max(maxn, len(gpu()))
            time.sleep(0.05)
    th = threading.Thread(target=sample, daemon=True)
    th.start()
    p, w = start(sock)
    pids = [w]
    for _ in range(3):
        p.send_signal(signal.SIGTERM)
        p2, w2 = start(sock)
        p.wait(15)
        p = p2
        pids.append(w2)
    end = gpu()
    stop.set()
    th.join()
    t0 = time.monotonic()
    p.send_signal(signal.SIGTERM)
    p.wait(15)
    out['fast_restart'] = {'workers': pids, 'max_gpu_procs': maxn, 'gpu_end': end,
                           'gpu_clear_s_after_last': until_clear(t0)}
    print(json.dumps(out['fast_restart']), flush=True)
    out['pass'] = (all(out[s]['gpu_clear_s'] is not None and out[s]['gpu_clear_s'] <= 5 for s in ('SIGTERM', 'SIGKILL'))
                   and maxn <= 1 and out['fast_restart']['gpu_clear_s_after_last'] is not None)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--serve', metavar='SOCKET', help=argparse.SUPPRESS)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args(argv)
    if a.serve:
        serve(a.serve)
        return 0
    res = run()
    print(json.dumps({'pass': res['pass']}))
    if a.out:
        a.out.write_text(json.dumps(res, indent=1))
    return 0 if res['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
