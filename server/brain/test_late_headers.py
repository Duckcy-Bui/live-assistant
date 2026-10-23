"""T5.85: HTTP giả, engine/provider/parser/ledger thật, đồng hồ nghiệp vụ giả."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import tomllib
import unittest

import httpx

from .async_provider import AsyncProvider
from .config import parse_config, ConfigError
from .engine import BrainEngine, Policy
from .ledger import BudgetLedger
from .providers import ProviderError
from .test_after_text_deadline import QueuedSSE, until
from .test_cancel_cost import start, text
from .test_runtime import RATES, MODEL
from .testing_timers import ManualTimers


class LateHeadersTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.ledger = BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3')
        self.clock = ManualTimers()
        self.calls, self.tasks, self.events, self.output = [], [], [], []
        self.provider_closed = False

        async def response(request):
            row = {'gate': asyncio.Event(), 'body': QueuedSSE(), 'cancelled': False, 'returned': False}
            row['body'].send(start(input_tokens=100, output_tokens=0))
            self.calls.append(row)
            try:
                await row['gate'].wait()
            except asyncio.CancelledError:
                row['cancelled'] = True
                raise
            row['returned'] = True
            return httpx.Response(200, headers={'content-type': 'text/event-stream'}, stream=row['body'])

        self.client = httpx.AsyncClient(transport=httpx.MockTransport(response))
        self.provider = AsyncProvider(client=self.client, key_reader=lambda: 'fixture-only',
            timeout_factory=self.clock.timeout, monotonic=self.clock.monotonic)
        original_close = self.provider.aclose
        async def close():
            self.provider_closed = True
            await original_close()
        self.provider.aclose = close
        self.engine = BrainEngine(self.provider, self.ledger, RATES,
            Policy(collect_late_headers=True, hedge_enabled=False), timers=self.clock, trace=self.events.append)

    async def asyncTearDown(self):
        for task in self.tasks:
            if not task.done(): task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        for row in self.calls:
            row['gate'].set()
            row['body'].finish()
        for _ in range(30): await asyncio.sleep(0)
        self.clock.advance(1000)
        await self.engine.wait_drained()
        await self.engine.aclose()
        await self.client.aclose()
        self.tmp.cleanup()

    def generate(self, **kwargs):
        async def deliver(value): self.output.append(value)
        task = asyncio.create_task(self.engine.generate('fixture', on_text=deliver, **kwargs))
        self.tasks.append(task)
        return task

    async def step(self, t):
        self.clock.advance(t-self.clock.now)
        for _ in range(50): await asyncio.sleep(0)

    def headers_and_eof(self, index, value='Chữ fixture muộn.'):
        row = self.calls[index]
        row['body'].send(text(value)); row['body'].finish(); row['gate'].set()

    def ends(self): return [e for e in self.events if e['type']=='attempt_end']

    async def test_off_still_times_out_header_at_eight(self):
        task = self.generate(policy=replace(self.engine.policy, collect_late_headers=False))
        await until(lambda: len(self.calls)==1)
        await self.step(8.01)
        with self.assertRaises(ProviderError): await task
        await self.engine.wait_drained()
        self.assertEqual(self.ends()[0]['outcome'], 'header_timeout')
        self.assertTrue(self.calls[0]['cancelled'])
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 20)

    async def test_user_error_at_eight_but_close_waits_for_usage_at_ten(self):
        task = self.generate()
        await until(lambda: len(self.calls)==1)
        await self.step(8.01)
        with self.assertRaisesRegex(ProviderError, '^first_text_timeout$'): await task
        self.assertEqual(len(self.engine.draining), 1)
        self.assertFalse(self.calls[0]['cancelled'])
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 20)
        await self.engine.aclose()
        self.assertFalse(self.provider_closed)
        await self.step(10)
        self.headers_and_eof(0)
        await self.engine.wait_drained()
        await self.engine._close_task
        self.assertTrue(self.provider_closed)
        self.assertFalse(self.output)
        self.assertEqual(self.ends()[0]['outcome'], 'complete')
        self.assertEqual(self.ends()[0]['header_ms'], 10000)
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 0)
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'], 2.22625)

    async def test_hedge_wins_before_eight_loser_gets_header_after_eight(self):
        task = self.generate(policy=replace(self.engine.policy, hedge_enabled=True))
        await until(lambda: len(self.calls)==1)
        await self.step(3.9)
        await until(lambda: len(self.calls)==2)
        await self.step(4.1)
        self.headers_and_eof(1, 'Câu thắng.')
        result = await task
        self.assertEqual(result.text, 'Câu thắng.')
        self.assertEqual(len(self.engine.draining), 1)
        # Lượt mới không chờ loser nhận header.
        next_turn = self.generate()
        await until(lambda: len(self.calls)==3)
        self.headers_and_eof(2, 'Lượt mới.')
        self.assertEqual((await next_turn).text, 'Lượt mới.')
        await self.step(10)
        self.assertFalse(self.calls[0]['cancelled'])
        self.headers_and_eof(0)
        await self.engine.wait_drained()
        self.assertEqual(self.output, ['Câu thắng.', 'Lượt mới.'])
        loser = next(e for e in self.ends() if e.get('discard_reason')=='hedge_lost')
        self.assertEqual(loser['outcome'], 'complete')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 0)

    async def test_cancelled_generation_collects_late_usage_without_output(self):
        task = self.generate()
        await until(lambda: len(self.calls)==1)
        task.cancel(); await asyncio.gather(task, return_exceptions=True)
        await self.step(10)
        self.assertFalse(self.calls[0]['cancelled'])
        self.headers_and_eof(0)
        await self.engine.wait_drained()
        self.assertFalse(self.output)
        self.assertEqual(self.ends()[0]['discard_reason'], 'cancelled')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 0)

    async def test_no_header_at_thirty_keeps_full_unknown(self):
        task = self.generate()
        await until(lambda: len(self.calls)==1)
        await self.step(8.01)
        await asyncio.gather(task, return_exceptions=True)
        await self.step(29.99)
        self.assertFalse(self.calls[0]['cancelled'])
        await self.step(30.01)
        await self.engine.wait_drained()
        self.assertTrue(self.calls[0]['cancelled'])
        self.assertEqual(self.ends()[0]['outcome'], 'header_timeout')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 20)

    async def test_reservation_over_feature_cap_keeps_old_header_timeout(self):
        rates = {k: dict(v, reserve_vnd=41) for k,v in RATES.items()}
        self.engine.rates = rates
        task = self.generate()
        await until(lambda: len(self.calls)==1)
        await self.step(8.01)
        await asyncio.gather(task, return_exceptions=True)
        await self.engine.wait_drained()
        self.assertTrue(self.calls[0]['cancelled'])
        self.assertEqual(self.ends()[0]['outcome'], 'header_timeout')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 41)

    async def test_pool_evicts_only_oldest_and_reservations_stay_in_day_cap(self):
        for i in range(5):
            task = self.generate()
            await until(lambda: len(self.calls)==i+1)
            task.cancel(); await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(len(self.engine.draining), 4)
        self.assertTrue(self.calls[0]['cancelled'])
        self.assertTrue(all(not row['cancelled'] for row in self.calls[1:]))
        self.assertEqual([e['reason'] for e in self.events if e['type']=='drain_warning'], ['pool_full'])
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 100)
        self.ledger.cap = __import__('decimal').Decimal(100)
        task = self.generate()
        with self.assertRaisesRegex(ProviderError, '^budget_denied$'): await task
        self.assertEqual(len(self.calls), 5)

    async def test_idle_limit_after_late_header_is_unchanged(self):
        task = self.generate()
        await until(lambda: len(self.calls)==1)
        await self.step(8.01); await asyncio.gather(task, return_exceptions=True)
        await self.step(9)
        self.calls[0]['gate'].set()
        await until(lambda: self.calls[0]['returned'])
        for _ in range(30): await asyncio.sleep(0)
        await self.step(39.01)
        await self.engine.wait_drained()
        self.assertEqual(self.ends()[0]['outcome'], 'stream_idle_timeout')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 20)


class LateHeadersConfigTests(unittest.TestCase):
    def test_defaults_and_invalid_limits(self):
        from .test_config import ROOT
        data = tomllib.loads((ROOT/'config/config.toml').read_text())
        self.assertFalse(parse_config(data, ROOT/'config/config.toml').policy.collect_late_headers)
        changed = __import__('copy').deepcopy(data)
        changed['brain']['policy']['collect_late_headers'] = True
        changed['brain']['fallback_provider']['enabled'] = True
        with self.assertRaisesRegex(ConfigError, 'T5.85'):
            parse_config(changed, ROOT/'config/config.toml')
        for key,value in (('collect_late_headers', 1), ('header_collect_timeout_s',31),
                          ('header_collect_timeout_s',7), ('header_collect_max_reserved_vnd',41),
                          ('header_collect_max_reserved_vnd',0), ('header_collect_timeout_s', True)):
            with self.subTest(key=key,value=value):
                changed = __import__('copy').deepcopy(data)
                changed['brain']['policy'][key] = value
                with self.assertRaises(ConfigError): parse_config(changed, ROOT/'config/config.toml')
