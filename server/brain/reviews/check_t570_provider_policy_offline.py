"""Audit CPU rõ ràng: pytest fake, chặn key/main data/socket thật; không tạo plan/GO chạy thật."""
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
MAIN = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
forbidden = [Path.home()/'.config/shopaikey', MAIN/'data', MAIN/'server/brain/runtime-data']
blocked = []


def audit(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        path = Path(os.path.abspath(os.fsdecode(args[0])))
        if any(path == p or path.is_relative_to(p) for p in forbidden):
            blocked.append('private_file'); raise RuntimeError('offline_private_forbidden')
    if event in ('socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto', 'socket.sendmsg'):
        blocked.append(event); raise RuntimeError('offline_socket_forbidden')


sys.addaudithook(audit)
import pytest

start = time.monotonic()
tests = [
    'server/brain/test_t570_provider_policy.py', 'server/brain/test_t570_full_schedule.py',
    'server/brain/test_t570_pricing_paths.py', 'server/brain/test_t570_entrypoint.py',
    'server/brain/test_t570_stop.py', 'server/brain/test_t570_live_gate.py',
    'server/brain/test_t570_live_ports.py', 'server/brain/test_runner_t570.py',
    'server/brain/test_t570_guards.py', 'server/brain/test_t570_pipeline.py',
    'server/brain/test_t570_readiness.py', 'server/brain/test_t570_finalize.py',
    'server/brain/test_t540_pricing_pin.py', 'server/brain/test_t540_run_paths.py']
if sys.argv[1:] == ['--focused']:
    tests=['server/brain/test_t570_provider_policy.py','server/brain/test_runner_t570.py',
           'server/brain/test_t570_entrypoint.py',
           'server/brain/reviews/t570-provider-policy/qa_policy_fixture.py']
elif sys.argv[1:] == ['--qa-only']:
    tests=['server/brain/reviews/t570-provider-policy/qa_policy_fixture.py']
elif sys.argv[1:]:
    raise SystemExit('Chỉ hỗ trợ --focused hoặc --qa-only')
code=pytest.main(['-q','-p','no:cacheprovider',*tests])
result = dict(exit_code=int(code), elapsed_s=round(time.monotonic()-start, 3),
              blocked_attempts=blocked, HTTP_real=0, key_real=0,
              mode='CPU fake ports; main data and key and socket guarded')
out = ROOT/('.review-t570-provider-qa-fix.json' if sys.argv[1:] == ['--qa-only'] else
            '.review-t570-provider-transport-fix.json' if sys.argv[1:] else
            '.review-t570-provider-policy-audit.json')
out.write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result))
raise SystemExit(code)
