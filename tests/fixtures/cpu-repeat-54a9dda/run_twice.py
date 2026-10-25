"""Hai lượt sáu bộ CPU trên một revision; giữ lỗi, không tự retry."""
import json, os, re, subprocess, time
from datetime import datetime
from pathlib import Path

OWN = Path(__file__).resolve().parents[3]
ROOT = Path('/tmp/laqa-cpu-repeat-54a9dda')
OUT = OWN / '.scratch/cpu-repeat-54a9dda'
PY = '/home/duckcy/work/live-assistant/.venv/bin/python'
GUARD = Path(__file__).with_name('cpu_audit.py')
SUITES = [
    ('brain', ['server/brain', '-m', 'not gpu']),
    ('app', ['server/app/tests', '-m', 'not gpu']),
    ('voice', ['server/voice', '-m', 'not gpu']),
    ('tests', ['-c', 'tests/pytest.ini', 'tests', '-m', 'not gpu and not live_api']),
    ('ops', ['ops']),
    ('android-tools', ['android/tools']),
]
OUT.mkdir(parents=True, exist_ok=False)
env = dict(os.environ, CUDA_VISIBLE_DEVICES='', HF_HUB_OFFLINE='1',
           TRANSFORMERS_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1',
           QA_INTEGRATION_ROOT=str(ROOT))
summary = []
for repeat in (1, 2):
    for name, args in SUITES:
        prefix = OUT / f'r{repeat}-{name}'
        env['QA_NODE_REPORTS'] = str(prefix.with_suffix('.jsonl'))
        cmd = [PY, str(GUARD), '-q', '-p', 'no:cacheprovider',
               '-o', 'faulthandler_timeout=120', *args,
               '--junitxml', str(prefix.with_suffix('.xml'))]
        at = datetime.now().astimezone().isoformat(timespec='seconds')
        print(f'START round={repeat} suite={name} at={at}', flush=True)
        started = time.monotonic()
        with prefix.with_suffix('.txt').open('w') as log:
            try:
                done = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log,
                                      stderr=subprocess.STDOUT, timeout=900)
                code = done.returncode
            except subprocess.TimeoutExpired:
                code = 'TIMEOUT_900S'
        lines = prefix.with_suffix('.txt').read_text().splitlines()
        rec = dict(round=repeat, suite=name, command=cmd, started=at,
                   seconds=round(time.monotonic()-started, 3), exit_code=code,
                   summary=[x for x in lines if re.search(
                       r'\d+ (passed|failed|skipped|deselected)|QA_AUDIT=', x)])
        summary.append(rec)
        (OUT/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
        print(f'END round={repeat} suite={name} exit={code} seconds={rec["seconds"]} {rec["summary"][-2:]}', flush=True)
print('TWO_ROUNDS_FINISHED', flush=True)
raise SystemExit(any(x['exit_code'] != 0 for x in summary))
