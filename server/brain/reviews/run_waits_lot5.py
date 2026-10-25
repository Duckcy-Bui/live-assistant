"""Lô5 owner CPU: brain thường rồi cùng 2 worker tính số; không runtime/key/GPU.

Workers và pytest tải chia sẻ 4 CPU được phép. Mọi worker do script sinh đều terminate/wait.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
FILES = tuple(ROOT / ('server/brain/test_' + n + '.py') for n in (
    'after_text_deadline', 'fallback', 'runtime', 'session', 't570_full_schedule'))
WORKER = r'''
import json,os,resource,signal,sys,time
os.sched_setaffinity(0,set(map(int,sys.argv[1].split(','))))
running=True
def stop(*_):
    global running
    running=False
signal.signal(signal.SIGTERM,stop)
start=time.monotonic();value=1234567;loops=0
print(json.dumps(dict(ready=True,pid=os.getpid(),affinity=sorted(os.sched_getaffinity(0)))),flush=True)
while running:
    for _ in range(8192):value=(value*1664525+1013904223)&0xffffffff
    loops+=1
usage=resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps(dict(pid=os.getpid(),wall_seconds=time.monotonic()-start,
    cpu_seconds=usage.ru_utime+usage.ru_stime,loops=loops,checksum=value)),flush=True)
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True)
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES}
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='', PYTHONDONTWRITEBYTECODE='1')
    allowed = sorted(os.sched_getaffinity(0))
    if len(allowed) < 4:
        raise SystemExit('Cần ít nhất 4 CPU được phép để chạy tải đã định')
    cpus = allowed[:4]
    affinity = ','.join(map(str, cpus))
    results = []
    for name in ('normal', 'load'):
        workers = []
        records = []
        command = [sys.executable, str(ROOT/'server/brain/reviews/check_t584c_offline.py'),
                   str(out/name), 'server/brain']
        if name == 'load':
            command = ['taskset', '-c', affinity, *command]
        print('START ' + name, flush=True)
        started = time.monotonic()
        try:
            if name == 'load':
                for _ in range(2):
                    worker = subprocess.Popen([sys.executable, '-u', '-c', WORKER, affinity],
                                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
                    workers.append(worker)
                    with selectors.DefaultSelector() as selector:
                        selector.register(worker.stdout, selectors.EVENT_READ)
                        if not selector.select(10):
                            raise RuntimeError('CPU fixture chưa ready')
                    ready = json.loads(worker.stdout.readline())
                    if not ready.get('ready'):
                        raise RuntimeError('CPU fixture ready sai')
                    records.append(ready)
            with (out / (name + '.log')).open('w') as stream:
                result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
            elapsed = time.monotonic() - started
            run = dict(name=name, command=command, returncode=result.returncode,
                       wall_seconds=elapsed, worker_ready=records, load_affinity=cpus if workers else None)
        finally:
            finished = []
            for worker in workers:
                alive = worker.poll() is None
                if alive:
                    worker.terminate()
                try:
                    stdout, stderr = worker.communicate(timeout=10)
                    killed = False
                except subprocess.TimeoutExpired:
                    worker.kill(); stdout, stderr = worker.communicate(timeout=10); killed = True
                rows = [json.loads(line) for line in stdout.splitlines() if line]
                finished.append(dict(pid=worker.pid, alive_until_suite_finished=alive,
                                     returncode=worker.returncode, reaped=worker.poll() is not None,
                                     forced_kill=killed, output=rows, stderr=stderr))
            # Kể cả exception thì vẫn giữ bằng chứng teardown worker.
            if workers:
                (out / 'load-workers.json').write_text(json.dumps(finished, indent=2) + '\n')
        run['audit'] = json.loads((out/name/'audit.json').read_text())
        run['worker_finished'] = finished
        results.append(run)
        print('DONE ' + json.dumps(run), flush=True)
        print('\n'.join((out / (name + '.log')).read_text().splitlines()[-5:]), flush=True)
        (out / 'runs.json').write_text(json.dumps(results, indent=2) + '\n')
    for path, before in hashes.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == before, path
    (out / 'source-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n')
    raise SystemExit(any(r['returncode'] for r in results))


if __name__ == '__main__':
    main()
