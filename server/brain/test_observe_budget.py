"""Cửa sổ trượt bằng clock giả; ledger SQLite thật, không API."""
import asyncio
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import unittest

from server.brain.ledger import BudgetLedger
from server.brain.observe_policy import ObservePolicy


class FakeClock:
    def __init__(self): self.now=10000.; self.epoch=1800000000.
    def mono(self): return self.now
    def wall(self): return self.epoch+self.now
    def advance(self,seconds): self.now+=seconds


class ObserveBudgetTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.clock=FakeClock(); self.policy=ObservePolicy()
        self.path=Path(self.tmp.name)/'ledger'
        self.ledger=BudgetLedger(self.path,clock=self.clock,observe_policy=self.policy,cap_vnd=20000)
    async def group(self,group_id,*,speak=False,unknown=False):
        self.assertTrue(self.ledger.begin_observe(group_id,self.policy))
        self.assertTrue(self.ledger.observe_frame(group_id,self.policy))
        self.assertTrue(await self.ledger.reserve_observe(group_id+'-llm',10,group_id,'llm',self.policy))
        if unknown:self.ledger.mark_unknown(group_id+'-llm')
        else:self.ledger.settle(group_id+'-llm',2)
        self.ledger.finish_observe_llm(group_id)
        if speak:
            self.assertTrue(await self.ledger.reserve_observe(group_id+'-tts',20,group_id,'tts',self.policy))
            if unknown:self.ledger.mark_unknown(group_id+'-tts')
            else:self.ledger.settle(group_id+'-tts',5)
        self.ledger.close_observe(group_id)

    async def test_view_boundary_12_and_sliding_hour(self):
        for i in range(12):
            await self.group(str(i))
            self.clock.advance(60)
        self.assertFalse(self.ledger.begin_observe('13',self.policy))
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['views'],12)
        self.clock.advance(3600-720-.01)
        self.assertFalse(self.ledger.begin_observe('13',self.policy))
        self.clock.advance(.01)
        self.assertTrue(self.ledger.begin_observe('13',self.policy))

    async def test_60_and_180_second_cooldowns(self):
        await self.group('a')
        self.clock.advance(59.99)
        self.assertFalse(self.ledger.begin_observe('b',self.policy))
        self.clock.advance(.01)
        await self.group('b',speak=True)
        self.clock.advance(179.99)
        self.assertFalse(self.ledger.begin_observe('c',self.policy))
        self.clock.advance(.01)
        await self.group('c')

    async def test_six_tts_and_count_from_actual_reservation_not_group_start(self):
        for i in range(6):
            self.assertTrue(self.ledger.begin_observe(str(i),self.policy))
            self.clock.advance(2)
            self.assertTrue(await self.ledger.reserve_observe('t'+str(i),20,str(i),'tts',self.policy))
            self.ledger.mark_unknown('t'+str(i)); self.ledger.close_observe(str(i))
            self.clock.advance(180)
        self.assertFalse(self.ledger.begin_observe('7',self.policy))
        self.clock.advance(3600-6*182)
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['speeches'],6)
        self.clock.advance(2)
        self.assertTrue(self.ledger.begin_observe('7',self.policy))

    async def test_frames_24_and_two_per_group_including_timeouts(self):
        for i in range(12):
            self.assertTrue(self.ledger.begin_observe(str(i),self.policy))
            self.assertTrue(self.ledger.observe_frame(str(i),self.policy))
            self.assertTrue(self.ledger.observe_frame(str(i),self.policy))
            self.assertFalse(self.ledger.observe_frame(str(i),self.policy))
            self.ledger.close_observe(str(i)); self.clock.advance(60)
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['frames'],24)

    async def test_400_includes_actual_holds_unknown_and_cancel(self):
        self.policy=replace(self.policy,observe_vnd=70)
        await self.group('a',speak=True,unknown=True) # 30 unknown
        self.clock.advance(180)
        self.assertFalse(self.ledger.begin_observe('b',self.policy)) # need 45, not just LLM 20
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['observe_vnd'],30)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],30)
        self.clock.advance(3420)
        self.assertTrue(self.ledger.begin_observe('b',self.policy))

    async def test_daily_hourly_admission_atomic_with_earmarked_tts(self):
        self.assertTrue(await self.ledger.reserve('dialogue',6956))
        self.assertFalse(self.ledger.begin_observe('a',self.policy))
        self.ledger.settle('dialogue',6955)
        self.assertTrue(self.ledger.begin_observe('a',self.policy))
        self.assertFalse(await self.ledger.reserve('other',.01))
        self.assertTrue(await self.ledger.reserve_observe('llm',10,'a','llm',self.policy))
        self.ledger.mark_unknown('llm')
        self.ledger.finish_observe_llm('a') # release unused 10, hold 25 TTS
        self.assertTrue(await self.ledger.reserve('other',10))
        self.ledger.close_observe('a') # release only never requested TTS, unknown 10 retained
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],20)
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['held_vnd'],0)

    async def test_restart_multiple_instances_and_race_share_counts_money(self):
        other=BudgetLedger(self.path,clock=self.clock,observe_policy=self.policy)
        results=await asyncio.gather(*(asyncio.to_thread((self.ledger if i%2 else other).begin_observe,
                                                        str(i),self.policy) for i in range(8)))
        self.assertEqual(sum(results),1)
        restarted=BudgetLedger(self.path,clock=self.clock,observe_policy=self.policy)
        self.assertEqual(restarted.observe_snapshot(self.policy)['views'],1)
        self.assertEqual(restarted.observe_snapshot(self.policy)['held_vnd'],45)
        self.assertFalse(restarted.begin_observe('new',self.policy))

    async def test_one_llm_and_tts_chain_cap_no_release_unknown(self):
        self.assertTrue(self.ledger.begin_observe('a',self.policy))
        self.assertFalse(await self.ledger.reserve_observe('too-big',21,'a','llm',self.policy))
        self.assertTrue(await self.ledger.reserve_observe('l',10,'a','llm',self.policy))
        self.assertFalse(await self.ledger.reserve_observe('l2',1,'a','llm',self.policy))
        self.ledger.mark_unknown('l'); self.ledger.finish_observe_llm('a')
        self.assertTrue(await self.ledger.reserve_observe('t',20,'a','tts',self.policy))
        self.ledger.mark_unknown('t')
        self.assertFalse(await self.ledger.reserve_observe('fallback',6,'a','tts',self.policy))
        self.assertTrue(await self.ledger.reserve_observe('fallback',5,'a','tts',self.policy))
        self.ledger.mark_unknown('fallback'); self.ledger.close_observe('a')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],35)
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['speeches'],1)

    async def test_settlement_over_reserve_records_full_cost_and_blocks_next(self):
        await self.group('a')
        self.ledger.settle('a-llm',500,'final')
        self.clock.advance(60)
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['observe_vnd'],500)
        self.assertFalse(self.ledger.begin_observe('b',self.policy))

    async def test_midnight_does_not_reset_hour_and_clock_rollback_fails_closed(self):
        self.ledger.day=lambda:'day1'
        await self.group('a',speak=True,unknown=True)
        self.ledger.day=lambda:'day2'
        self.assertEqual(self.ledger.snapshot()['total_vnd'],0)
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['observe_vnd'],30)
        self.clock.advance(-9000)
        self.assertFalse(self.ledger.begin_observe('b',self.policy))
        self.assertEqual(self.ledger.observe_snapshot(self.policy)['observe_vnd'],30)

    async def test_legacy_requests_unknown_timestamp_are_not_free_hour(self):
        legacy=Path(self.tmp.name)/'old'
        with closing(sqlite3.connect(legacy)) as conn, conn:
            conn.execute('CREATE TABLE requests(id TEXT PRIMARY KEY,day TEXT,reserved TEXT,amount TEXT,status TEXT,bucket TEXT)')
            conn.execute("INSERT INTO requests VALUES ('old','old-day','6990','6990','unknown',NULL)")
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute('SELECT 1')
        ledger=BudgetLedger(legacy,clock=self.clock,observe_policy=self.policy)
        self.assertFalse(ledger.begin_observe('a',self.policy))
        self.clock.advance(3600)
        self.assertTrue(ledger.begin_observe('a',self.policy))
