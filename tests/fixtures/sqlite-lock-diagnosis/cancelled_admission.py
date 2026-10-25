"""Barrier keeps actual reserve transaction open; cancellation+snapshot on WAL.

Only diagnostic sqlite factory in this process. The original ledger methods,
timeout, commits, cancellation callback and money assertions stay intact.
"""
import asyncio
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
sys.path.insert(0,str(root))
from server.brain.ledger import BudgetLedger
blocked=[]
def audit(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','subprocess.Popen'):
        blocked.append(event);raise RuntimeError('QA offline')
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        if any(p.is_relative_to(x) for x in (Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data'),root/'data')):
            blocked.append(event);raise RuntimeError('QA private')
sys.addaudithook(audit)
original=sqlite3.connect
entered=threading.Event();release=threading.Event();armed=False
holder={};events=[];errors=[]
class Connection(sqlite3.Connection):
    def execute(self,sql,*args,**kw):
        result=super().execute(sql,*args,**kw)
        if armed and sql.startswith('INSERT INTO request_clock'):
            holder.update(thread=threading.get_ident(),transaction=self.in_transaction,
                          operation='reserve._stamp_request; before commit/close')
            entered.set()
            if not release.wait(10):raise RuntimeError('QA release deadline')
        return result
def connect(*args,**kw):kw['factory']=Connection;return original(*args,**kw)
sqlite3.connect=connect

async def run():
    global armed
    loop=asyncio.get_running_loop()
    loop.set_exception_handler(lambda loop,context:errors.append({'message':context.get('message'),
        'exception':repr(context.get('exception'))}))
    with tempfile.TemporaryDirectory(prefix='qa-cancel-sqlite-') as temp:
        ledger=BudgetLedger(Path(temp)/'ledger.sqlite3')
        with ledger._connect() as c:
            settings=dict(journal_mode=c.execute('PRAGMA journal_mode').fetchone()[0],
                busy_timeout_ms=c.execute('PRAGMA busy_timeout').fetchone()[0],
                locking_mode=c.execute('PRAGMA locking_mode').fetchone()[0])
        for hedge in (False,True):
            for n in range(10):
                entered.clear();release.clear();armed=True
                rid=f'fixture-{hedge}-{n}'
                t=asyncio.create_task(ledger.reserve_hedge(rid,1) if hedge else ledger.reserve(rid,1))
                try:
                    async with asyncio.timeout(10):
                        while not entered.is_set():await asyncio.sleep(0)
                    t.cancel()
                    try:await t
                    except asyncio.CancelledError:pass
                    assert holder['transaction']
                    before=time.monotonic()
                    # Reader concurrent with a confirmed, uncommitted writer.
                    snap=ledger.snapshot()
                    event={'hedge':hedge,'iteration':n,'holder':dict(holder),'read_s':time.monotonic()-before,
                           'not_visible_before_commit':rid not in snap['requests']}
                    assert event['not_visible_before_commit']
                finally:
                    armed=False;release.set()
                    await asyncio.gather(t,return_exceptions=True)
                async with asyncio.timeout(10):
                    while True:
                        row=ledger.snapshot()['requests'].get(rid)
                        if row and row['status'] in ('unknown','final'):break
                        await asyncio.sleep(0)
                assert row=={'vnd':0.0 if hedge else 1.0,'status':'final' if hedge else 'unknown'},row
                event['after_callback']=row;events.append(event)
        return settings
try:settings=asyncio.run(run())
finally:
    out.write_text(json.dumps({'settings':locals().get('settings'),'events':events,
        'callback_errors':errors,'blocked_attempts':blocked},indent=2)+'\n')
assert len(events)==20 and not errors and not blocked
print('CANCELLED_ADMISSION 20 PASS')
