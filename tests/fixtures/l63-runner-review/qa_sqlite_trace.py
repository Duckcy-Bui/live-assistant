"""Lặp đúng ca vision bằng SQLite tạm, chỉ ghi loại SQL/thread/thời gian."""
from collections import Counter
import itertools
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
import unittest
import asyncio

from server.brain.test_vision_context import VisionContextTests
import server.brain.test_vision_context as vision_source
assert Path(vision_source.__file__).resolve().parents[2]==Path(os.environ['QA_L63_PEER_ROOT'])


def test_no_ack_repeated_with_connection_trace(monkeypatch):
    events=[]
    serial=itertools.count()
    original=sqlite3.connect
    class Connection(sqlite3.Connection):
        def __init__(self,*args,**kwargs):
            self.number=next(serial)
            super().__init__(*args,**kwargs)
        def execute(self,sql,*args,**kwargs):
            start=time.monotonic()
            event=dict(conn=self.number,thread=threading.get_ident(),op=sql.split()[0],
                       sql=sql if sql in ('BEGIN IMMEDIATE','PRAGMA journal_mode=WAL') else sql.split(' ')[0],
                       start=start)
            events.append(event)
            try:return super().execute(sql,*args,**kwargs)
            except sqlite3.Error as e:
                event.update(error=type(e).__name__,code=getattr(e,'sqlite_errorname',None))
                raise
            finally:event['end']=time.monotonic()
        def close(self):
            event=dict(conn=self.number,thread=threading.get_ident(),op='close',start=time.monotonic())
            events.append(event)
            try:return super().close()
            finally:event['end']=time.monotonic()
    def connect(*args,**kwargs):
        kwargs.setdefault('factory',Connection)
        return original(*args,**kwargs)
    monkeypatch.setattr(sqlite3,'connect',connect)
    results=[]
    for n in range(40):
        start=time.monotonic()
        case=VisionContextTests('test_no_ack_drops_cached_a_then_valid_unchanged_restores_image')
        result=unittest.TestResult()
        case.run(result)
        results.append(dict(iteration=n,passed=result.wasSuccessful(),errors=len(result.errors),
                            failures=len(result.failures),seconds=time.monotonic()-start))
        if not result.wasSuccessful():break
    root=Path(os.environ['QA_SQLITE_TRACE_OUT'])
    root.mkdir(parents=True,exist_ok=True)
    summary=dict(iterations=results,connections=next(serial),statements=len(events),
                 errors=[e for e in events if 'error' in e],
                 slow=[e for e in events if e['end']-e['start']>.05],
                 max_sql_s=max(e['end']-e['start'] for e in events),
                 threads=len({e['thread'] for e in events}))
    (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (root/'trace.json').write_text(json.dumps(events,indent=2)+'\n')
    assert all(x['passed'] for x in results),summary


def test_temp_wal_snapshot_overlaps_real_reserve_worker(tmp_path):
    from server.brain.ledger import BudgetLedger
    ledger=BudgetLedger(tmp_path/'ledger.db',20000)
    read_count=0
    errors=[]
    async def run():
        nonlocal read_count
        for n in range(300):
            task=asyncio.create_task(ledger.reserve('fixture-'+str(n),1))
            try:
                while not task.done():
                    ledger.snapshot()
                    read_count+=1
                    await asyncio.sleep(0)
                assert await task
                ledger.settle('fixture-'+str(n),0,'final')
            except sqlite3.Error as e:
                errors.append(dict(iteration=n,error=type(e).__name__,code=getattr(e,'sqlite_errorname',None)))
                await asyncio.gather(task,return_exceptions=True)
                break
    asyncio.run(run())
    result=dict(reservations=len(ledger.snapshot()['requests']),snapshots=read_count,errors=errors)
    (Path(os.environ['QA_SQLITE_TRACE_OUT'])/'overlap.json').write_text(json.dumps(result,indent=2)+'\n')
    assert not errors,result
