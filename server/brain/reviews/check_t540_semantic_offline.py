"""Chạy rõ ràng từ worktree bằng python -m server.brain.reviews.check_t540_semantic_offline."""
import sys,os,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
root=Path('/home/duckcy/work/live-assistant')
forbidden=[str(Path.home()/'.config/shopaikey'),str(root/'server/brain/runtime-data'),str(root/'data')]
blocked=[]
def audit(event,args):
 if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
  path=os.path.abspath(os.fsdecode(args[0]))
  if any(path==p or path.startswith(p+'/') for p in forbidden):
   blocked.append('real_private_file');raise RuntimeError('offline_private_forbidden')
 if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'):
  blocked.append(event);raise RuntimeError('offline_socket_forbidden')
sys.addaudithook(audit)
import pytest
start=time.monotonic()
code=pytest.main(['-q','-p','no:cacheprovider','server/brain/test_t540_pricing_pin.py','server/brain/test_probe_t540.py','server/brain/test_t540_approval.py','server/brain/test_t540_run_paths.py'])
data={'exit_code':code,'elapsed_s':round(time.monotonic()-start,3),'blocked_attempts':blocked,'mode':'CPU MockTransport + temporary SQLite/GO/slot; real keys/main ledger/data/socket blocked','POST_real':0,'usage_GET_real':0}
Path('.review-t540-semantic-audit-result.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data));raise SystemExit(code)
