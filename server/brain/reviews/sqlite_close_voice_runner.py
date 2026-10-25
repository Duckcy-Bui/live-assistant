"""Chạy một lần đủ sáu bộ CPU, giữ lỗi; chỉ gọi khi được lead giao."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
GUARD = Path(__file__).with_name('sqlite_close_voice_cpu.py')
SUITES = [
    ('brain', ['server/brain', '-m', 'not gpu']),
    ('app', ['server/app/tests', '-m', 'not gpu']),
    ('voice', ['server/voice', '-m', 'not gpu']),
    ('tests', ['-c', 'tests/pytest.ini', 'tests', '-m', 'not gpu and not live_api']),
    ('ops', ['ops']),
    ('android-tools', ['android/tools']),
]


def main(out):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='', HF_HUB_OFFLINE='1',
               TRANSFORMERS_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1',
               VOICE_SQLITE_REVISION=revision)
    summary = []
    for name, args in SUITES:
        command = [sys.executable, str(GUARD), '-q', '-p', 'no:cacheprovider',
                   '-o', 'faulthandler_timeout=120', *args, '--junitxml', str(out / f'{name}.xml')]
        record = dict(suite=name, revision=revision, command=command,
                      started=datetime.now().astimezone().isoformat(timespec='seconds'))
        print(f'START {name} {record["started"]}', flush=True)
        started = time.monotonic()
        with (out / f'{name}.txt').open('w') as log:
            try:
                record['exit_code'] = subprocess.run(command, cwd=ROOT, env=env, stdout=log,
                                                     stderr=subprocess.STDOUT, timeout=900).returncode
            except subprocess.TimeoutExpired:
                record['exit_code'] = 'TIMEOUT_900S'
        record['seconds'] = round(time.monotonic() - started, 3)
        lines = (out / f'{name}.txt').read_text().splitlines()
        record['summary'] = [line for line in lines if re.search(
            r'\d+ (passed|failed|skipped|deselected)|QA_AUDIT=', line)]
        summary.append(record)
        (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
        print(f'END {name} {record}', flush=True)
    return int(any(record['exit_code'] != 0 for record in summary))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
