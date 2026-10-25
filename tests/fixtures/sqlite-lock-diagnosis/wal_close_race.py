"""Two threads race actual ledger.snapshot against last WAL writer close.

No production edits. One optional idle connection is a diagnostic control,
not a proposed runtime change. Temporary DB only; no provider/model/network.
"""
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time
import traceback

root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
n = int(sys.argv[3])
sys.path.insert(0,str(root))
from server.brain.ledger import BudgetLedger
blocked=[]
def audit(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','subprocess.Popen'):
        blocked.append(event);raise RuntimeError('QA offline only')
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        if any(p.is_relative_to(x) for x in [Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data'),root/'data']):
            blocked.append(event);raise RuntimeError('QA private file')
sys.addaudithook(audit)

results=[]
for keeper in (False,True):
    with tempfile.TemporaryDirectory(prefix='qa-wal-race-') as temp:
        ledger=BudgetLedger(Path(temp)/'ledger.sqlite3')
        anchor=sqlite3.connect(ledger.path,timeout=5) if keeper else None
        if anchor: anchor.execute('SELECT count(*) FROM requests').fetchall()
        with ledger._connect() as c:
            mode=c.execute('PRAGMA journal_mode').fetchone()[0]
            timeout=c.execute('PRAGMA busy_timeout').fetchone()[0]
            locking=c.execute('PRAGMA locking_mode').fetchone()[0]
        barrier=threading.Barrier(2,timeout=20)
        errors=[];times=[];active={};counts={'writer':0,'reader':0}
        def writer():
            try:
                for i in range(n):
                    with ledger._connect() as c:
                        c.execute('BEGIN IMMEDIATE')
                        # Change a row every iteration, not an ignored no-op INSERT.
                        c.execute("INSERT OR REPLACE INTO request_providers VALUES ('fixture','shopaikey',?)", (f'fixture-model-{i}',))
                        c.commit()
                        active.update(iteration=i,phase='about_to_close',thread=threading.get_ident())
                        barrier.wait()
                        # Context exit + close, unmodified production contextmanager.
                    active.update(phase='closed');counts['writer']+=1
                    barrier.wait()
            except BaseException as exc:
                errors.append({'side':'writer','type':type(exc).__name__,'message':str(exc),
                    'code':getattr(exc,'sqlite_errorcode',None),'name':getattr(exc,'sqlite_errorname',None),'traceback':traceback.format_exc()})
                barrier.abort()
        thread=threading.Thread(target=writer)
        start=time.monotonic();thread.start()
        try:
            for i in range(n):
                barrier.wait();at=time.monotonic()
                try: ledger.snapshot();counts['reader']+=1
                except sqlite3.Error as exc:
                    errors.append({'side':'snapshot','iteration':i,'type':type(exc).__name__,'message':str(exc),
                        'code':getattr(exc,'sqlite_errorcode',None),'name':getattr(exc,'sqlite_errorname',None),
                        'active_writer':dict(active),'seconds':time.monotonic()-at})
                times.append(time.monotonic()-at)
                barrier.wait()
        except threading.BrokenBarrierError: pass
        finally:
            thread.join(timeout=25)
            assert not thread.is_alive()
            if anchor:anchor.close()
        results.append({'keeper':keeper,'journal_mode':mode,'busy_timeout_ms':timeout,'locking_mode':locking,
            'iterations':n,'counts':counts,'seconds':time.monotonic()-start,'errors':errors,
            'max_snapshot_s':max(times,default=0),'unique_db_per_scenario':True})
        print(json.dumps(results[-1]),flush=True)
out.write_text(json.dumps({'sqlite_version':sqlite3.sqlite_version,'results':results,'blocked_attempts':blocked},indent=2)+'\n')
