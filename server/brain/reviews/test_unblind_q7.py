from copy import deepcopy
import json
from pathlib import Path
import unittest

from server.brain.reviews.unblind_q7 import derive

HERE = Path(__file__).parent


class Q7UnblindTests(unittest.TestCase):
    def setUp(self):
        self.base = HERE / 'q7-20261025'
        self.s = (self.base / 'unblinded/scores-locked-original.json').read_bytes()
        self.m = (self.base / 'unblinded/mapping-revealed-original.json').read_bytes()
        self.p = (self.base / 'blind/packet.json').read_bytes()
        self.r = json.loads((HERE / 't570-run3-20261025/unblinded/quality-derived.json').read_bytes())

    def test_locked_sha_negative_controls(self):
        values = [self.s, self.m, self.p]
        for index in range(3):
            changed = values.copy()
            changed[index] += b' '
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'locked_sha'):
                derive(*changed, self.r)

    def test_exact_scores_and_both_arms_replaced_without_mutating_run3(self):
        old = deepcopy(self.r)
        out = derive(self.s, self.m, self.p, self.r)
        scores = json.loads(self.s)['cases'][0]
        self.assertEqual(out['q7']['A'], scores['P'])
        self.assertEqual(out['q7']['B'], scores['Q'])
        self.assertEqual(self.r, old)
        for c, original in zip(out['cases'], old['cases']):
            if c['case_id'] == 'L02':
                self.assertEqual(c, out['q7'])
                self.assertNotEqual(c['A']['source'], original['A']['source'])
            else:
                self.assertEqual(c, original)

    def test_totals_and_remaining_quality_gates(self):
        out = derive(self.s, self.m, self.p, self.r)
        self.assertEqual(out['primary']['limits']['B']['passed_cases'], 10)
        self.assertEqual(out['primary']['limits']['B']['known_points'], 20)
        self.assertEqual(out['primary']['limits']['A']['passed_cases'], 9)
        self.assertEqual(out['primary']['guidance']['B']['passed_cases'], 19)
        self.assertEqual(out['observed_primary_lost_cases'], [])
        self.assertEqual(out['observed_D05_strict_lost_cases'], [])
        self.assertEqual(out['incomplete_pairs'], ['N05'])
        self.assertEqual(out['both_delivered_pairs'], 29)
        self.assertEqual(out['matched_history_delivered_pairs'], 25)
        self.assertFalse(out['gates']['first_segment_useful_all_B'])
        self.assertFalse(out['gates']['B_truncation_count_not_increased'])
        self.assertEqual(out['gates']['quality_selection'], 'CHUA_DU_DE_CHON_B')

    def test_sensitivity_remains_separate(self):
        out = derive(self.s, self.m, self.p, self.r)
        self.assertEqual(out['D01_count_only_sensitivity']['guidance']['B']['passed_cases'], 20)
        self.assertEqual(out['primary']['guidance']['B']['passed_cases'], 19)
        self.assertEqual(out['D05_strict']['guidance']['A']['passed_cases'], 17)
        self.assertEqual(out['primary']['guidance']['A']['passed_cases'], 18)

    def test_saved_derivation_is_reproducible(self):
        saved = json.loads((self.base / 'unblinded/quality-derived.json').read_bytes())
        self.assertEqual(derive(self.s, self.m, self.p, self.r), saved)
