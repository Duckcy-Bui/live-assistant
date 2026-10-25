"""T5.84b: một lượt pytest offline, tùy chọn hai worker CPU trên cùng hai core.

Không dùng GPU/key/API/adb. Chỉ tạo output mới, dừng đúng các tiến trình con
do lần chạy này sinh ra. CPU worker phải báo sẵn sàng trước khi chạy pytest.
"""
import argparse
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET


def burn(stop, pipe, cpus):
    os.sched_setaffinity(0, cpus)
    pipe.send({"ready": True, "pid": os.getpid(), "cpus": sorted(os.sched_getaffinity(0))})
    start = time.process_time()
    count = 0
    while not stop.is_set():
        hashlib.pbkdf2_hmac("sha256", b"fixture-cpu-only", b"fixture", 10_000)
        count += 1
    pipe.send({"cpu_seconds": time.process_time() - start, "iterations": count})
    pipe.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--cpu-load", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = args.output.resolve()
    output.mkdir(mode=0o700)  # Không ghi đè bằng chứng lượt cũ.
    # live_selftest có guard report phải thuộc project. Giữ guard, cô lập tmp
    # trong chính worktree thay vì dùng /tmp làm đường report của fixture.
    temp_parent = root/"tests/.pytest-tmp"
    temp_parent.mkdir(mode=0o700, exist_ok=True)
    basetemp = Path(tempfile.mkdtemp(prefix="t584b-", dir=temp_parent))
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": ""}
    cmd = [sys.executable, "-m", "pytest", "-c", "tests/pytest.ini", "--rootdir=.",
           "-q", "-p", "no:cacheprovider", "server/app/tests", "tests",
           "--basetemp=" + str(basetemp), "--junitxml=" + str(output/"junit.xml")]
    workers, load = [], []
    context = mp.get_context("spawn")
    stop = context.Event()
    start = time.monotonic()
    code = 1
    try:
        if args.cpu_load:
            cpus = sorted(os.sched_getaffinity(0))[-2:]
            cmd = ["/usr/bin/taskset", "--cpu-list", ",".join(map(str, cpus)), *cmd]
            for _ in range(2):
                reader, writer = context.Pipe(duplex=False)
                worker = context.Process(target=burn, args=(stop, writer, cpus))
                worker.start(); writer.close(); workers.append((worker, reader))
                assert reader.poll(30), "CPU worker chưa sẵn sàng"
                load.append(reader.recv())
        with (output/"pytest.log").open("xb") as log:
            child = subprocess.Popen(cmd, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                code = child.wait(timeout=900)
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        child.kill(); child.wait(timeout=10)
    finally:
        stop.set()
        for i, (worker, reader) in enumerate(workers):
            worker.join(10)
            if worker.is_alive():
                worker.terminate(); worker.join(10)
            assert not worker.is_alive(), "CPU worker chưa dừng"
            stats = reader.recv() if reader.poll(1) else {}
            if i < len(load):
                load[i].update(stats, exitcode=worker.exitcode)
            reader.close(); worker.close()
    totals = {k: 0 for k in ("tests", "failures", "errors", "skipped")}
    xml = output/"junit.xml"
    if xml.exists():
        for suite in ET.parse(xml).getroot().iter("testsuite"):
            for key in totals:
                totals[key] += int(suite.attrib.get(key, 0))
    result = dict(command=cmd, source_head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
                  exitcode=code, seconds=time.monotonic()-start, junit=totals, cpu_load=load,
                  log_sha256=hashlib.sha256((output/"pytest.log").read_bytes()).hexdigest())
    (output/"result.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2), flush=True)
    if args.cpu_load:
        assert len(load) == 2 and all(x.get("cpu_seconds", 0) > .2 and x.get("exitcode") == 0 for x in load)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
