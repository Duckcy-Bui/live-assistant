"""QA source identity + five fake worker/supervisor tests; no worker process/socket/GPU."""
import json,os,subprocess,sys,hashlib
from pathlib import Path
ROOT=Path('/tmp/laqa-t583-931dd06');REV='931dd0674a58d93a6322a4aafcee074c5eb0e08c'
assert Path.cwd()==ROOT and subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==REV
base='0641adc2bda555ecb158cf2fadcd76628939dac7';files=['server/voice/vieneu_worker.py','server/voice/tts/vieneu_local.py','server/voice/health.py'];pins={}
for file in files:
 b=subprocess.check_output(['git','show',base+':'+file]);assert b==(ROOT/file).read_bytes();pins[file]=hashlib.sha256(b).hexdigest()
assert set(subprocess.check_output(['git','diff','--name-only',REV+'^',REV],text=True).splitlines())=={'docs/spike/t5.83-vieneu-cold-start.md','server/voice/tests/test_vieneu_startup_warmup.py'}
blocked=[]
def audit(event,args):
 deny=False
 if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
  p=os.fsdecode(args[0]);deny=('/shopaikey/' in p or p.endswith('.key') or p.startswith('/home/duckcy/work/live-assistant/data/'))
 if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):deny=True
 if event=='subprocess.Popen':deny=True
 if deny:blocked.append(event);raise RuntimeError('QA forbidden worker/network/key')
sys.addaudithook(audit);sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
print('QA_SOURCE_PINS='+json.dumps({'candidate':REV,'baseline':base,'files':pins}))
try:
 import pytest
 raise SystemExit(pytest.main(['-q','-p','no:cacheprovider','server/voice/tests/test_vieneu_startup_warmup.py','--junitxml=/home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/t583-review/junit.xml']))
finally:print('QA_AUDIT='+json.dumps({'blocked_attempts':blocked,'no_subprocess_allowed':True}))
