"""CPU giả Q11; chặn key/data thật/socket, ghi chứng cứ vào worktree của caller."""
import json
import os
from pathlib import Path
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[3]
MAIN=ROOT.parents[1] if ROOT.parent.name=='.worktrees' else ROOT
full_brain='--full-brain' in sys.argv
if full_brain:sys.argv.remove('--full-brain')
OUT=ROOT/('.review-q11-full-brain' if full_brain else '.review-q11-binding')
OUT.mkdir(exist_ok=True)
os.environ['T570_FULL69_EVIDENCE_DIR']=str(OUT/'schedules')
os.environ['CUDA_VISIBLE_DEVICES']=''
os.environ['PYTHONDONTWRITEBYTECODE']='1'
blocked=[]
REAL_KEY_ROOT=Path.home()/'.config/shopaikey'  # Không đi theo HOME giả do test vá.
opening=threading.local()
original_open=os.open


def open_at(path,flags,mode=0o777,*,dir_fd=None):
    # Audit 'open' không chứa dir_fd: rmtree('.../fixture/data') không phải ROOT/data.
    previous=getattr(opening,'path',None)
    try:
        p=Path(os.fsdecode(path))
        if not p.is_absolute() and dir_fd is not None:
            p=Path(os.readlink('/proc/self/fd/'+str(dir_fd)))/p
        opening.path=p.absolute()
        return original_open(path,flags,mode,dir_fd=dir_fd)
    finally:opening.path=previous


os.open=open_at


def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=getattr(opening,'path',None) or Path(os.path.abspath(os.fsdecode(args[0])))
        if any(p==q or p.is_relative_to(q) for q in (REAL_KEY_ROOT,MAIN/'data',ROOT/'data')):
            blocked.append('private_file');raise RuntimeError('offline_private_forbidden')
    if event in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'}:
        blocked.append(event);raise RuntimeError('offline_network_forbidden')


sys.addaudithook(audit)
import pytest
start=time.monotonic()
targets = sys.argv[1:] or (['server/brain'] if full_brain else [
    'server/brain/test_q11_binding.py','server/brain/test_q11_candidate.py',
    'server/brain/test_t570_study.py','server/brain/test_t570_preflight.py',
    'server/brain/test_t570_pricing_paths.py','server/brain/test_t570_provider_policy.py',
    'server/brain/test_t570_entrypoint.py','server/brain/test_t570_approved_caps.py',
    'server/brain/test_t570_cli_enabled.py',
    'server/brain/test_t570_full_schedule.py::FullScheduleTests::test_q11_50_payloads_through_real_entrypoint'])
code=pytest.main(['-q','-p','no:cacheprovider',*([] if full_brain else ['--run-l63-schedules']),'-o','faulthandler_timeout=60',
                 *targets,'--junitxml='+str(OUT/'junit.xml')])
summary=dict(exit_code=int(code),elapsed_s=round(time.monotonic()-start,3),blocked_attempts=blocked,
    scope='brain CPU, ASGI/SSE/mic/TTS fixture; không chứng minh GPU/cache hit/latency thật',
    real_key_reads=0,real_HTTP=0,real_GPU=0)
(OUT/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
raise SystemExit(code)
