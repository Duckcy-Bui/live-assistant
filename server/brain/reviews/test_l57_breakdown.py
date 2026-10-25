"""Offline statistics/identity regression; no provider or model startup."""
import json,unittest
from pathlib import Path
from server.brain.reviews.analyze_l57_breakdown import ranks,corr,extract,analyze
class BreakdownTests(unittest.TestCase):
 def test_tied_ranks_and_constant_not_zero(self):
  self.assertEqual(ranks([3,1,1,2]),[4,1.5,1.5,3]);self.assertIsNone(corr([1,1,1],[2,3,4]))
  self.assertAlmostEqual(corr([1,2,3],[3,2,1]),-1)
 def test_rebuild_source_hashes_and_stats(self):
  rows,p,e,f=extract();v=json.loads((Path(__file__).parent/'l57-breakdown/evidence.json').read_bytes())
  self.assertEqual(rows,v['requests']);self.assertEqual(p,v['sources']);self.assertEqual(e,v['excluded_scored'])
  self.assertEqual(analyze(rows),{k:v[k] for k in ('stages_key_only','correlations','strata')})
  self.assertEqual(len(rows),144);self.assertTrue(all(r['history_verified'] for r in rows))
 def test_nonadditive_quantiles_not_used_for_identity(self):
  v=json.loads((Path(__file__).parent/'l57-breakdown/evidence.json').read_bytes())
  for r in v['requests']:
   if 'total_ms' in r:
    self.assertLess(abs(r['clock_residual_ms']),1)
  self.assertEqual([v['stages_key_only'][k]['n'] for k in ['run3/A','run3/B','q7/A','q7/B','q8/B','q8/BC','q8/BCH']],[20,19,1,1,20,20,20])
 def test_dimension_variation_unavailable_and_cap_reason_unknown(self):
  v=json.loads((Path(__file__).parent/'l57-breakdown/evidence.json').read_bytes())
  self.assertEqual({(r['image_w'],r['image_h']) for r in v['requests'] if r['image_bytes']},{(1280,720)})
  self.assertIsNone(v['correlations']['q8/image_only']['image_w/header_ms']['spearman'])
  capped=[r for r in v['requests'] if r['output_tokens']==r['max_tokens']]
  self.assertEqual({(r['run'],r['arm'],r['case_id']) for r in capped},{('run3','B','D01'),('q8','BCH','D01')})
  self.assertTrue(all(r['provider_stop_reason'] is None for r in capped))
