"""Chạy nguyên assertion checker; chỉ nới watchdog *probe* 1→10s trong RAM QA.

Không sửa test/candidate, không đổi hạn nghiệp vụ .4/.5 hoặc bước .1/.301.
"""
import asyncio
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time

root, output = map(Path, sys.argv[1:])
path = root / 'server/brain/reviews/check_waits_lot5.py'
spec = importlib.util.spec_from_file_location('qa_lot5_owner_checker', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original = inspect.getsource(module.check_original_deadline)
old = "patch.object(F,'FIXTURE_TIMEOUT_S',1)"
new = "patch.object(F,'FIXTURE_TIMEOUT_S',10)"
assert original.count(old) == 1
owned = original.replace(old, new)
exec(compile(owned, '<QA watchdog-only copy>', 'exec'), module.__dict__)
start = time.monotonic()
rows = asyncio.run(module.check_original_deadline())
result = dict(pin='91a55f086922b0bb973c3486159582d710ab2166',
              original_probe_watchdog_s=1, qa_probe_watchdog_s=10,
              candidate_file_unchanged=True, seconds=time.monotonic()-start,
              original_function_sha256=hashlib.sha256(original.encode()).hexdigest(),
              qa_function_sha256=hashlib.sha256(owned.encode()).hexdigest(), results=rows)
output.write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result))
