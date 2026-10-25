"""T5.85: HTTP giả, engine/provider/parser/ledger thật, đồng hồ nghiệp vụ giả."""
import asyncio
from dataclasses import replace
from functools import wraps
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


async def fixture_deadline(awaitable, seconds=10):
    # Chốt wall-clock của test, không tiến/nới clock nghiệp vụ của engine.
    async with asyncio.timeout(seconds):
        return await awaitable


def bounded_fixture(method):
    @wraps(method)
    async def bounded(self):
        return await fixture_deadline(method(self))
    return bounded


class RequestTimers(ManualTimers):
    def __init__(self):
        super().__init__()
        self.first_text_ready = asyncio.Queue()

    async def sleep(self, seconds):
        if seconds == Policy().attempt_first_text_timeout_s:
            self.first_text_ready.put_nowait(None)
        # Không await giữa tín hiệu và đăng ký waiter trong super.sleep().
        await super().sleep(seconds)


class LateHeadersTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.ledger = BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3')
        self.clock = RequestTimers()
        self.calls, self.tasks, self.events, self.output = [], [], [], []
        self.provider_closed = False
        self.cleaning = False

        async def response(request):
            # calls là barrier cho step(): HTTP đến không có nghĩa task timer
            # đã chạy. Nếu advance trước sleep(8), deadline sẽ thành now+8.
            await self.clock.first_text_ready.get()
            row = {'gate': asyncio.Event(), 'body': QueuedSSE(), 'cancelled': False, 'returned': False}
            row['body'].send(start(input_tokens=100, output_tokens=0))
            self.calls.append(row)
            if self.cleaning:
                row['gate'].set(); row['body'].finish()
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

    @bounded_fixture
    async def asyncTearDown(self):
        self.cleaning = True
        # Mở cổng fake trước khi chờ cancellation/drain, kể cả khi test fail.
        for row in self.calls:
            row['gate'].set()
            row['body'].finish()
        for task in self.tasks:
            if not task.done(): task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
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
        await asyncio.sleep(0)

    def headers_and_eof(self, index, value='Chữ fixture muộn.'):
        row = self.calls[index]
        row['body'].send(text(value)); row['body'].finish(); row['gate'].set()

    def ends(self): return [e for e in self.events if e['type']=='attempt_end']

    def assert_header_policy(self, enabled, seconds):
        events=[e for e in self.events if e['type'] in {'attempt_start','attempt_end'}]
        self.assertEqual(len(events),2)
        for event in events:
            self.assertEqual(event['collect_header'],enabled)
            self.assertEqual(event['effective_header_timeout_s'],seconds)

    @bounded_fixture
    async def test_off_still_times_out_header_at_eight(self):
        task = self.generate(policy=replace(self.engine.policy, collect_late_headers=False))
        await until(lambda: len(self.calls)==1)
        await self.step(8.01)
        with self.assertRaises(ProviderError): await task
        await self.engine.wait_drained()
        self.assertEqual(self.ends()[0]['outcome'], 'header_timeout')
        self.assertTrue(self.calls[0]['cancelled'])
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 20)
        self.assert_header_policy(False,8)

    @bounded_fixture
    async def test_header_at_eight_runs_before_first_text_timer(self):
        detached=[]
        original=self.engine._detach
        async def detach(attempt,reason,policy):
            detached.append((asyncio.current_task() is attempt['task'],attempt['deliver'],reason))
            return await original(attempt,reason,policy)
        self.engine._detach=detach
        task=self.generate()
        await until(lambda: len(self.calls)==1)
        # Hai sự kiện cùng mốc8; chỉ đánh thức HTTP trước, chưa đánh thức timer.
        self.clock.now=8
        self.headers_and_eof(0)
        with self.assertRaisesRegex(ProviderError,'^first_text_timeout$'): await task
        await self.engine.wait_drained()
        self.assertIn((True,True,'first_text_timeout'),detached)
        self.assertFalse(self.output)
        self.assertEqual(self.ends()[0]['header_ms'],8000)
        self.assertEqual(self.ends()[0]['outcome'],'complete')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'],0)
        self.assert_header_policy(True,30)

    @bounded_fixture
    async def test_provider_without_collection_capability_reports_eight(self):
        self.provider.supports_header_collection=False
        task=self.generate()
        await until(lambda: len(self.calls)==1)
        await self.step(8.01)
        await asyncio.gather(task,return_exceptions=True)
        await self.engine.wait_drained()
        self.assert_header_policy(False,8)

    @bounded_fixture
    async def test_injected_fallback_keeps_old_header_limit(self):
        from .fallback import FallbackTarget, FallbackPolicy, CircuitBreaker
        self.engine.fallback_target=FallbackTarget(self.provider,MODEL,RATES[MODEL])
        self.engine.fallback_circuit=CircuitBreaker(FallbackPolicy(enabled=True),clock=self.clock.monotonic)
        task=self.generate()
        await until(lambda: len(self.calls)==1)
        self.headers_and_eof(0)
        await task
        await self.engine.wait_drained()
        self.assert_header_policy(False,8)

    @bounded_fixture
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

    @bounded_fixture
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

    @bounded_fixture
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

    @bounded_fixture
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

    @bounded_fixture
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
        self.assert_header_policy(False,8)

    @bounded_fixture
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

    @bounded_fixture
    async def test_idle_limit_after_late_header_is_unchanged(self):
        task = self.generate()
        await until(lambda: len(self.calls)==1)
        await self.step(8.01); await asyncio.gather(task, return_exceptions=True)
        await self.step(9)
        self.calls[0]['gate'].set()
        await until(lambda: self.calls[0]['returned'])
        # returned chỉ báo header; phải chờ timeout đọc byte được đăng ký.
        await until(lambda: any(at == 39 and not f.done() for at,f in self.clock.waiters))
        await self.step(39.01)
        await self.engine.wait_drained()
        self.assertEqual(self.ends()[0]['outcome'], 'stream_idle_timeout')
        self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 20)


class LateHeadersConfigTests(unittest.TestCase):
    def test_defaults_and_invalid_limits(self):
        from .test_config import ROOT
        data = tomllib.loads((ROOT/'config/config.toml').read_text())
        # Kiểm mặc định schema, độc lập với cờ ON trong config ứng viên G2 bù.
        data['brain']['policy'].pop('collect_late_headers', None)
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
                changed['brain']['policy']['collect_late_headers'] = True
                changed['brain']['policy'][key] = value
                with self.assertRaises(ConfigError): parse_config(changed, ROOT/'config/config.toml')

    def test_off_does_not_restrict_existing_header_timeout(self):
        from .test_config import ROOT
        data=tomllib.loads((ROOT/'config/config.toml').read_text())
        data['brain']['policy'].update(collect_late_headers=False,header_timeout_s=45)
        self.assertEqual(parse_config(data,ROOT/'config/config.toml').policy.header_timeout_s,45)
        data['brain']['policy']['collect_late_headers']=True
        with self.assertRaises(ConfigError): parse_config(data,ROOT/'config/config.toml')

    def test_trace_allowlist_keeps_effective_limit_without_content(self):
        from .runtime import OperationalTrace
        import json
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
            path=Path(root)/'trace.jsonl'
            trace=OperationalTrace(path,group='fixture',pricing_version='fixture')
            for kind in ('attempt_start','attempt_end'):
                trace({'type':kind,'collect_header':True,'effective_header_timeout_s':30,
                       'prompt':'fixture-only-do-not-store','key':'fixture-secret'})
            rows=[json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(len(rows),2)
            for row in rows:
                self.assertTrue(row['collect_header'])
                self.assertEqual(row['effective_header_timeout_s'],30)
                self.assertNotIn('prompt',row); self.assertNotIn('key',row)
