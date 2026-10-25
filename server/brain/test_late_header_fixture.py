"""Đảo thứ tự bằng Event; không dựa vào CPU phải chạy xong trong N lần sleep(0)."""
import asyncio
from pathlib import Path
import unittest

from server.brain import test_late_headers as fixtures
from server.brain.providers import ProviderError
from server.brain.test_after_text_deadline import until


class FixtureOrderingTests(unittest.IsolatedAsyncioTestCase):
    async def test_request_barrier_waits_for_delayed_first_text_timer(self):
        f = fixtures.LateHeadersTests('test_no_header_at_thirty_keeps_full_unknown')
        await f.asyncSetUp()
        entered, release = asyncio.Event(), asyncio.Event()
        original = f.clock.sleep

        async def delayed(seconds):
            if seconds == 8:
                entered.set()
                await release.wait()
            await original(seconds)

        f.clock.sleep = delayed
        try:
            task = f.generate()
            await fixtures.fixture_deadline(entered.wait())
            self.assertEqual(f.calls, [], 'Không công bố request trước khi timer sẵn sàng')
            self.assertEqual(f.clock.now, 0)
            release.set()
            await until(lambda: len(f.calls) == 1)
            self.assertTrue(any(at == 8 and not waiter.done() for at, waiter in f.clock.waiters))
            await f.step(8.01)
            with self.assertRaisesRegex(ProviderError, '^first_text_timeout$'):
                await fixtures.fixture_deadline(task)
            await f.step(30.01)
            await fixtures.fixture_deadline(f.engine.wait_drained())
            self.assertEqual(f.ends()[0]['outcome'], 'header_timeout')
            self.assertEqual(f.ledger.snapshot()['unknown_vnd'], 20)
        finally:
            release.set()
            await fixtures.fixture_deadline(f.asyncTearDown())

    async def test_wall_deadline_cancels_test_and_cleanup_drains_mock(self):
        f = fixtures.LateHeadersTests('test_no_header_at_thirty_keeps_full_unknown')
        await f.asyncSetUp()
        stopped = asyncio.Event()
        task = f.generate()
        await until(lambda: len(f.calls) == 1)

        async def hung_assertion():
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        try:
            with self.assertRaises(TimeoutError):
                await fixtures.fixture_deadline(hung_assertion(), .01)
            self.assertTrue(stopped.is_set())
        finally:
            await fixtures.fixture_deadline(f.asyncTearDown())
        self.assertTrue(task.done())
        self.assertFalse(f.engine.pending)
        self.assertTrue(f.provider_closed)
        self.assertTrue(f.client.is_closed)
        self.assertFalse(Path(f.tmp.name).exists())
