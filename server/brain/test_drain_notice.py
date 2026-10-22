"""Throttling notice theo clock giả, không sleep 60s và không API."""
import asyncio
import unittest
from server.brain import test_session as fixtures
from server.brain.test_observe_budget import FakeClock


class DrainNoticeTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.SessionTests.setUp
    asyncSetUp=fixtures.SessionTests.asyncSetUp
    asyncTearDown=fixtures.SessionTests.asyncTearDown

    async def test_warnings_all_logged_notices_at_most_one_per_60_seconds(self):
        clock=FakeClock(); self.ledger.clock=clock
        warning={'type':'drain_warning','level':'WARNING','reason':'pool_full','model':'fixture','attempt_id':'id'}
        for _ in range(5): self.engine.trace(warning)
        await asyncio.sleep(0)
        notices=lambda:[m for m in self.ctx.messages if m.get('code')=='llm_drain_incomplete']
        self.assertEqual(len(notices()),1)
        clock.advance(59.999); self.engine.trace(warning); await asyncio.sleep(0)
        self.assertEqual(len(notices()),1)
        clock.advance(.001); self.engine.trace(warning); await asyncio.sleep(0)
        self.assertEqual(len(notices()),2)
        self.assertEqual(sum(e['type']=='drain_warning' for e in self.traces),7)
