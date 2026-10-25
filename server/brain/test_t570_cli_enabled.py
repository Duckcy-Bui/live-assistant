"""CLI mở qua GO: file tạm, không mạng/key/tiến trình harness thật."""
from contextlib import ExitStack
from dataclasses import replace
from datetime import datetime
import json
from pathlib import Path
import tempfile
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from . import t570_cli as cli, t570_entrypoint as entry, t570_parent as parent
from .config import load_config
from .t570_plan import build_plan, canonical, digest
from .test_probe_t540 import PRICING, PRICING_BYTES

ROOT=Path(__file__).resolve().parents[2]


@pytest.fixture
def approved(request):
    # Không dùng data/ hoặc HOME thật.
    with tempfile.TemporaryDirectory(dir=ROOT) as td:
        root=Path(td);(root/'status').mkdir()
        cfg=load_config(ROOT/'config/config.toml')
        cfg=replace(cfg,main_root=root,cost={**cfg.cost,'ledger_path':str(root/'ledger.db')})
        plan,_=build_plan(ROOT,study=getattr(request,'param',None))
        plan=entry.execution_plan(plan,port=18770,settle_s=[0,30,120],pricing=PRICING,
            pricing_raw=PRICING_BYTES,config=cfg,output=root/'report-20261025.json',fence=root/'fence-20261025.json')
        (root/'plan.json').write_bytes(canonical(plan));(root/'price.json').write_bytes(PRICING_BYTES)
        doc=dict(task='T5.70',decision='GO',approved_by='la-lead',
            day=datetime.now().astimezone().date().isoformat(),plan_sha256=plan['sha256'],
            max_run_vnd=plan['max_run_vnd'],max_arm_vnd=plan['max_arm_vnd'],go_ref='OFFLINE FIXTURE NOT GO')
        def publish(doc):
            raw=canonical(doc);path=root/'go.json';path.write_bytes(raw);path.chmod(0o600)
            sha=digest(raw);(root/'status/lead-checks.md').write_text('T5.70 GO-SHA256: '+sha+'\n')
            return sha
        sha=publish(doc)
        args=['--run','--root',str(ROOT),'--pricing',str(root/'price.json'),'--plan',str(root/'plan.json'),
            '--max-run-vnd',str(plan['max_run_vnd']),'--max-arm-vnd',str(plan['max_arm_vnd']),'--go-file',str(root/'go.json'),
            '--go-sha256',sha,'--output',str(root/'report-20261025.json'),
            '--fence',str(root/'fence-20261025.json'),'--clean-before']
        yield SimpleNamespace(root=root,cfg=cfg,plan=plan,doc=doc,publish=publish,args=args,sha=sha)


def denied_io(stack):
    real_popen=subprocess.Popen
    def readonly_git(command,*args,**kwargs):
        if command[:3]!=['git','-C',str(ROOT)] or command[3] not in {'rev-parse','ls-files'}:
            raise AssertionError('non-git child forbidden')
        return real_popen(command,*args,**kwargs)
    stack.enter_context(patch('subprocess.Popen',side_effect=readonly_git))
    for target in ('httpx.AsyncClient','socket.create_connection',
                   'server.brain.t570_usage.PinnedKey','server.brain.t570_parent.PinnedKey',
                   'server.brain.t570_parent.BudgetLedger','server.brain.t570_cli.BudgetLedger'):
        stack.enter_context(patch(target,side_effect=AssertionError('forbidden '+target)))


def test_missing_go_and_over_cap_block_before_any_input_read():
    assert entry.LIVE_ENTRYPOINT_ENABLED is True
    with ExitStack() as stack:
        denied_io(stack)
        stack.enter_context(patch.object(cli,'load_config',side_effect=AssertionError('config opened')))
        for caps in [('2000','1000'),('2001','1000'),('2000','1001')]:
            with pytest.raises(ValueError,match='GO_file_hash_output_fence_required|experiment_cap_invalid'):
                cli.main(['--run','--pricing','missing','--plan','missing',
                          '--max-run-vnd',caps[0],'--max-arm-vnd',caps[1]])


@pytest.mark.parametrize('case',['missing','unpublished','revoked','hash','plan','day','cap','authority',
                                 'raw_price','source','output_mismatch','fence_mismatch','exists','hardlink'])
def test_invalid_go_or_inputs_no_parent_ledger_key_http(approved,case):
    f=approved;args=list(f.args)
    if case=='missing':(f.root/'go.json').unlink()
    elif case=='unpublished':(f.root/'status/lead-checks.md').write_text('')
    elif case=='revoked':
        with (f.root/'status/lead-checks.md').open('a') as out:out.write('T5.70 REVOKE-SHA256: '+f.sha+'\n')
    elif case=='hash':args[args.index('--go-sha256')+1]='0'*64
    elif case in ('plan','day','cap','authority'):
        key,value={'plan':('plan_sha256','0'*64),'day':('day','1900-01-01'),
                   'cap':('max_run_vnd',2001),'authority':('approved_by','fixture-other')}[case]
        args[args.index('--go-sha256')+1]=f.publish({**f.doc,key:value})
    elif case=='raw_price':(f.root/'price.json').write_bytes(PRICING_BYTES+b' ')
    elif case.endswith('_mismatch'):args[args.index('--'+case.split('_')[0])+1]=str(f.root/'other')
    elif case in ('exists','hardlink'):
        p=f.root/'report-20261025.json';p.write_text('OLD EVIDENCE')
        if case=='hardlink':(f.root/'second-link').hardlink_to(p)
    with ExitStack() as stack:
        denied_io(stack);stack.enter_context(patch.object(cli,'load_config',return_value=f.cfg))
        stack.enter_context(patch.object(parent,'parent_run',side_effect=AssertionError('parent called')))
        if case=='source':
            old=Path.read_bytes
            stack.enter_context(patch.object(Path,'read_bytes',lambda p:old(p)+b'\n' if p==ROOT/'server/brain/ledger.py' else old(p)))
        with pytest.raises((ValueError,FileExistsError)):cli.main(args)
    assert not (f.root/'ledger.db').exists() and not (f.root/'data').exists()
    if case in ('exists','hardlink'):assert (f.root/'report-20261025.json').read_text()=='OLD EVIDENCE'


@pytest.mark.parametrize('approved',[None,'q11'],indirect=True)
def test_exact_go_only_reaches_parent_dispatch_and_is_reverified(approved):
    f=approved;seen=[]
    async def fake_parent(cfg,pricing_path,plan_path,plan,approval,output,**kw):
        assert plan['harness_llm_override']=={'hedge_enabled':False}
        assert plan['max_run_vnd']==f.doc['max_run_vnd'] and plan['max_arm_vnd']==f.doc['max_arm_vnd']
        assert approval.verify(plan,f.doc['day'])==f.doc
        seen.append((output,kw['fence']))
        return {'financial_finalization':{'state':'SNAPSHOTS_COMPLETE','run_error':None}}
    with ExitStack() as stack:
        denied_io(stack);stack.enter_context(patch.object(cli,'load_config',return_value=f.cfg))
        stack.enter_context(patch.object(parent,'parent_run',side_effect=fake_parent))
        assert cli.main(f.args)==0
    assert seen==[(f.root/'report-20261025.json',f.root/'fence-20261025.json')]
    assert not (f.root/'data').exists()
