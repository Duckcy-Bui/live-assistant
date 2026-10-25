"""T5.63: phát hiện khác biệt với main, không dùng fake engine làm chuẩn."""
from pathlib import Path
import tempfile
import unittest

from server.brain.check_t563_offline import compare, CASES
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError
from server.brain.testing_timers import ManualTimers


class EquivalenceTests(unittest.TestCase):
    def test_fixed_http_cases_match_main(self):
        result = compare()
        self.assertTrue(result['equal'])
        self.assertEqual([case['case'] for case in result['cases']], list(CASES))
        self.assertEqual(result['dropped_trace_fields'],
                         ['collect_header', 'effective_header_timeout_s', 'finish_reason', 'provider', 'provider_pricing_version', 'stop_reason'])


class MissingRateTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_rate_stops_before_even_a_permissive_estimator(self):
        class Provider:
            calls = 0
            async def stream(self, *args, **kwargs):
                self.calls += 1
                raise AssertionError('Không được gửi request thiếu giá')
                yield
            async def aclose(self): pass
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            ledger = BudgetLedger(Path(tmp)/'ledger.sqlite3')
            provider, estimates, events = Provider(), [], []
            def accepts_empty(*args): estimates.append(args); return 0
            engine = BrainEngine(provider, ledger, {}, Policy(), timers=ManualTimers(),
                                 reserve_estimator=accepts_empty, trace=events.append)
            async def text(value): raise AssertionError('Không được có chữ')
            try:
                with self.assertRaisesRegex(ProviderError, '^missing_rate$'):
                    await engine.generate('fixture', on_text=text)
                self.assertFalse(estimates)
                self.assertEqual(provider.calls, 0)
                self.assertEqual([e['type'] for e in events], ['attempt_end'])
                self.assertFalse(events[0]['collect_header'])
                self.assertIsNone(events[0]['effective_header_timeout_s'])
                with ledger._connect() as conn:
                    self.assertEqual(conn.execute('SELECT count(*) FROM requests').fetchone()[0], 0)
                self.assertEqual(ledger.snapshot()['total_vnd'], 0)
            finally:
                await engine.wait_drained(); await engine.aclose()
