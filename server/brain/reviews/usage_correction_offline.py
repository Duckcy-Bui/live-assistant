"""Audit CPU của owner; chạy từ root checkout, không gọi mạng/key thật."""
import json, os, pathlib, sys
root=pathlib.Path('/home/duckcy/work/live-assistant').resolve()
blocked=[]
keys={pathlib.Path('/home/duckcy/.config/shopaikey')/x for x in ('key','live-assistant.key','live-assistant-brain.key')}
def audit(event,args):
    bad=False
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):
        bad=True
    elif event in ('open','sqlite3.connect') and args and isinstance(args[0],(str,bytes,os.PathLike)):
        p=pathlib.Path(os.fsdecode(args[0])).absolute()
        bad=p in keys or p==root/'data' or root/'data' in p.parents
    if bad:
        blocked.append(event)
        raise AssertionError('offline_io_forbidden:'+event)
sys.addaudithook(audit)
checkout=pathlib.Path(__file__).resolve().parents[3]
if pathlib.Path.cwd().resolve()!=checkout:
    raise SystemExit('run_from_own_checkout')
sys.path.insert(0,str(checkout))
import pytest
paths=['server/brain/test_usage_corrections.py','server/brain/test_probe_t540.py',
       *map(str,sorted(pathlib.Path('server/brain').glob('test_t540_*.py'))),
       *map(str,sorted(pathlib.Path('server/brain').glob('test_t570_*.py'))),
       'server/brain/test_runner_t570.py']
code=pytest.main(['-q','-p','no:cacheprovider',*paths])
print('OFFLINE_AUDIT',json.dumps({'blocked_attempts':blocked,'exit_code':code}))
sys.exit(code or bool(blocked))
