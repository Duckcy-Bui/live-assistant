"""T5.84c: audit CPU suite, output ngoài code tree; không gọi mạng/key/data thật."""
from pathlib import Path
import json
import os
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True,exist_ok=False)
MAIN=Path('/home/duckcy/work/live-assistant')
PRIVATE=(Path.home()/'.config/shopaikey',MAIN/'data',ROOT/'data')
BLOCKED=[]
opening=threading.local()
original_open=os.open


def open_at(path,flags,mode=0o777,*,dir_fd=None):
    old=getattr(opening,'path',None)
    try:
        p=Path(os.fsdecode(path))
        if not p.is_absolute() and dir_fd is not None:
            p=Path(os.readlink('/proc/self/fd/'+str(dir_fd)))/p
        opening.path=p.absolute()
        return original_open(path,flags,mode,dir_fd=dir_fd)
    finally:opening.path=old


os.open=open_at


def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=getattr(opening,'path',None) or Path(os.path.abspath(os.fsdecode(args[0])))
        if any(p==q or p.is_relative_to(q) for q in PRIVATE):
            BLOCKED.append('private_file');raise RuntimeError('QA_private_file')
    if event in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'}:
        BLOCKED.append(event);raise RuntimeError('QA_no_socket')


sys.addaudithook(audit)
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
os.environ['QA_L63_PEER_ROOT']=str(ROOT)
sys.dont_write_bytecode=True
import pytest
t=time.monotonic()
rc=pytest.main(['-c',str(ROOT/'pytest.ini'),'--import-mode=importlib',
    '-v','-p','no:cacheprovider','-o','faulthandler_timeout=60','--durations=20',
    '--junitxml='+str(OUT/'junit.xml'),*(sys.argv[2:] or ['server/brain'])])
result=dict(exit_code=int(rc),blocked_attempts=BLOCKED,seconds=time.monotonic()-t,
    cpu_affinity=sorted(os.sched_getaffinity(0)),scope='CPU fixtures; audit của tiến trình pytest, không phải đo runtime')
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('QA_AUDIT='+json.dumps(result))
raise SystemExit(rc)
