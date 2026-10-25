"""T5.57: engine/ledger thật, hai nguồn giả; đồng hồ nghiệp vụ thủ công."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from server.brain.config import load_config, ConfigError
from server.brain.cost_tracker import CostTracker, TrackedGate
from server.brain.engine import BrainEngine, Policy
from server.brain.fallback import CircuitBreaker, FallbackPolicy, FallbackTarget, parse_fallback
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError, StreamEvent, Usage
from server.brain.runtime import RuntimeFactory, OperationalTrace
from server.brain.testing_timers import ManualTimers
from server.brain.test_runtime import MODEL, RATES

ROOT = Path(__file__).resolve().parents[2]
RATE = {**RATES[MODEL], 'reserve_vnd': 10}
BACKUP_RATE = {**RATE, 'input': 2, 'completion': 10}


async def until(predicate):
    # Census lô5: barrier predicate + outer10s; poll1ms không làm ManualTimers tiến.
    async with asyncio.timeout(10):
        while not predicate(): await asyncio.sleep(.001)


class FixtureProvider:
    def __init__(self, outcome='complete', *, blocked=False, text_first=False, network=None):
        self.outcome, self.text_first = outcome, text_first
        self.release = asyncio.Event()
        if not blocked: self.release.set()
        self.entered = asyncio.Event()
        self.calls = self.closed = 0
        self.network = network if network is not None else {'active': 0, 'peak': 0}

    async def stream(self, model, prompt, **kwargs):
        self.calls += 1
        self.network['active'] += 1
        self.network['peak'] = max(self.network['peak'], self.network['active'])
        try:
            if self.outcome != 'header_timeout': yield StreamEvent('headers')
            if self.text_first: yield StreamEvent('text', text='đã nói')
            self.entered.set()
            await self.release.wait()
            if self.outcome != 'complete': raise ProviderError(self.outcome)
            if not self.text_first: yield StreamEvent('text', text='câu trả lời')
            yield StreamEvent('usage', usage=Usage(100, 10), usage_source='message_delta')
            yield StreamEvent('done')
        finally:
            self.network['active'] -= 1
            self.closed += 1

    async def aclose(self): pass


class PolicyTests(unittest.TestCase):
    def test_disabled_default_and_schema_rejects_real_binding(self):
        cfg = load_config(ROOT/'config/config.toml')
        self.assertFalse(parse_fallback(cfg.brain['fallback_provider']).enabled)
        for raw in ({'enabled': 'false'}, {'endpoint': 'https://fixture.invalid'},
                    {'key_path': '/fixture'}, {'failure_threshold': True}, {'open_s': float('nan')},
                    {'open_s': 301}, {'notice_interval_s': 1}, {'rate_limit_min_s': 61}):
            with self.subTest(raw=raw), self.assertRaises(ValueError): parse_fallback(raw)

    def test_circuit_cooldown_one_half_open_and_stale_completion(self):
        timer = ManualTimers(); circuit = CircuitBreaker(FallbackPolicy(enabled=True), clock=timer.monotonic)
        old = circuit.acquire()
        for _ in range(3): self.assertTrue(circuit.finish(circuit.acquire(), 'http_503'))
        self.assertEqual(circuit.state, 'open'); self.assertIsNone(circuit.acquire())
        circuit.finish(old, 'complete'); self.assertEqual(circuit.state, 'open')
        timer.advance(60); ticket = circuit.acquire()
        self.assertIsNotNone(ticket); self.assertIsNone(circuit.acquire())
        circuit.finish(ticket, 'header_timeout'); self.assertEqual(circuit.until, 180)
        timer.advance(120); circuit.finish(circuit.acquire(), 'complete')
        self.assertEqual(circuit.state, 'closed'); self.assertEqual(circuit.delay, 60)

    def test_rate_limit_must_persist_and_bad_request_never_switches(self):
        timer = ManualTimers(); circuit = CircuitBreaker(FallbackPolicy(enabled=True), clock=timer.monotonic)
        for _ in range(4): self.assertFalse(circuit.finish(circuit.acquire(), 'http_429'))
        timer.advance(30)
        self.assertTrue(circuit.finish(circuit.acquire(), 'http_429'))
        timer.advance(60); ticket = circuit.acquire()
        self.assertFalse(circuit.finish(ticket, 'http_400')); self.assertEqual(circuit.state, 'closed')
        for code in ('http_400', 'http_401', 'http_403', 'invalid_sse', 'upstream_error', 'network_error'):
            self.assertFalse(circuit.finish(circuit.acquire(), code))
        self.assertEqual(circuit.state, 'closed')

    def test_bad_price_or_supplier_rejected(self):
        for kwargs in ({'rate': {}}, {'rate': {**RATE, 'input': -1}}, {'provider_id': 'real_vendor'},
                       {'model': None}, {'rate': None}, {'rate': {**RATE, 'adjustment': 0}},
                       {'rate': {**RATE, 'cacheWrite': None}}, {'pricing_version': 'private text'}):
            args = {'provider': FixtureProvider(), 'model': 'fixture', 'rate': RATE, **kwargs}
            with self.assertRaises(ValueError): FallbackTarget(**args)


class FallbackTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger = BudgetLedger(Path(self.tmp.name)/'money.sqlite3', cap_vnd=100)
        self.timers = ManualTimers()
        self.circuit = CircuitBreaker(FallbackPolicy(enabled=True), clock=self.timers.monotonic)
        self.tracker = CostTracker(self.ledger, set(), 3250)
        self.run = self.tracker.run(1)
        self.gate = TrackedGate(self.ledger, self.tracker, self.run, 'llm')
        self.events, self.output, self.engines, self.providers = [], [], [], []

    async def asyncTearDown(self):
        for provider in self.providers: provider.release.set()
        for engine in self.engines:
            await asyncio.wait_for(engine.wait_drained(), 10)
            await engine.aclose()

    async def emit(self, text): self.output.append(text)

    def engine(self, outcome='http_503', *, blocked=False, text_first=False):
        network = {'active': 0, 'peak': 0}
        primary = FixtureProvider(outcome, blocked=blocked, text_first=text_first, network=network)
        backup = FixtureProvider(network=network)
        self.providers.extend([primary, backup])
        def trace(event):
            self.events.append(event); self.tracker.trace(event)
        engine = BrainEngine(primary, self.ledger, {MODEL: RATE}, Policy(), trace=trace,
            timers=self.timers, fallback_target=FallbackTarget(backup, 'fixture-backup', BACKUP_RATE),
            fallback_circuit=self.circuit)
        self.engines.append(engine)
        return engine, primary, backup

    async def generate(self, engine):
        return await engine.generate('fixture', on_text=self.emit, budget=self.gate)

    async def test_sequential_eof_cost_per_provider_persists_without_double_count(self):
        engine, primary, backup = self.engine(blocked=True)
        task = asyncio.create_task(self.generate(engine)); await primary.entered.wait()
        self.assertEqual(backup.calls, 0)
        primary.release.set(); result = await task
        self.assertEqual(result.text, 'câu trả lời'); self.assertFalse(result.hedged)
        self.assertEqual(primary.network['peak'], 1); self.assertEqual((primary.calls, backup.calls), (1, 1))
        self.tracker.finish(self.run, promoted=True)
        row = self.tracker.snapshot(include_rows=True)['rows'][0]
        self.assertEqual(row['llm_by_provider']['shopaikey']['vnd'], 10)
        self.assertTrue(row['llm_by_provider']['shopaikey']['unknown'])
        self.assertEqual(row['llm_by_provider']['fixture_backup']['vnd'], .975)
        self.assertEqual(row['llm_vnd'], 10.975)
        self.assertEqual(sum(p['vnd'] for p in row['llm_by_provider'].values()), row['total_vnd'])
        self.assertEqual(len(row['llm_attempts']), 2)
        fresh = BudgetLedger(Path(self.tmp.name)/'money.sqlite3')
        rows = fresh.cost_snapshot([a['attempt_id'] for a in result.attempts])['requests']
        self.assertEqual({r['provider'] for r in rows.values()}, {'shopaikey', 'fixture_backup'})
        self.assertEqual({r['model'] for r in rows.values()}, {MODEL, 'fixture-backup'})

    async def test_header_timeout_switches_but_bad_request_content_or_partial_output_do_not(self):
        for outcome, text_first, expected in [('header_timeout', False, True), ('http_400', False, False),
                ('http_401', False, False), ('http_403', False, False), ('invalid_sse', False, False),
                ('http_429', False, False), ('http_503', True, False)]:
            with self.subTest(outcome=outcome, text_first=text_first):
                engine, primary, backup = self.engine(outcome, text_first=text_first)
                if expected: await self.generate(engine)
                else:
                    with self.assertRaises(ProviderError): await self.generate(engine)
                self.assertEqual(backup.calls, int(expected))

    async def test_budget_denied_never_sends_backup(self):
        self.ledger.cap = type(self.ledger.cap)(10)
        engine, primary, backup = self.engine()
        with self.assertRaisesRegex(ProviderError, 'budget_denied'): await self.generate(engine)
        self.assertEqual(backup.calls, 0)
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 10)
        self.assertEqual(len(self.tracker.snapshot()['last']['llm_attempts']), 1)

    async def test_waiting_first_text_keeps_drain_and_no_parallel_fallback(self):
        engine, primary, backup = self.engine('complete', blocked=True)
        task = asyncio.create_task(self.generate(engine)); await primary.entered.wait()
        await until(lambda: any(at == 8 for at, _ in self.timers.waiters))
        self.timers.advance(8.01)
        with self.assertRaisesRegex(ProviderError, 'first_text_timeout'): await task
        self.assertEqual(primary.closed, 0); self.assertEqual(backup.calls, 0)
        self.assertEqual(len(engine.draining), 1)
        primary.release.set(); await engine.wait_drained()
        self.assertFalse(self.output); self.assertEqual(self.ledger.snapshot()['unknown_vnd'], 0)

    async def test_cancel_never_starts_backup_and_drain_uses_captured_rates(self):
        engine, primary, backup = self.engine('complete', blocked=True)
        task = asyncio.create_task(self.generate(engine)); await primary.entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        engine.rates[MODEL] = BACKUP_RATE
        self.assertEqual(primary.closed, 0); self.assertEqual(backup.calls, 0)
        primary.release.set(); await engine.wait_drained()
        self.assertEqual(self.ledger.snapshot()['total_vnd'], .4875)

    async def test_open_circuit_routes_backup_directly_and_no_third_attempt(self):
        for _ in range(3): self.circuit.finish(self.circuit.acquire(), 'http_503')
        engine, primary, backup = self.engine()
        await self.generate(engine)
        self.assertEqual((primary.calls, backup.calls), (0, 1))
        backup.outcome = 'http_503'
        with self.assertRaisesRegex(ProviderError, 'http_503'): await self.generate(engine)
        self.assertEqual((primary.calls, backup.calls), (0, 2))

    async def test_total_deadline_not_reset_by_switch(self):
        engine, primary, backup = self.engine('header_timeout', blocked=True)
        task = asyncio.create_task(self.generate(engine)); await primary.entered.wait()
        self.timers.advance(7); backup.release.clear(); primary.release.set()
        await backup.entered.wait()
        self.timers.advance(5.01)
        with self.assertRaisesRegex(ProviderError, 'total_turn_timeout'): await task
        self.assertEqual(backup.closed, 0); self.assertEqual(len(engine.draining), 1)

    async def test_real_factory_rejected_before_network_or_key(self):
        cfg = load_config(ROOT/'config/config.toml')
        cfg = replace(cfg, brain={**cfg.brain, 'fallback_provider': {'enabled': True}})
        with patch('server.brain.runtime.load_config', return_value=cfg), patch(
                'httpx.AsyncClient.get', side_effect=AssertionError('network')):
            with self.assertRaises(ConfigError): await RuntimeFactory.load(cfg.path, fallback_target_factory=lambda: None)
        from server.brain.app_adapter import make_brain_factory
        with patch('server.brain.app_adapter.fetch_pricing', side_effect=AssertionError('network')):
            with self.assertRaises(ConfigError): make_brain_factory({'version': 1, **cfg.as_dict()})

    async def test_runtime_factory_session_notice_throttle_and_disabled_no_binding(self):
        from server.brain.test_app_adapter import PRICING
        from server.brain.test_session import FakeContext, FakeVoice
        from server.brain.test_observe_budget import FakeClock
        cfg = load_config(ROOT/'config/config.toml')
        self.ledger.clock = FakeClock()
        cfg = replace(cfg, brain={**cfg.brain, 'fallback_provider': {'enabled': True}})
        primary, backup = FixtureProvider('http_503'), FixtureProvider()
        self.providers.extend([primary, backup])
        factory = RuntimeFactory(cfg, PRICING, ledger=self.ledger, trace=lambda e: None,
            provider_factory=lambda: primary,
            fallback_target_factory=lambda: FallbackTarget(backup, 'fixture-backup', BACKUP_RATE),
            fallback_circuit=self.circuit)
        ctx, voice = FakeContext(), FakeVoice()
        brain = factory(ctx, voice); voice.brain = brain
        self.engines.append(brain.engine)
        self.assertIs(brain.engine.fallback_circuit, self.circuit)
        for turn in (1, 2):
            gate = TrackedGate(self.ledger, brain.costs, brain.costs.run(turn), 'llm')
            await brain.engine.generate('fixture', on_text=self.emit, budget=gate)
        await until(lambda: any(m.get('code') == 'llm_provider_fallback' for m in ctx.messages))
        notices = [m for m in ctx.messages if m.get('code') == 'llm_provider_fallback']
        self.assertEqual(len(notices), 1)
        self.ledger.clock.advance(60)
        gate = TrackedGate(self.ledger, brain.costs, brain.costs.run(3), 'llm')
        await brain.engine.generate('fixture', on_text=self.emit, budget=gate)
        await until(lambda: sum(m.get('code') == 'llm_provider_fallback' for m in ctx.messages) == 2)
        await brain.close()
        off = replace(cfg, brain={**cfg.brain, 'fallback_provider': {'enabled': False}})
        def forbidden(): raise AssertionError('Không tạo binding khi cờ tắt')
        factory = RuntimeFactory(off, PRICING, ledger=self.ledger, trace=lambda e: None,
                                 provider_factory=FixtureProvider, fallback_target_factory=forbidden)
        another = factory(FakeContext(), FakeVoice())
        self.assertIsNone(another.engine.fallback_target)
        self.assertTrue(another.engine.policy.hedge_enabled)
        await another.close()

    async def test_http_503_body_must_reach_physical_eof_before_fallback(self):
        import httpx
        from server.brain.async_provider import AsyncProvider
        class Body(httpx.AsyncByteStream):
            def __init__(self):
                self.waiting, self.release = asyncio.Event(), asyncio.Event()
                self.closed = False
            async def __aiter__(self):
                yield b'error body, not logged\n'
                self.waiting.set(); await self.release.wait()
            async def aclose(self): self.closed = True
        body = Body()
        async def handler(request): return httpx.Response(503, stream=body)
        engine, _, backup = self.engine()
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            engine.provider = AsyncProvider(client=client, key_reader=lambda: 'fixture',
                                            timeout_factory=self.timers.timeout, monotonic=self.timers.monotonic)
            task = asyncio.create_task(self.generate(engine))
            try:
                await body.waiting.wait()
                self.assertEqual(backup.calls, 0); self.assertFalse(body.closed)
                body.release.set(); await task
                self.assertTrue(body.closed); self.assertEqual(backup.calls, 1)
                self.assertNotIn('error body', str(self.events))
            finally:
                body.release.set(); await asyncio.gather(task, return_exceptions=True)

    async def test_backup_trace_not_labeled_with_shop_price_group(self):
        import json
        path = Path(self.tmp.name)/'trace.jsonl'
        trace = OperationalTrace(path, group='claude_code_max', pricing_version='shop-version')
        trace({'type': 'attempt_end', 'provider': 'fixture_backup', 'provider_pricing_version': 'fixture-v1',
               'model': 'fixture-backup', 'prompt': 'private', 'key': 'private'})
        row = json.loads(path.read_text())
        self.assertIsNone(row['group']); self.assertEqual(row['pricing_version'], 'fixture-v1')
        self.assertNotIn('private', path.read_text())

    async def test_http_header_timeout_at_eight_seconds_not_masked_by_first_text_timer(self):
        import httpx
        from server.brain.async_provider import AsyncProvider
        entered, closed = asyncio.Event(), asyncio.Event()
        async def handler(request):
            entered.set()
            try: await asyncio.Future()
            finally: closed.set()
        engine, _, backup = self.engine()
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            engine.provider = AsyncProvider(client=client, key_reader=lambda: 'fixture',
                timeout_factory=self.timers.timeout, monotonic=self.timers.monotonic)
            task = asyncio.create_task(self.generate(engine)); await entered.wait()
            await until(lambda: sum(at == 8 for at, _ in self.timers.waiters) == 2)
            self.timers.advance(8.01)
            result = await task
            self.assertTrue(closed.is_set()); self.assertEqual(backup.calls, 1)
            self.assertEqual(result.text, 'câu trả lời')
            self.assertEqual(result.attempts[0]['state'], 'header_timeout')

    async def test_backup_uses_own_exchange_and_failed_backup_is_not_retried(self):
        engine, primary, backup = self.engine()
        engine.fallback_target = replace(engine.fallback_target, credit_to_vnd=2000)
        await self.generate(engine)
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 10.6)
        backup.outcome = 'http_503'
        with self.assertRaisesRegex(ProviderError, 'http_503'): await self.generate(engine)
        self.assertEqual((primary.calls, backup.calls), (2, 2))
        self.assertEqual(primary.network['peak'], 1)

    async def test_header_at_first_text_deadline_does_not_extend_it(self):
        engine, _, backup = self.engine()
        timer = self.timers
        class Boundary(FixtureProvider):
            async def stream_with_deadlines(self, model, prompt, **kwargs):
                self.entered.set()
                await self.release.wait()
                yield StreamEvent('headers', elapsed_s=timer.now)
                yield StreamEvent('text', text='quá hạn')
                yield StreamEvent('usage', usage=Usage(100, 10), usage_source='message_delta')
                yield StreamEvent('done')
        primary = Boundary(blocked=True); engine.provider = primary; self.providers.append(primary)
        task = asyncio.create_task(self.generate(engine)); await primary.entered.wait()
        await until(lambda: any(at == 8 for at, _ in timer.waiters))
        timer.advance(8)
        primary.release.set()
        with self.assertRaisesRegex(ProviderError, 'first_text_timeout'): await task
        await engine.wait_drained()
        self.assertEqual(backup.calls, 0); self.assertFalse(self.output)

    async def test_prolonged_429_switches_only_on_third_request_after_thirty_seconds(self):
        engine, primary, backup = self.engine('http_429')
        for _ in range(2):
            with self.assertRaisesRegex(ProviderError, 'http_429'): await self.generate(engine)
            self.assertEqual(backup.calls, 0)
            self.timers.advance(15)
        result = await self.generate(engine)
        self.assertEqual(result.text, 'câu trả lời')
        self.assertEqual((primary.calls, backup.calls), (3, 1))
        self.assertEqual(self.circuit.state, 'open')
