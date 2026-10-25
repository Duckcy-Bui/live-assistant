"""Chạy checker đã ghim trong checkout QA, chặn key/client/provider/ledger/socket."""
from pathlib import Path
import sys,os,json,runpy
from unittest.mock import patch

OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
ROOT=OWN/'.scratch/q11-no-header-65854e51'
MAIN=Path('/home/duckcy/work/live-assistant')
EVIDENCE='server/brain/reviews/Q11-NO-HEADER-EVIDENCE.json'
expected=json.loads((ROOT/EVIDENCE).read_bytes())
allowed={MAIN/p for p in expected['artifacts']}
blocked=[]
def audit(event,args):
    bad=event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg','sqlite3.connect')
    if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        bad=bad or p.is_relative_to(Path.home()/'.config/shopaikey')
        if p.is_relative_to(MAIN/'data'):bad=bad or p not in allowed
        mode=args[1] if len(args)>1 else None;flags=args[2] if len(args)>2 else 0
        writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)))
        if writing:bad=bad or not p.is_relative_to(OWN)
    if event=='subprocess.Popen':
        cmd=args[1];bad=bad or not isinstance(cmd,(list,tuple)) or Path(str(cmd[0])).name!='git' or not any(x in cmd for x in ('rev-parse','show'))
    if bad:blocked.append(event);raise AssertionError('QA_forbidden_IO')
sys.addaudithook(audit);sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
import httpx
from server.brain import async_provider,runtime,ledger
with patch.object(httpx,'Client',side_effect=AssertionError('No HTTP client')),patch.object(httpx,'AsyncClient',side_effect=AssertionError('No HTTP client')),patch.object(async_provider,'AsyncProvider',side_effect=AssertionError('No provider')),patch.object(runtime,'RuntimeFactory',side_effect=AssertionError('No runtime')),patch.object(ledger,'BudgetLedger',side_effect=AssertionError('No ledger')):
    runpy.run_module('server.brain.reviews.check_q11_no_header_offline',run_name='__main__')
actual=json.loads((ROOT/EVIDENCE).read_bytes())
assert actual['source_revision']=='65854e5131086b3b1326459fc664d181978def70'
assert {k:v for k,v in actual.items() if k!='source_revision'}=={k:v for k,v in expected.items() if k!='source_revision'}
assert not blocked
print(json.dumps(dict(state='OWNER_CHECKER_REBUILT_MATCH_EXCEPT_EXPECTED_REVIEW_REVISION',blocked_io=blocked,source_revision=actual['source_revision'])))
