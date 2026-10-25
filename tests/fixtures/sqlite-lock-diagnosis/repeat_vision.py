"""Diagnostic only: unchanged unittest cases, SQL metadata, no bound values."""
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
import unittest

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
REPEATS = int(sys.argv[3])
ONLY = sys.argv[4] if len(sys.argv) > 4 else None
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
OUT.mkdir(parents=True, exist_ok=False)
private = [Path('/home/duckcy/.config/shopaikey'), Path('/home/duckcy/work/live-assistant/data'), ROOT/'data']
blocked = []
def audit(event, args):
    deny = event in {'socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto'}
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        p = Path(os.fsdecode(args[0])).absolute()
        deny = any(p == x or p.is_relative_to(x) for x in private)
    if event == 'subprocess.Popen': deny = Path(os.fsdecode(args[0])).name != 'git'
    if deny:
        blocked.append(event)
        raise RuntimeError('QA forbidden real I/O')
sys.addaudithook(audit)
from server.brain.test_vision_context import VisionContextTests
from server.brain import ledger as ledger_module
assert Path(ledger_module.__file__).resolve().is_relative_to(ROOT)

serial = itertools.count()
lock = threading.RLock()
events = []
connections = {}
current_case = None
original = sqlite3.connect

def source():
    return [{'file':str(Path(x.filename).relative_to(ROOT)), 'line':x.lineno, 'fn':x.name}
            for x in reversed(traceback.extract_stack()) if str(x.filename).startswith(str(ROOT))][:7]

def begin(c, op):
    with lock:
        item = {'seq':len(events), 'pid':os.getpid(), 'thread':threading.get_ident(),
                'conn':c.number, 'db':c.db, 'case':current_case,
                'op':op, 'start':time.monotonic(), 'transaction_before':c.in_transaction,
                'source':source()}
        events.append(item)
        c.active = item['seq']
        return item

def finish(c, item, exc=None):
    with lock:
        item['end'] = time.monotonic()
        try: item['transaction_after'] = c.in_transaction
        except sqlite3.Error: item['transaction_after'] = None
        c.active = None
        if exc:
            item.update(error=type(exc).__name__, message=str(exc),
                        sqlite_errorcode=getattr(exc,'sqlite_errorcode',None),
                        sqlite_errorname=getattr(exc,'sqlite_errorname',None))
            item['other_connections'] = [dict(conn=n, db=v.db, opened=v.opened, active=v.active,
                    in_transaction=safe_transaction(v)) for n,v in connections.items() if n != c.number and v.opened]

def safe_transaction(c):
    try: return c.in_transaction
    except sqlite3.Error: return None

class Connection(sqlite3.Connection):
    def __init__(self, database, *args, **kw):
        self.number = next(serial)
        self.db = str(Path(database).resolve())
        assert Path(self.db).is_relative_to(ROOT/'server/brain'), self.db
        self.opened = False; self.active = None
        super().__init__(database, *args, **kw)
        self.opened = True
        with lock: connections[self.number] = self
        item = begin(self,'CONNECT'); finish(self,item)
        item['timeout_s'] = kw.get('timeout',5)
    def execute(self, sql, *args, **kwargs):
        # Only SQL structure, never expanded bindings / transcript / keys.
        op = ' '.join(sql.split()[:4])
        item = begin(self,op)
        try:
            result = super().execute(sql,*args,**kwargs)
        except BaseException as exc:
            finish(self,item,exc); raise
        finish(self,item)
        return result
    def __exit__(self,*args):
        item = begin(self,'CONTEXT_EXIT_COMMIT_OR_ROLLBACK')
        try: result = super().__exit__(*args)
        except BaseException as exc:
            finish(self,item,exc); raise
        finish(self,item); return result
    def close(self):
        item = begin(self,'CLOSE')
        try: result = super().close()
        except BaseException as exc:
            finish(self,item,exc); raise
        self.opened = False
        finish(self,item); return result

def connect(*args,**kwargs):
    assert kwargs.get('factory',Connection) is Connection
    kwargs['factory'] = Connection
    return original(*args,**kwargs)

sqlite3.connect = connect
cases = unittest.defaultTestLoader.getTestCaseNames(VisionContextTests)
if ONLY: cases = [x for x in cases if x == ONLY]
assert cases
results = []
started = time.monotonic()
try:
    for n in range(REPEATS):
        for name in cases:
            current_case = f'{n}:{name}'
            t = time.monotonic()
            result = unittest.TestResult()
            VisionContextTests(name).run(result)
            results.append({'iteration':n,'name':name,'success':result.wasSuccessful(),
                'seconds':time.monotonic()-t,'errors':[s for _,s in result.errors],
                'failures':[s for _,s in result.failures],
                'open_connections_after_case':[k for k,v in connections.items() if v.opened]})
            if not result.wasSuccessful():
                print(json.dumps(results[-1]),flush=True)
        print(f'REPEAT {n+1}/{REPEATS}',flush=True)
finally:
    summary = {'root':str(ROOT),'seconds':time.monotonic()-started,'pid':os.getpid(),
        'repeats':REPEATS,'selected_methods':cases,'results':results,'events':len(events),
        'connections':len(connections),'dbs':len({v.db for v in connections.values()}),
        'threads':len({e['thread'] for e in events}),
        'sqlite_errors':[e for e in events if 'error' in e],
        'unclosed':[k for k,v in connections.items() if v.opened],
        'max_operation_s':max((e.get('end',e['start'])-e['start'] for e in events),default=0),
        'blocked_attempts':blocked}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (OUT/'trace.json').write_text(json.dumps(events,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('results','sqlite_errors')}),flush=True)
raise SystemExit(0 if all(x['success'] for x in results) and not blocked else 1)
