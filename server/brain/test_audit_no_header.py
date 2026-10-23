import asyncio
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

from .audit_no_header import classify_unknown, financial_summary, trace_summary, input_only_bound
from .ledger import BudgetLedger


def end(**changes):
    return dict(type='attempt_end', attempt_id='fixture', outcome='header_timeout',
                header_ms=None, ttft_ms=None, usage=None, cost=None, output_bytes=0) | changes


class AuditTests(unittest.TestCase):
    def test_unknown_no_header_is_only_a_label(self):
        e = end()
        original = deepcopy(e)
        self.assertEqual(classify_unknown(e, 'unknown'), 'unknown_no_header')
        self.assertEqual(e, original)
        for status in ('reserved', 'final', 'estimated'):
            self.assertIsNone(classify_unknown(e, status))

    def test_received_header_zero_usage_or_other_error_are_not_no_header(self):
        for changes in ({'header_ms': 0}, {'usage': {'input_tokens': 0, 'output_tokens': 0}},
                        {'usage': {}}, {'output_bytes': 1}, {'ttft_ms': 1}, {'cost': {'vnd': '0'}},
                        {'outcome': 'stream_idle_timeout'}, {'outcome': 'drain_90s'},
                        {'outcome': 'pool_full'}, {'outcome': 'first_text_timeout'},
                        {'outcome': 'cancelled_before_send'}, {'output_bytes': False}):
            with self.subTest(changes=changes):
                self.assertEqual(classify_unknown(end(**changes), 'unknown'), 'unknown_other')

    def test_legacy_missing_fields_are_not_evidence(self):
        for field in ('header_ms', 'usage', 'ttft_ms', 'cost', 'output_bytes'):
            e = end(); del e[field]
            with self.subTest(field=field):
                self.assertEqual(classify_unknown(e, 'unknown'), 'unknown_other')

    def test_duplicate_trace_rejected(self):
        with self.assertRaises(ValueError): trace_summary([end(), end()])

    def test_no_header_cannot_release_real_temp_ledger_budget(self):
        # Tệp test ở trong project; không mở ledger thật hoặc key.
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            ledger = BudgetLedger(Path(directory)/'test.sqlite', cap_vnd=30)
            self.assertTrue(asyncio.run(ledger.reserve('fixture', 30)))
            ledger.mark_unknown('fixture')
            before = ledger.snapshot()
            self.assertEqual(classify_unknown(end(), 'unknown'), 'unknown_no_header')
            self.assertEqual(ledger.snapshot(), before)
            self.assertFalse(asyncio.run(ledger.reserve('paid', 0.01)))
            self.assertTrue(asyncio.run(ledger.reserve('local', 0)))

    def test_owner_g2_keeps_all_unknown_in_gate(self):
        d = financial_summary('252.044', '380.4718', '150.6212')
        self.assertEqual(d['known_vnd'], '229.8506')
        self.assertEqual(d['shop_minus_known_vnd'], '22.1934')
        self.assertFalse(d['within_10pct_full_ledger'])
        self.assertEqual(d['proposed_automatic_adjustment_vnd'], '0')
        self.assertIsNone(d['per_request_shop_cost'])

    def test_negative_residual_and_equal_shop_do_not_authorize_zero(self):
        for shop in ('0', '5', '10', '20'):
            with self.subTest(shop=shop):
                d = financial_summary(shop, '30', '20')
                self.assertEqual(d['proposed_automatic_adjustment_vnd'], '0')
                self.assertIsNone(d['per_request_shop_cost'])
        self.assertIsNone(financial_summary(0, 30, 20)['within_10pct_full_ledger'])

    def test_invalid_money_fails_closed(self):
        for shop, ledger, unknown in ((-1, 1, 0), ('NaN', 1, 0), (1, 'Infinity', 0), (1, 1, 2)):
            with self.subTest(values=(shop, ledger, unknown)), self.assertRaises(ValueError):
                financial_summary(shop, ledger, unknown)

    def test_input_only_keeps_budget_and_does_not_invent_missing_cache_rate(self):
        d = input_only_bound('50.4465', 160, 15, 3, input_rate=3)
        self.assertEqual(d['input_bound'], 4374)
        self.assertEqual(Decimal(d['input_at_plain_rate_vnd']), Decimal('42.6465'))
        self.assertEqual(d['budget_exposure_vnd'], '50.4465')
        self.assertIsNone(d['input_at_cache_write_rate_vnd'])
        d = input_only_bound('26.1625', 240, 5, '1.25', input_rate=1, cache_write_rate='1.25')
        self.assertEqual(Decimal(d['removed_output_reserve_vnd']), Decimal('3.9'))
        self.assertEqual(Decimal(d['input_at_cache_write_rate_vnd']), Decimal('22.2625'))

    def test_inconsistent_price_cannot_be_inverted(self):
        with self.assertRaises(ValueError):
            input_only_bound('50.4465', 160, 15, '3.75', input_rate=3)
        with self.assertRaises(ValueError):
            input_only_bound('1', 240, 5, '1.25', input_rate=1)
