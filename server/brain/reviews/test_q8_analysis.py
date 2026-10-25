"""Small offline tests against immutable Q8 fixture; no app/model/network imports."""
import copy
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from server.brain.reviews.analyze_q8 import analyze, private_mapping, ARMS
from server.brain.reviews.analyze_t570_run3 import dist

class Q8Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=json.loads(gzip.decompress((Path(__file__).parent/'q8-20261025/result.json.gz').read_bytes()))
    def test_nearest_rank_and_median(self):
        self.assertEqual(dist([1,2,3,4,5,6,7,8,9,10]),{'n':10,'p50':5.5,'p90':9,'max':10})
    def test_full_triples_and_provenance(self):
        a,j=analyze(self.r)
        self.assertEqual(len(j),60);self.assertEqual(a['groups']['all_DONE']['all']['n'],20)
        self.assertEqual(a['groups']['matched_provenance']['all']['n'],16)
        self.assertEqual(set(a['groups']['matched_provenance']['all']['excluded_case_ids']),{'N04','L02','L03','C05'})
        self.assertEqual([a['groups']['all_DONE']['all'][x]['tts_proxy_le_3500']['passed'] for x in ARMS],[6,7,9])
    def test_pairing_independent_of_result_order(self):
        r=copy.deepcopy(self.r);r['results'].reverse();r['attempt_trace'].reverse();r['request_payloads'].reverse()
        self.assertEqual(analyze(r)[0],analyze(self.r)[0])
    def test_duplicate_and_missing_usage_rejected(self):
        r=copy.deepcopy(self.r);r['results'].append(r['results'][0])
        with self.assertRaisesRegex(ValueError,'duplicate_pair_arm'):analyze(r)
        r=copy.deepcopy(self.r)
        next(e for e in r['attempt_trace'] if e['type']=='attempt_end')['usage']=None
        with self.assertRaisesRegex(ValueError,'usage_missing'):analyze(r)
    def test_failed_is_excluded_not_zero(self):
        r=copy.deepcopy(self.r);r['results'][0]['status']='FAILED';a,_=analyze(r)
        self.assertEqual(a['groups']['all_DONE']['all']['n'],19)
        self.assertNotIn(r['results'][0]['arm'],a['pairs'][0]['metrics'])
    def test_mapping_stable_and_bound(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'private.json';m,h=private_mapping(p,'a'*64,self.r['plan']['pairs'])
            self.assertEqual(private_mapping(p,'a'*64,self.r['plan']['pairs']),(m,h))
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            self.assertTrue(all({v[k] for k in ('P','Q','R')}==set(ARMS) for v in m['pairs'].values()))
            with self.assertRaisesRegex(ValueError,'mapping_source'):private_mapping(p,'b'*64,self.r['plan']['pairs'])
    def test_budget_sum_and_cache_read(self):
        a,_=analyze(self.r)
        self.assertEqual(a['cost_vnd'],{'B':'181.04856250','BC':'137.06306250','BCH':'132.19375000'})
        self.assertEqual([a['cache'][x]['all_payloads']['read_requests'] for x in ARMS],[13,19,19])
        self.assertEqual(a['hint']['BCH']['used_true'],20)
