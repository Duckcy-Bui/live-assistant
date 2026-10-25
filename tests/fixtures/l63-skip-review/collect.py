"""Chỉ collect CPU, ghi danh sách node và skip; không chạy lịch hay I/O thật."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve()
OPT=sys.argv[3:] == ['--opt-in']
assert ROOT.name in ('laqa-l63-runner-5889e1d','laqa-l63-skip-f603d76')
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
blocked=[]


def audit(event,args):
    if event.startswith('socket.') or event=='subprocess.Popen':
        blocked.append(event);raise RuntimeError('offline_only')
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.path.abspath(os.fsdecode(args[0])))
        for q in (Path.home()/'.config/shopaikey',Path('/home/duckcy/work/live-assistant/data'),ROOT/'data'):
            if p==q or p.is_relative_to(q):
                blocked.append('private_file');raise RuntimeError('offline_only')


sys.addaudithook(audit)
import pytest


class Inventory:
    @pytest.hookimpl(trylast=True)
    def pytest_collection_modifyitems(self,session,config,items):
        nodes=sorted(i.nodeid for i in items)
        marked=sorted(i.nodeid for i in items if i.get_closest_marker('l63_schedule'))
        skipped={i.nodeid:[m.kwargs.get('reason') for m in i.iter_markers('skip')] for i in items if i.get_closest_marker('skip')}
        assert len(nodes)==len(set(nodes))
        result=dict(nodes=nodes,marked=marked,skipped=skipped,blocked_attempts=blocked,
                    inventory_sha256=hashlib.sha256(json.dumps(nodes,separators=(',',':')).encode()).hexdigest())
        OUT.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')


os.chdir(ROOT)
args=['-c',str(ROOT/'pytest.ini'),'--import-mode=importlib','-q','--collect-only',
      '-p','no:cacheprovider','server/brain']
if OPT:args.append('--run-l63-schedules')
rc=pytest.main(args,plugins=[Inventory()])
assert rc==0 and not blocked
