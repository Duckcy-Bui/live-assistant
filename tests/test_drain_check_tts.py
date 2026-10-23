"""Reader TTS: fixtures trong RAM; không đọc dữ liệu buổi G2 hay ledger thật."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from bench import drain_check as D


SID = 's_tts_fixture'


def lines(events):
    return b''.join(json.dumps(e).encode() + b'\n' for e in events)


class TtsTurnLogBindingTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(request_id='tts-fixture', day='2026-10-23',
                        reserved_vnd='0', amount_vnd='0', status='final',
                        bucket=None, created_wall_s=120)
        self.request = dict(request_id='tts-fixture', engine='vieneu',
                            vnd=0, cost_status='final')
        self.event = dict(v=1, type='cost', session_id=SID, turn=1,
                          cost={'last': {'turn': 1, 'tts_requests': [self.request]}})

    def assess(self, *, rows=None, events=None, traces=()):
        return D.inspect([self.row] if rows is None else rows, list(traces), [SID],
                         100000, turn_logs=[lines([self.event] if events is None else events)],
                         checked_ms=250000)

    def test_promoted_local_zero_tts_null_bucket_needs_no_manual_cohort(self):
        result = self.assess()
        self.assertTrue(result['gate']['clean'])
        self.assertEqual(result['gate']['unassigned'], [])
        self.assertEqual(result['gate']['incomplete'], [])
        row, = result['requests']
        self.assertEqual((row['session_id'], row['kind'], row['financial']), (SID, 'tts', 'known'))
        self.assertFalse(row['trace_ended'])  # TTS không dùng trace attempt của LLM.
        self.assertEqual(result['totals']['ledger_vnd'], '0')

    def test_bucket_sid_still_needs_tts_kind_from_turn_log(self):
        self.row['bucket'] = SID + ':1:fixture'
        result = self.assess()
        self.assertTrue(result['gate']['clean'])
        self.assertEqual(result['requests'][0]['kind'], 'tts')

    def test_paid_shop_tts_uses_ledger_amount_not_turn_log_override(self):
        self.row.update(status='estimated', amount_vnd='3.25', reserved_vnd='20')
        self.request.update(engine='openai', vnd=999, cost_status='estimated')
        result = self.assess()
        self.assertTrue(result['gate']['clean'])
        self.assertEqual(result['totals']['known_vnd'], '3.25')
        self.assertEqual(result['totals']['ledger_vnd'], '3.25')

    def test_unknown_tts_keeps_full_money_even_if_log_claims_zero_final(self):
        self.row.update(status='unknown', amount_vnd='20', reserved_vnd='20')
        result = self.assess()
        self.assertTrue(result['gate']['clean'])  # Đã settle unknown, không phải pending.
        self.assertEqual(result['totals']['unknown_vnd'], '20')
        self.assertEqual(result['totals']['ledger_vnd'], '20')
        self.assertEqual(result['requests'][0]['financial'], 'unknown')

    def test_reserved_tts_cannot_pass_even_when_cost_log_claims_final(self):
        self.row.update(status='reserved', amount_vnd='20', reserved_vnd='20')
        result = self.assess()
        self.assertFalse(result['gate']['clean'])
        self.assertEqual(result['gate']['pending'], ['tts-fixture'])
        self.assertEqual(result['gate']['reserved_count'], 1)
        self.assertEqual(result['gate']['unassigned'], [])
        self.assertEqual(result['totals']['reserved_vnd'], '20')

    def test_late_cost_duplicate_is_one_tts_request(self):
        self.row.update(status='estimated', amount_vnd='3.25')
        late = deepcopy(self.event)
        late['cost']['last']['tts_requests'][0].update(vnd=3.25, cost_status='estimated')
        result = self.assess(events=[self.event, late, late])
        self.assertTrue(result['gate']['clean'])
        self.assertEqual(len(result['requests']), 1)
        self.assertEqual(result['totals']['ledger_vnd'], '3.25')

    def test_llm_and_tts_evidence_coexist_without_tts_attempt_end(self):
        llm = dict(self.row, request_id='llm-fixture', amount_vnd='2.5', status='estimated')
        self.event['cost']['last']['llm_attempts'] = [{'request_id': 'llm-fixture'}]
        trace = lines([
            dict(type='attempt_start', attempt_id='llm-fixture', at_ms=120000),
            dict(type='attempt_end', attempt_id='llm-fixture', at_ms=121000,
                 outcome='complete', cost={'vnd': '2.5'}, usage={'input_tokens': 10, 'output_tokens': 1}),
        ])
        result = self.assess(rows=[self.row, llm], traces=[trace])
        self.assertTrue(result['gate']['clean'])
        self.assertEqual({x['kind'] for x in result['requests']}, {'llm', 'tts'})
        self.assertEqual(result['totals']['ledger_vnd'], '2.5')

    def test_tts_request_cannot_relabel_an_llm_id(self):
        self.event['cost']['last']['llm_attempts'] = [{'request_id': 'tts-fixture'}]
        result = self.assess()
        self.assertFalse(result['gate']['clean'])
        self.assertIn('conflicting_request_kind', result['requests'][0]['issues'])

    def test_tts_binding_cannot_override_different_bucket_session(self):
        self.row['bucket'] = 's_other_fixture:1:fixture'
        result = self.assess()
        self.assertFalse(result['gate']['clean'])
        self.assertIn('conflicting_session_mapping', result['requests'][0]['issues'])

    def test_same_id_from_two_session_logs_blocks_scope(self):
        other = dict(self.event, session_id='s_other_fixture')
        result = self.assess(events=[self.event, other])
        self.assertFalse(result['gate']['clean'])
        self.assertIn('conflicting_session_mapping', result['requests'][0]['issues'])

    def test_tts_log_alone_cannot_invent_settled_ledger_row(self):
        result = self.assess(rows=[])
        self.assertFalse(result['gate']['clean'])
        self.assertIn('tts-fixture', result['gate']['incomplete'])

    def test_old_absent_field_or_empty_list_does_not_guess_null_bucket_kind(self):
        for value in ('absent', []):
            with self.subTest(value=value):
                event = deepcopy(self.event)
                if value == 'absent':
                    event['cost']['last'].pop('tts_requests')
                else:
                    event['cost']['last']['tts_requests'] = value
                result = self.assess(events=[event])
                self.assertFalse(result['gate']['clean'])
                self.assertIn('tts-fixture', result['gate']['unassigned'])

    def test_bad_tts_list_item_or_request_id_is_not_silently_ignored(self):
        for value in (None, {}, 'wrong', [None], [{}], [{'request_id': None}],
                      [{'request_id': True}], [{'request_id': '../private'}]):
            with self.subTest(value=value):
                event = deepcopy(self.event)
                event['cost']['last']['tts_requests'] = value
                with self.assertRaises(ValueError):
                    self.assess(events=[event])

    def test_additional_tts_fields_never_export_text(self):
        self.request.update(text='PRIVATE-TTS-SENTINEL', future={'prompt': 'PRIVATE-TTS-SENTINEL'})
        result = self.assess()
        self.assertTrue(result['gate']['clean'])
        self.assertNotIn('PRIVATE-TTS-SENTINEL', json.dumps(result))

    def test_tts_metadata_matches_nonnullable_producer_contract(self):
        for changes in ({'engine': None}, {'engine': ''}, {'vnd': None}, {'vnd': True},
                        {'vnd': -1}, {'cost_status': None}, {'cost_status': 'paid'}):
            with self.subTest(changes=changes):
                event = deepcopy(self.event)
                event['cost']['last']['tts_requests'][0].update(changes)
                with self.assertRaises(ValueError):
                    self.assess(events=[event])

    def test_real_producer_fixture_pending_late_and_duplicate_cost_upserts(self):
        fixture = json.loads((Path(__file__).parent/'fixtures/drain-check/tts-producer-4fa46d0.json').read_text())
        self.assertTrue(fixture['fixture_only'])
        result = D.inspect(fixture['rows'], [], ['s_producer_fixture'], 100000,
                           turn_logs=[lines(fixture['turn_events'])], checked_ms=250000)
        self.assertTrue(result['gate']['clean'])
        self.assertEqual(len(result['requests']), 2)
        self.assertEqual({r['kind'] for r in result['requests']}, {'tts'})
        self.assertEqual(result['totals']['ledger_vnd'], '10')
        self.assertEqual(result['totals']['unknown_vnd'], '10')
