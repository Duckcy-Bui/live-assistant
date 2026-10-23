"""T5.85 log cuối phiên: clock/HTTP giả, engine/provider/parser/SQLite thật."""
import asyncio
import json
import unittest

from .drain_summary import DrainSummary
from . import test_late_headers as fixtures
from .test_after_text_deadline import until


class DrainSummaryTests(unittest.IsolatedAsyncioTestCase):
    generate = fixtures.LateHeadersTests.generate
    step = fixtures.LateHeadersTests.step
    headers_and_eof = fixtures.LateHeadersTests.headers_and_eof
    asyncTearDown = fixtures.LateHeadersTests.asyncTearDown
    async def asyncSetUp(self):
        await fixtures.LateHeadersTests.asyncSetUp(self)
        self.lines = []
        self.summary = DrainSummary(self.engine, 'fixture-session', self.lines.append)
        def record(event):
            self.events.append(event)
            self.summary.record(event)
        self.engine.trace = record

    async def test_summary_pending_then_late_usage_known_once(self):
        task = self.generate()
        await until(lambda: len(self.calls) == 1)
        await self.step(8.01)
        await asyncio.gather(task, return_exceptions=True)
        done = self.summary.finish(set(), 'session_stop')
        self.assertEqual(self.lines[-1]['reserved'], 1)
        self.assertEqual(self.lines[-1]['pending'], 1)
        self.assertFalse(self.lines[-1]['llm_clean'])
        await self.step(10)
        self.headers_and_eof(0)
        await done
        self.assertEqual(self.lines[-1]['late_header_attempts'], 1)
        self.assertEqual(self.lines[-1]['recovered_known'], 1)
        self.assertEqual(self.lines[-1]['late_header_recovered_known'], 1)
        self.assertEqual(self.lines[-1]['unknown'], 0)
        self.assertTrue(self.lines[-1]['llm_clean'])
        self.assertIs(self.summary.finish(set(), 'session_close'), done)
        self.assertEqual(len(self.lines), 2)

    async def test_summary_header_timeout_unknown_is_finished_not_free(self):
        task = self.generate()
        await until(lambda: len(self.calls) == 1)
        await self.step(8.01)
        await asyncio.gather(task, return_exceptions=True)
        done = self.summary.finish(set(), 'session_stop')
        await self.step(30.01)
        await done
        row = self.lines[-1]
        self.assertEqual((row['unknown'], row['reserved'], row['pending']), (1, 0, 0))
        self.assertEqual(row['recovered_known'], 0)
        self.assertTrue(row['llm_clean'])
        self.assertGreater(self.ledger.snapshot()['unknown_vnd'], 0)

    async def test_pool_full_dedup_and_unsent_zero_not_recovered(self):
        await self.ledger.reserve('sent', 20)
        self.ledger.mark_unknown('sent')
        await self.ledger.reserve('unsent', 20)
        self.ledger.settle('unsent', 0, 'final')
        events = [dict(type='attempt_start', attempt_id='sent'),
                  dict(type='drain_warning', attempt_id='sent', reason='pool_full'),
                  dict(type='attempt_end', attempt_id='sent', outcome='pool_full'),
                  dict(type='attempt_end', attempt_id='unsent', outcome='cancelled_before_send')]
        for event in events * 2:
            self.summary.record(event)
        await self.summary.finish(set(), 'session_stop')
        row = self.lines[-1]
        self.assertEqual((row['attempts_sent'], row['unknown'], row['pool_full']), (1, 1, 1))
        self.assertEqual(row['recovered_known'], 0)
        self.assertTrue(row['llm_clean'])

    async def test_no_contents_and_new_cohort_not_in_old_summary(self):
        old = self.summary.finish(set(), 'session_stop')
        self.summary.record(dict(type='attempt_start', attempt_id='new', prompt='PRIVATE'))
        await old
        self.assertEqual(self.lines[-1]['attempts_sent'], 0)
        with self.assertLogs(DrainSummary.__module__, level='INFO') as logs:
            DrainSummary._log(self.lines[-1])
        self.assertIn('LLM_DRAIN_SUMMARY', logs.output[0])
        self.assertNotIn('PRIVATE', logs.output[0])
        self.assertEqual(json.loads(logs.output[0].split('LLM_DRAIN_SUMMARY ', 1)[1])['scope'],
                         'llm_session_cohort')

