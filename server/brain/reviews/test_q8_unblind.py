import json
from pathlib import Path
import unittest
from server.brain.reviews.unblind_q8 import derive, transition, SCORE_SHA, MAP_SHA
from server.brain.reviews.analyze_t570_run3 import sha

BASE=Path(__file__).parent/'q8-20261025'
class Q8UnblindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=(BASE/'unblinded/scores-locked.json').read_bytes()
        cls.m=(BASE/'unblinded/mapping-opened.json').read_bytes()
        cls.p=(BASE/'analysis/blind/packet.json').read_bytes()
        cls.d=derive(cls.s,cls.m,cls.p)
    def test_sha_and_no_regrade(self):
        self.assertEqual(sha(self.s),SCORE_SHA);self.assertEqual(sha(self.m),MAP_SHA)
        scores={c['case_id']:c for c in json.loads(self.s)['cases']}
        for c in self.d['cases']:
            for a,l in c['blind_labels'].items():self.assertEqual(c[a],scores[c['case_id']][l])
    def test_all_three_pins_fail_closed(self):
        inputs=[self.s,self.m,self.p]
        for i in range(3):
            with self.subTest(i=i):
                changed=inputs.copy();changed[i]+=b' '
                with self.assertRaisesRegex(ValueError,'locked_sha_mismatch'):derive(*changed)
    def test_primary_and_strict_denominators(self):
        p=self.d['primary'];s=self.d['D05_strict']
        self.assertEqual([p['guidance'][a]['passed'] for a in ('B','BC','BCH')],[9,9,10])
        self.assertEqual([p['limits'][a]['passed'] for a in ('B','BC','BCH')],[8,10,9])
        self.assertEqual([s['guidance'][a]['passed'] for a in ('B','BC','BCH')],[9,8,10])
        self.assertTrue(all(p['guidance'][a]['max_points']==22 for a in ('B','BC','BCH')))
    def test_error_not_hidden_by_idea_total(self):
        t=self.d['transitions']['B_to_BC'];c=next(c for c in t if c['case_id']=='C01')
        self.assertTrue(c['pass_to_fail']);self.assertEqual(c['lost_ideas'],[])
    def test_loss_not_compensated_by_gain_elsewhere(self):
        t=self.d['transitions']['BC_to_BCH']
        self.assertEqual([c['case_id'] for c in t if c['lost_ideas']],['L09'])
        self.assertTrue(next(c for c in t if c['case_id']=='C01')['fail_to_pass'])
        self.assertTrue(next(c for c in t if c['case_id']=='D01')['new_truncated'])
    def test_output_reproduces(self):
        self.assertEqual(self.d,json.loads((BASE/'unblinded/quality-derived.json').read_bytes()))
