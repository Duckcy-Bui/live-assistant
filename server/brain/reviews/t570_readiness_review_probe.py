"""Review độc lập helper c85af5ba: chỉ fake startup/health và Python worker giả."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from server.voice.spike import t570_readiness_gpu as helper
from server.brain.config import load_config
from server.brain.t570_startup import VoiceStartupError
from server.brain.test_t570_guards import healthy_fixture


def worker_bootstrap(root):
    runtime=root/'worker-runtime';runtime.mkdir(mode=0o700)
    env={**os.environ,'LA_T570_READY_RUNTIME':str(runtime),'CUDA_VISIBLE_DEVICES':'',
         'PYTHONDONTWRITEBYTECODE':'1',
         'PYTHONPATH':str(ROOT/'server/voice/spike/t570_ready_site')+os.pathsep+str(ROOT)}
    code="""
import socket,sqlite3
for fn in (lambda:socket.socket(socket.AF_INET),lambda:sqlite3.connect(':memory:')):
    try:fn()
    except PermissionError as e:assert str(e)=='readiness_offline_io_forbidden'
    else:raise AssertionError('guard absent')
print('GUARD_OK')
"""
    proc=subprocess.run([sys.executable,'-c',code],env=env,cwd=root,capture_output=True,text=True,timeout=5)
    assert proc.returncode==0,(proc.returncode,proc.stderr)
    assert proc.stdout.strip()=='GUARD_OK'
    logs=[p.read_text().splitlines() for p in runtime.glob('denied-*.log')]
    assert logs==[['socket.__new__','sqlite3.connect']],logs
    return dict(exit_code=proc.returncode,denied_events=logs[0],actual_network=0,actual_ledger=0)


def worker_bootstrap_broken(root):
    site=root/'broken-site';site.mkdir()
    (site/'sitecustomize.py').write_bytes((ROOT/'server/voice/spike/t570_ready_site/sitecustomize.py').read_bytes())
    # Cố ý gãy import guard; không thay code peer và không đọc model.
    (site/'server').mkdir();(site/'server/__init__.py').write_text("raise RuntimeError('fixture import failure')\n")
    env={**os.environ,'LA_T570_READY_RUNTIME':str(root),'PYTHONDONTWRITEBYTECODE':'1',
         'CUDA_VISIBLE_DEVICES':'','PYTHONPATH':str(site)}
    proc=subprocess.run([sys.executable,'-c',"raise AssertionError('unguarded body ran')"],
        env=env,cwd=root,capture_output=True,text=True,timeout=5)
    assert proc.returncode==78,(proc.returncode,proc.stdout,proc.stderr)
    return dict(exit_code=78,body_ran=False)


async def failures(root):
    config=load_config(ROOT/'config/config.toml');rows=[]
    for mode in ('prepare_error','health_exception','socket_left'):
        runtime=root/mode;runtime.mkdir(mode=0o700);closed=[]
        def health():
            if mode=='health_exception':raise RuntimeError('private must not escape')
            return healthy_fixture()
        async def prepare(*args):
            if mode=='prepare_error':
                raise VoiceStartupError(RuntimeError('private'),{'stopped':False})
            async def close():
                closed.append(1)
                if mode=='socket_left':(runtime/'vieneu.sock').write_text('fixture not a socket')
                return {'stopped':True}
            return SimpleNamespace(health=health,close=close)
        state=await helper.readiness(config,runtime,{},prepare=prepare,probe=lambda:[123])
        assert state['state'].startswith('BLOCKED'),state
        assert closed==([] if mode=='prepare_error' else [1])
        assert 'private' not in json.dumps(state)
        if mode=='prepare_error':assert state['startup_cleanup']=={'stopped':False}
        assert (runtime/'report.json').stat().st_mode&0o777==0o600
        rows.append({'case':mode,'state':state['state'],'close_calls':len(closed)})
    return rows


def metadata_guards():
    with patch.object(helper.subprocess,'check_output',return_value='fixture\n'), \
         patch.object(helper,'gpu_pids',return_value=[111]), \
         patch.object(helper,'ports_clear',return_value=True):
        assert helper.main(['--verify-clean','--go-ref','fixture','--expected-revision','fixture'])==2
    with patch.object(helper.subprocess,'check_output',return_value='fixture\n'), \
         patch.object(helper,'gpu_pids',return_value=[]), \
         patch.object(helper,'ports_clear',return_value=False):
        assert helper.main(['--verify-clean','--go-ref','fixture','--expected-revision','fixture'])==2
    return {'GPU_pid_present_exit':2,'listener_present_exit':2,'real_probes':0}


def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        results=dict(worker=worker_bootstrap(root),broken_bootstrap=worker_bootstrap_broken(root),
                     cleanup=asyncio.run(failures(root)),verify_clean=metadata_guards())
    print(json.dumps(results,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
