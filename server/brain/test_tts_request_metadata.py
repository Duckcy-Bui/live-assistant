"""Danh tính TTS/bucket chỉ dùng SQLite tạm, không gọi voice/HTTP."""
import asyncio
# Watchdog fixture cho Event/task/SQLite dưới tải; không phải hạn nghiệp vụ.
from server.brain.test_session import FIXTURE_TIMEOUT_S
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .ledger import BudgetLedger, TurnBudgetGate
from .cost_tracker import CostTracker, TrackedGate


class MetadataTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger=BudgetLedger(Path(self.tmp.name)/'actual.sqlite',cap_vnd=100)
        self.legacy=BudgetLedger(Path(self.tmp.name)/'legacy.sqlite',cap_vnd=100)
        self.bucket='fixture-sid:8:utt-8'

    async def test_admission_and_money_equal_legacy_before_after_promote(self):
        gate=TurnBudgetGate(self.ledger,self.bucket,40)
        async def reserve(rid,amount,*,spec=True,hedge=False):
            actual=await (gate.reserve_hedge(rid,amount) if hedge else gate.reserve(rid,amount))
            expected=await self.legacy.reserve(rid,amount,bucket=self.bucket if spec else None,bucket_cap=40)
            self.assertEqual(actual,expected)
            self.assertEqual(self.ledger.snapshot(),self.legacy.snapshot())
            return actual
        await reserve('draft',39)
        for ledger in (self.ledger,self.legacy):ledger.mark_unknown('draft')
        self.assertFalse(await reserve('over-cap',2))
        gate.promote()
        self.assertTrue(await reserve('final-tts',50,spec=False))
        self.assertFalse(await reserve('final-tts',0,spec=False))
        self.assertTrue(await reserve('promoted-hedge',11,spec=False,hedge=True))
        self.assertFalse(await reserve('day-denied',1,spec=False))
        self.assertTrue(await reserve('local-zero',0,spec=False))
        for ledger in (self.ledger,self.legacy):
            ledger.settle('final-tts',45,'final');ledger.settle('local-zero',0,'final')
        # Một gate nền khác chung bucket vẫn chỉ đếm phần từng bị trần nền kiểm.
        gate=TurnBudgetGate(self.ledger,self.bucket,40)
        self.assertTrue(await reserve('draft-rest',1))
        with self.ledger._connect() as conn:
            rows=conn.execute('SELECT id,bucket FROM requests').fetchall()
        self.assertTrue(rows)
        self.assertTrue(all(bucket==self.bucket for _,bucket in rows))

    async def test_deferred_hedge_keeps_bucket_after_promote(self):
        gate=TurnBudgetGate(self.ledger,self.bucket,40)
        await gate.reserve('primary',39)
        deferred=asyncio.Event()
        task=asyncio.create_task(gate.reserve_hedge('hedge',10,on_deferred=deferred.set))
        try:
            await asyncio.wait_for(deferred.wait(),FIXTURE_TIMEOUT_S)
            self.assertNotIn('hedge',self.ledger.snapshot()['requests'])
            gate.promote()
            self.assertTrue(await task)
        finally:
            if not task.done():task.cancel()
            await asyncio.gather(task,return_exceptions=True)
        with self.ledger._connect() as conn:
            self.assertEqual(conn.execute('SELECT bucket FROM requests WHERE id=?',('hedge',)).fetchone()[0],self.bucket)
        self.assertEqual(self.ledger.snapshot()['total_vnd'],49)

    async def test_legacy_database_rows_keep_old_bucket_admission(self):
        with self.ledger._connect() as conn:
            conn.execute("INSERT INTO requests VALUES ('legacy',?,'40','40','unknown',?)",
                         (self.ledger.day(),self.bucket))
        reopened=BudgetLedger(self.ledger.path,cap_vnd=100)
        gate=TurnBudgetGate(reopened,self.bucket,40)
        self.assertFalse(await gate.reserve('new-spec',1))
        gate.promote();self.assertTrue(await gate.reserve('new-final',1))

    async def test_tts_requests_pending_late_duplicate_and_zero_final(self):
        tracker=CostTracker(self.ledger,set(),3250)
        run=tracker.run(8)
        gate=TrackedGate(TurnBudgetGate(self.ledger,self.bucket,speculative=False),tracker,run,'tts')
        self.assertTrue(await gate.reserve('local',0))
        row=tracker.snapshot()['last']
        self.assertEqual(row['tts_requests'],[dict(request_id='local',engine='unknown',vnd=0,cost_status='reserved')])
        self.ledger.settle('local',0,'final')
        tracker.finish(run,promoted=True)
        tracker.touch(9)
        event=dict(type='voice.cost',tts_request_id='local',turn_id=8,engine='vieneu_local',vnd=0,cost_status='final')
        tracker.voice(event);tracker.voice(event)
        rows=tracker.snapshot(include_rows=True)['rows']
        self.assertEqual(rows[0]['tts_requests'],[dict(request_id='local',engine='vieneu_local',vnd=0,cost_status='final')])
        self.assertEqual(rows[1]['tts_requests'],[])
        with self.ledger._connect() as conn:
            self.assertEqual(conn.execute('SELECT bucket FROM requests WHERE id=?',('local',)).fetchone()[0],self.bucket)
        self.assertTrue(await gate.reserve('shop',3))
        self.ledger.mark_unknown('shop')
        tracker.voice(dict(type='voice.cost',tts_request_id='shop',turn_id=8,engine='openai',vnd=999,cost_status='estimated'))
        row=tracker.snapshot(turn=8)['last']
        self.assertEqual(row['tts_requests'][1],dict(request_id='shop',engine='openai',vnd=3,cost_status='unknown'))
        self.assertEqual(row['total_vnd'],3)
        self.assertEqual(row['tts_vnd'],sum(x['vnd'] for x in row['tts_requests']))
        # Refusals absent; legacy zero event remains visible without fabricating paid rows.
        self.assertFalse(await gate.reserve('denied',101))
        tracker.voice(dict(type='voice.cost',tts_request_id='piper-legacy',turn_id=8,engine='piper',vnd=0,cost_status='final'))
        row=tracker.snapshot(turn=8)['last']
        self.assertEqual([x['request_id'] for x in row['tts_requests']],['local','shop','piper-legacy'])
        self.assertEqual(tracker.snapshot()['session'],3)
