"""Đọc /proc của máy và log controller QA; không điều khiển tiến trình peer."""
import datetime
import json
from pathlib import Path
import sys
import time

log, runs, output = map(Path, sys.argv[1:])
started = time.monotonic()
with output.open('w') as stream:
    while True:
        text = log.read_text() if log.exists() else ''
        phase = 'load' if 'START load' in text else 'normal'
        row = dict(at=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
                   phase=phase, loadavg=Path('/proc/loadavg').read_text().strip())
        stream.write(json.dumps(row)+'\n'); stream.flush()
        if runs.exists() and len(json.loads(runs.read_text())) == 2:
            break
        if time.monotonic()-started > 900:
            break
        time.sleep(3)
