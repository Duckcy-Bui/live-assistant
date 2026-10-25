"""Pinned offline QA: Git/CPU only, block key/data/network/GPU tools."""
import json,os,subprocess,sys,runpy
from pathlib import Path
ROOT=Path('/tmp/laqa-t582-6398bb0');REV='6398bb039d7b7113021660dcea25be7aee34bac3'
assert Path.cwd()==ROOT and subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==REV
blocked=[]
def audit(event,args):
 deny=False
 if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
  p=os.fsdecode(args[0]);deny=('/shopaikey/' in p or p.endswith('.key') or p.startswith('/home/duckcy/work/live-assistant/data/') or p.startswith('/tmp/la-t582-gpu-'))
 if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):deny=True
 if event=='subprocess.Popen':deny=Path(os.fsdecode(args[0])).name!='git'
 if deny:blocked.append(event);raise RuntimeError('QA forbidden real IO')
sys.addaudithook(audit);sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
try:
 runpy.run_path(str(Path(__file__).with_name('check.py')),run_name='__main__')
 import pytest
 raise SystemExit(pytest.main(['-q','-p','no:cacheprovider','server/voice/tests/test_t582_chunk.py','server/voice/tests/test_first_clause_replay.py','--junitxml=/home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/t582-review/junit.xml']))
finally:print('QA_AUDIT='+json.dumps({'blocked_attempts':blocked}))
