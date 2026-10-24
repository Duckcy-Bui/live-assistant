import json,os,sys,time
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();TESTS=sys.argv[3:]
MAIN=Path('/home/duckcy/work/live-assistant');blocked=[]
sys.dont_write_bytecode=True;os.chdir(ROOT);sys.path.insert(0,str(ROOT))
def audit(event,args):
 bad=event in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'}
 if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
  raw_path=Path(os.fsdecode(args[0]));p=Path(os.path.abspath(raw_path))
  bad=bad or any(p==q or p.is_relative_to(q) for q in (Path.home()/'.config/shopaikey',MAIN/'data',MAIN/'server/brain/runtime-data',ROOT/'server/brain/runtime-data'))
 if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)) and raw_path.is_absolute():
  bad=bad or p==ROOT/'data' or p.is_relative_to(ROOT/'data')
 if bad:blocked.append(event);raise RuntimeError('QA_forbidden_IO')
sys.addaudithook(audit)
import pytest
start=time.monotonic();code=pytest.main(['-c',str(ROOT/'pytest.ini'),'-q','-p','no:cacheprovider','--import-mode=importlib',*TESTS]);result={'exit_code':int(code),'elapsed_s':round(time.monotonic()-start,3),'blocked_attempts':blocked,'tests':TESTS,'scope':'CPU fake; no real key/data/socket'}
OUT.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));raise SystemExit(code)
