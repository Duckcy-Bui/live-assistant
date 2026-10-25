"""GO FIFO không writer phải bị từ chối; subprocess chỉ dùng FIFO/file của test."""
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest

from .t570_approval import ApprovalFile
from .t540_approval import ProbeApprovalFile
from .t570_plan import digest
from .t570_usage import KEY_PATH
from .test_session import FIXTURE_TIMEOUT_S

ROOT=Path(__file__).resolve().parents[2]
CHILD=r'''
import json, os, pathlib, sys, time
from unittest.mock import patch
root=pathlib.Path(sys.argv[1]);task=sys.argv[2]
def audit(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):
        raise AssertionError('network forbidden')
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        path=pathlib.Path(os.fsdecode(args[0])).absolute()
        if '.config/shopaikey' in str(path):raise AssertionError('key forbidden')
sys.addaudithook(audit)
from server.brain.t570_approval import ApprovalFile
from server.brain.t540_approval import ProbeApprovalFile
cls=ApprovalFile if task=='T5.70' else ProbeApprovalFile
approval=cls(root/'go.fifo','a'*64,root)
close=os.close;closed=[]
def track(fd):closed.append(fd);close(fd)
started=time.monotonic()
with patch('os.read',side_effect=AssertionError('read before regular-file check')), patch('os.close',side_effect=track):
    try:
        if task=='T5.70':approval.verify({},'2026-10-25')
        else:approval.verify({},'2026-10-25',max_run_vnd=60,go_ref='fixture')
    except ValueError as e:
        assert str(e)=='GO_file_invalid',str(e)
    else:raise AssertionError('FIFO accepted')
assert len(closed)==1,closed
print(json.dumps({'rejected':True,'elapsed_s':time.monotonic()-started,'closed_fds':len(closed)}))
'''


@pytest.mark.parametrize('task',['T5.70','T5.40'])
def test_fifo_without_writer_rejected_and_descriptor_closed(tmp_path,task):
    fifo=tmp_path/'go.fifo';os.mkfifo(fifo,0o600)
    # Hết hạn chỉ kill/wait đúng tiến trình con test, không đụng worker của team.
    child=subprocess.run([sys.executable,'-c',CHILD,str(tmp_path),task],cwd=ROOT,
        capture_output=True,text=True,timeout=FIXTURE_TIMEOUT_S)
    assert child.returncode==0,child.stderr
    result=json.loads(child.stdout)
    assert result['rejected'] is True and result['closed_fds']==1
    assert result['elapsed_s']<.5
    assert fifo.exists() and len(list(tmp_path.iterdir()))==1


@pytest.mark.parametrize('task',['T5.70','T5.40'])
def test_regular_go_still_requires_exact_hash_and_publication(tmp_path,task):
    plan={'sha256':'a'*64,'plan_sha256':'a'*64,'max_run_vnd':2000 if task=='T5.70' else 60,
          'max_arm_vnd':1000,'requests':3}
    doc=dict(task=task,approved_by='la-lead',decision='GO',day='2026-10-25',
             plan_sha256='a'*64,max_run_vnd=plan['max_run_vnd'],go_ref='OFFLINE FIXTURE')
    if task=='T5.70':doc['max_arm_vnd']=1000
    else:doc.update(version=1,requests=3,key_path=KEY_PATH)
    path=tmp_path/'go.json';raw=json.dumps(doc).encode();path.write_bytes(raw);path.chmod(0o600)
    (tmp_path/'status').mkdir();publication=tmp_path/'status/lead-checks.md'
    publication.write_text(task+' GO-SHA256: '+digest(raw)+'\n')
    cls=ApprovalFile if task=='T5.70' else ProbeApprovalFile
    approval=cls(path,digest(raw),tmp_path)
    options={} if task=='T5.70' else dict(max_run_vnd=60,go_ref='OFFLINE FIXTURE')
    assert approval.verify(plan,'2026-10-25',**options)==doc
    path.write_bytes(raw+b' ')
    with pytest.raises(ValueError,match='GO_changed_or_hash_mismatch'):
        approval.verify(plan,'2026-10-25',**options)
    path.write_bytes(raw);publication.write_text('')
    with pytest.raises(ValueError,match='GO_not_published_or_revoked'):
        approval.verify(plan,'2026-10-25',**options)
