"""Chạy 69 lượt fixture, audit cấm key/main-data/socket; không chạy live CLI."""
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
MAIN=ROOT.parents[1] if ROOT.parent.name=='.worktrees' else ROOT
forbidden=[Path.home()/'.config/shopaikey',MAIN/'data',MAIN/'server/brain/runtime-data']
blocked=[]


def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        path=Path(os.path.abspath(os.fsdecode(args[0])))
        if any(path==p or path.is_relative_to(p) for p in forbidden):
            blocked.append(event);raise RuntimeError('offline_private_forbidden')
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'):
        blocked.append(event);raise RuntimeError('offline_socket_forbidden')


sys.addaudithook(audit)
evidence=ROOT/'.review-t570-full69'
evidence.mkdir(mode=0o700,exist_ok=True)
os.environ['T570_FULL69_EVIDENCE_DIR']=str(evidence)
import pytest
start=time.monotonic()
code=pytest.main(['-q','-p','no:cacheprovider','server/brain/test_t570_full_schedule.py'])
result={'exit_code':int(code),'seconds':round(time.monotonic()-start,3),'blocked_attempts':blocked,
        'mode':'CPU ASGI, fixture PCM to fake STT, MockTransport SSE/shop, fake TTS; no runtime proof'}
(evidence/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
raise SystemExit(code)
