"""One diagnostic brain suite. Trace metadata only; no production edits."""
import collections
import itertools
import json
import os
from pathlib import Path
import sqlite3
import sys
import threading
import time
import traceback
import weakref
import faulthandler
import signal
from urllib.parse import unquote,urlparse

ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve()
OUT.mkdir(exist_ok=False)
faulthandler.register(signal.SIGUSR1,file=sys.stderr,all_threads=True)
faulthandler.dump_traceback_later(120,repeat=True,file=sys.stderr)
os.chdir(ROOT);sys.path.insert(0,str(ROOT))
blocked=[]
private=[Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data'),ROOT/'data']
opening=threading.local();original_open=os.open
def open_at(path,flags,mode=0o777,*,dir_fd=None):
    previous=getattr(opening,'path',None)
    try:
        p=Path(os.fsdecode(path))
        if not p.is_absolute() and dir_fd is not None:
            p=Path(os.readlink('/proc/self/fd/'+str(dir_fd)))/p
        opening.path=p.absolute()
        return original_open(path,flags,mode,dir_fd=dir_fd)
    finally:opening.path=previous
os.open=open_at
def dbpath(value):
    value=os.fsdecode(value)
    if value==':memory:':return value
    return str(Path(unquote(urlparse(value).path) if value.startswith('file:') else value).absolute())
def audit(event,args):
    deny=False
    if event in ('open','sqlite3.connect') and isinstance(args[0],(str,bytes,os.PathLike)):
        p=(getattr(opening,'path',None) if event=='open' else None) or Path(dbpath(args[0]))
        deny=any(p==x or p.is_relative_to(x) for x in private)
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):deny=True
    if event=='subprocess.Popen':deny=Path(os.fsdecode(args[0])).name=='adb'
    if deny:blocked.append(event);raise RuntimeError('QA offline private I/O')
sys.addaudithook(audit)
# Real rmtree(dir_fd) resolution regression: nested fixture/data is allowed,
# even though ROOT/data remains denied. No real/shared data is opened.
import tempfile
with tempfile.TemporaryDirectory(prefix='qa-guard-selftest-',dir=ROOT/'server/brain') as temp:
    Path(temp,'data').mkdir()
    Path(temp,'data','fixture').write_text('fixture')
print('QA_DIRFD_SELFTEST PASS',flush=True)

current={'nodeid':None,'phase':None}
serial=itertools.count();states={};dbowners=collections.defaultdict(set)
ring=collections.deque(maxlen=6000);errors=[];connection_count=0;operation_count=0
guard=threading.RLock();original=sqlite3.connect
def caller():
    frame=sys._getframe(2);result=[]
    while frame is not None and len(result)<6:
        file=frame.f_code.co_filename
        if file.startswith(str(ROOT)):
            result.append({'file':str(Path(file).relative_to(ROOT)),'fn':frame.f_code.co_name,'line':frame.f_lineno})
        frame=frame.f_back
    return result
def gc_done(number):
    with guard:
        s=states.get(number)
        if s and s['open']:s.update(open=False,closed_by='gc',end=time.monotonic())
def start(c,op):
    global operation_count
    t=time.monotonic()
    with guard:
        operation_count+=1
        ev={'number':c.number,'db':c.db,'pid':os.getpid(),'thread':threading.get_ident(),
            'case':dict(current),'op':op,'start':t,'caller':caller(),'tx_before':c.in_transaction}
        ring.append(ev);states[c.number].update(active=op,start=t,thread=threading.get_ident(),
            transaction=c.in_transaction,caller=ev['caller'])
        return ev
def end(c,ev,exc=None):
    t=time.monotonic()
    try:tx=c.in_transaction
    except sqlite3.Error:tx=None
    with guard:
        ev.update(end=t,tx_after=tx)
        states[c.number].update(active=None,transaction=tx)
        if exc is not None:
            ev.update(error=type(exc).__name__,message=str(exc),code=getattr(exc,'sqlite_errorcode',None),
                name=getattr(exc,'sqlite_errorname',None))
            errors.append({'event':dict(ev),'open_connections':{str(k):dict(v) for k,v in states.items() if v['open']},
                'prior_events':list(ring),'thread_stacks':{
                    str(k):[{'file':x.filename,'line':x.lineno,'fn':x.name} for x in traceback.extract_stack(v)]
                    for k,v in sys._current_frames().items()}})
            with (OUT/'sqlite-errors-live.jsonl').open('a') as f:
                f.write(json.dumps(errors[-1])+'\n');f.flush()
class Connection(sqlite3.Connection):
    def __init__(self,*args,**kw):
        global connection_count
        self.number=next(serial);self.db=dbpath(args[0]);super().__init__(*args,**kw)
        with guard:
            connection_count+=1;dbowners[self.db].add(str(current['nodeid']))
            states[self.number]={'db':self.db,'open':True,'owner':dict(current),'thread':threading.get_ident(),
                'timeout_s':kw.get('timeout',5),'start':time.monotonic(),'caller':caller(),'transaction':False,'active':None}
        weakref.finalize(self,gc_done,self.number)
    def execute(self,sql,*args,**kw):
        ev=start(self,' '.join(sql.split()[:4]))
        try:r=super().execute(sql,*args,**kw)
        except BaseException as exc:end(self,ev,exc);raise
        end(self,ev);return r
    def __exit__(self,*args):
        ev=start(self,'COMMIT_OR_ROLLBACK')
        try:r=super().__exit__(*args)
        except BaseException as exc:end(self,ev,exc);raise
        end(self,ev);return r
    def close(self):
        ev=start(self,'CLOSE')
        try:r=super().close()
        except BaseException as exc:end(self,ev,exc);raise
        with guard:states[self.number].update(open=False,closed_by='explicit')
        end(self,ev);return r
def connect(*args,**kw):
    if 'factory' not in kw:kw['factory']=Connection
    return original(*args,**kw)
sqlite3.connect=connect
import pytest
class Plugin:
    def pytest_runtest_logstart(self,nodeid,location):
        current.update(nodeid=nodeid,phase='start')
        with (OUT/'nodes-live.jsonl').open('a') as f:f.write(json.dumps({'nodeid':nodeid,'event':'start','mono':time.monotonic()})+'\n')
    def pytest_runtest_logreport(self,report):
        current.update(phase=report.when)
        with (OUT/'nodes-live.jsonl').open('a') as f:f.write(json.dumps({'nodeid':report.nodeid,'event':report.when,'outcome':report.outcome,'seconds':report.duration,'report_type':type(report).__name__})+'\n')
        if report.failed:
            with (OUT/'failures.jsonl').open('a') as f:f.write(json.dumps({'nodeid':report.nodeid,'when':report.when,
                'report_type':type(report).__name__,'seconds':report.duration,'longrepr':str(report.longrepr)},ensure_ascii=False)+'\n')
    def pytest_runtest_logfinish(self,nodeid,location):current.update(phase='finished')
started=time.monotonic();code=2
try:
    code=int(pytest.main(['-c',str(ROOT/'pytest.ini'),'-q','-p','no:cacheprovider','-rf','-m','not gpu',
        'server/brain','--basetemp=/tmp/qa-sql-full-base','--junitxml='+str(OUT/'junit.xml')],plugins=[Plugin()]))
finally:
    faulthandler.cancel_dump_traceback_later()
    summary={'root':str(ROOT),'exit_code':code,'seconds':time.monotonic()-started,'sqlite_version':sqlite3.sqlite_version,
        'connections':connection_count,'operations':operation_count,'database_count':len(dbowners),
        'db_owners':{k:sorted(v) for k,v in dbowners.items()},'connection_states':states,
        'sqlite_errors':errors,'blocked_attempts':blocked}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (OUT/'tail-trace.json').write_text(json.dumps(list(ring),indent=2)+'\n')
    print('QA_SQLITE_AUDIT='+json.dumps({k:v for k,v in summary.items() if k not in ('db_owners','connection_states','sqlite_errors')}))
raise SystemExit(code)
