"""Chạy pytest CPU theo pin; cấm key/data thật, socket và adb/model process."""
from pathlib import Path
import json
import os
import sys
import threading
import time

ROOT=Path(sys.argv[1]).resolve()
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
    if event=='subprocess.Popen' and Path(os.fsdecode(args[0])).name!='git':
        BLOCKED.append('non_git_process');raise RuntimeError('QA_no_worker')


sys.addaudithook(audit)
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
os.environ['QA_L63_PEER_ROOT']=str(ROOT)
sys.dont_write_bytecode=True
import pytest
t=time.monotonic()
rc=pytest.main(['-c',str(ROOT/'pytest.ini'),'--import-mode=importlib',*sys.argv[2:]])
print('QA_AUDIT='+json.dumps(dict(exit_code=int(rc),blocked_attempts=BLOCKED,seconds=time.monotonic()-t)))
raise SystemExit(rc)
