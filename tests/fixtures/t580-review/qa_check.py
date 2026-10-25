"""Đối chiếu độc lập T5.80 bằng Git raw, không gọi analyzer peer."""
import csv, gzip, hashlib, json, math, statistics, subprocess, unittest
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('/tmp/laqa-t580-6eba147/server/brain/reviews')
V = json.loads((BASE/'l57-breakdown/evidence.json').read_text())
ROWS = V['requests']
def git(ref, path): return subprocess.check_output(['git','show',f'{ref}:{path}'])
def digest(b): return hashlib.sha256(b).hexdigest()
def correlation(x, y):
    if len(x)<3 or len(set(x))<2 or len(set(y))<2: return None
    return statistics.correlation(x,y)
def rank(x):
    ordered=sorted(enumerate(x),key=lambda v:v[1]);out=[0]*len(x);i=0
    while i<len(x):
        j=i+1
        while j<len(x) and ordered[j][1]==ordered[i][1]: j+=1
        for k in range(i,j):out[ordered[k][0]]=(i+1+j)/2
        i=j
    return out
def distribution(x):
    x=sorted(x)
    return dict(n=len(x),p50=statistics.median(x) if x else None,
                p90=x[math.ceil(.9*len(x))-1] if x else None,max=max(x) if x else None)

class IndependentTests(unittest.TestCase):
    def test_manifest(self):
        for name, sha in json.loads((BASE/'l57-breakdown/SHA256.json').read_text())['files'].items():
            self.assertEqual(digest((BASE/name).read_bytes()),sha)
    def test_attempts_and_stages_from_original(self):
        self.assertEqual(Counter(r['run'] for r in ROWS),dict(run3=68,q7=4,q8=72))
        self.assertEqual(len({r['attempt_id'] for r in ROWS}),144)
        max_residual=0
        for run,p in V['sources'].items():
            raw=gzip.decompress(git(p['report_commit'],p['path']))
            self.assertEqual(digest(raw),p['raw_sha256']);src=json.loads(raw)
            starts={e['attempt_id']:e for e in src['attempt_trace'] if e['type']=='attempt_start'}
            ends={e['attempt_id']:e for e in src['attempt_trace'] if e['type']=='attempt_end'}
            payload={p['attempt_id']:p for p in src['request_payloads']}
            records=src['results']+src['prelude_results']+src['warmup_results']
            for row in (r for r in ROWS if r['run']==run):
                rid=row['attempt_id'];s,e,p=starts[rid],ends[rid],payload[rid]
                joined=[r for r in records if r.get('session_id')==p['session_id'] and r.get('turn')==s['turn']]
                self.assertEqual(len(joined),1);r=joined[0]
                self.assertEqual(row['header_ms'],e['header_ms']);self.assertEqual(row['ttft_ms'],e['ttft_ms'])
                self.assertEqual(row['input_total'],sum(e['usage'][k] for k in ('input_tokens','cache_read_tokens','cache_write_tokens')))
                self.assertEqual(row['output_tokens'],e['usage']['output_tokens'])
                if row['kind']!='scored' or r['status']!='DONE':
                    self.assertNotIn('total_ms',row);continue
                t=r['timing'];parts=[s['at_ms']-t['turn_final_ms'],e['header_ms'],e['ttft_ms']-e['header_ms'],
                    t['first_sentence_ready_ms']-t['llm_first_text_ms'],t['tts_first_byte_ms']-t['first_sentence_ready_ms']]
                total=t['tts_first_byte_ms']-t['turn_final_ms'];residual=total-sum(parts)
                self.assertAlmostEqual(row['total_ms'],total)
                self.assertAlmostEqual(row['clock_residual_ms'],residual)
                self.assertLess(abs(residual),1);max_residual=max(max_residual,abs(residual))
        self.assertLess(max_residual,.26)
    def test_distributions_and_means(self):
        for group,stats in V['stages_key_only'].items():
            rows=[r for r in ROWS if r['run']+'/'+r['arm']==group and r['mode']=='key' and 'total_ms' in r]
            self.assertEqual(len(rows),stats['n'])
            for key,got in stats['metrics'].items():self.assertEqual(distribution([r[key] for r in rows]),got)
            for key,got in stats['mean_components'].items():self.assertAlmostEqual(statistics.mean(r[key] for r in rows),got)
    def test_correlations_independent_tied_rank(self):
        for group,values in V['correlations'].items():
            def included(r):
                if group=='all_requests':return True
                run,*suffix=group.split('/')
                return r['run']==run and (not suffix or (r['kind']=='scored' if suffix[0]=='scored' else r['image_bytes']>0 if suffix[0]=='image_only' else r['arm']==suffix[0]))
            rows=[r for r in ROWS if included(r)]
            for metric,got in values.items():
                feature,target=metric.split('/');pairs=[(r[feature],r[target]) for r in rows if r[feature] is not None and r[target] is not None]
                x,y=map(list,zip(*pairs));self.assertEqual(got['n'],len(x))
                for name,value in [('pearson',correlation(x,y)),('spearman',correlation(rank(x),rank(y)))]:
                    if value is None:self.assertIsNone(got[name])
                    else:self.assertAlmostEqual(value,got[name],places=12)
    def test_cap_and_no_invented_stop_reason(self):
        cap=[r for r in ROWS if r['output_tokens']==r['max_tokens']]
        self.assertEqual({(r['run'],r['arm'],r['case_id']) for r in cap},{('run3','B','D01'),('q8','BCH','D01')})
        self.assertTrue(all(r['provider_stop_reason'] is None for r in ROWS))
        for r in ROWS:
            if (r['run'],r['arm'],r['case_id']) in [('q8','BC','C01'),('q8','BCH','L09')]:self.assertLess(r['output_tokens'],240)
    def test_csv_and_history(self):
        with (BASE/'l57-breakdown/requests.csv').open() as f: csvrows=list(csv.DictReader(f))
        self.assertEqual(len(csvrows),144)
        self.assertEqual([r['attempt_id'] for r in csvrows],[r['attempt_id'] for r in ROWS])
        self.assertTrue(all(r['history_verified'] for r in ROWS))
