import os,sys,json
from pathlib import Path
real_keys=Path('/home/duckcy/.config/shopaikey')
real_data=Path('/home/duckcy/work/live-assistant/data')
real_ledger=Path('/home/duckcy/work/live-assistant/server/brain/runtime-data')
blocked=[]
def audit(event,args):
    deny=False
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        path=Path(os.fsdecode(args[0])).absolute()
        deny=path.is_relative_to(real_keys) or path.is_relative_to(real_data) or path.is_relative_to(real_ledger)
    elif event in ('socket.connect','socket.connect_ex','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'):
        deny=True
    elif event=='subprocess.Popen':
        cmd=args[1]
        deny=not isinstance(cmd,(list,tuple)) or Path(os.fsdecode(cmd[0])).name!='git'
    elif event=='sqlite3.connect':
        deny=str(real_data) in str(args[0]) or str(real_ledger) in str(args[0])
    if deny:
        blocked.append(event);raise RuntimeError('qa_io_blocked_'+event)
sys.addaudithook(audit)
review_root=Path(os.environ['QA_REVIEW_ROOT']).resolve()
if Path.cwd().resolve()!=review_root:raise RuntimeError('review_cwd_mismatch')
import subprocess
if subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()!=os.environ['QA_REVIEW_REV']:raise RuntimeError('review_revision_mismatch')
sys.path.insert(0,str(review_root))
import pytest
code=pytest.main(sys.argv[1:])
print('QA_BLOCKED_ATTEMPTS='+json.dumps(blocked))
raise SystemExit(code)
