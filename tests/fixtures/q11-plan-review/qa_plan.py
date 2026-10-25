from collections import Counter
from decimal import Decimal as D
import hashlib,json,re,subprocess,unittest
from pathlib import Path
ROOT=Path('/tmp/laqa-q11-9311fcb')
V=json.loads((ROOT/'server/brain/reviews/Q11-PLAN-BOUNDS.json').read_text())

class PlanTests(unittest.TestCase):
    def test_all_row_money_by_independent_decimal(self):
        rate=V['rate'];exchange=D(str(V['credit_to_vnd']));adjust=D(str(rate['adjustment']))
        incoming=max(D(str(rate[k])) for k in ('input','cacheRead','cacheWrite'))
        totals={}
        self.assertEqual(len(V['rows']),75) # BCH240 + B2 options240/320, not a three-arm run.
        for row in V['rows']:
            key=f'{row["arm"]}_{row["max_tokens"]}';totals.setdefault(key,[D(0),D(0)])
            for i,suffix in enumerate(('min','max')):
                expected=(D(row[f'input_bound_{suffix}'])*incoming+D(row['max_tokens'])*D(str(rate['completion'])))*adjust*exchange/D(1000000)
                self.assertEqual(expected,D(row[f'reserve_{suffix}_vnd']));totals[key][i]+=expected
        for key,values in totals.items():
            self.assertEqual(values,[D(V['totals'][key][f'reserve_{k}_vnd']) for k in ('min','max')])
        self.assertEqual(totals['B2_320'][1],D('1213.33875'))
        self.assertEqual(totals['BCH_240'][1]+totals['B2_320'][1],D('2343.2540625'))
        self.assertLess(totals['B2_320'][1],D(1250));self.assertLess(totals['BCH_240'][1]+totals['B2_320'][1],D(2500))
        self.assertEqual(totals['B2_320'][1]-totals['B2_240'][1],D('32.5'))
        self.assertEqual(totals['B2_240'][1]-totals['BCH_240'][1],D('50.9234375'))

    def test_source_and_po_pins(self):
        for group in ('source_sha256','profile_source_sha256'):
            for p,h in V[group].items():self.assertEqual(hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),h)
        doc=json.loads((ROOT/'server/brain/t581-b2.json').read_text())
        raw=subprocess.check_output(['git','show',doc['po_commit']+':'+doc['po_document']],cwd=ROOT)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),doc['po_document_sha256'])
        texts=re.findall(r'```text\n(.*?)```',raw.decode().split('## 6.',1)[1],re.S)
        self.assertEqual(texts,[v['text'] for v in doc['overlays'].values()])
        for v in doc['overlays'].values():self.assertEqual(hashlib.sha256(v['text'].encode()).hexdigest(),v['b2_sha256'])

    def test_schedule_and_common_cases_independent_from_spec(self):
        spec=json.loads((ROOT/'server/brain/t5.70-plan.json').read_text())
        common={p['case_id'] for p in spec['pairs'] if p['mode']=='key'}
        self.assertEqual(len(common),20);self.assertNotIn('C04',common)
        pairs=V['pairs'];self.assertEqual(len(pairs),21)
        self.assertEqual({p['case_id'] for p in pairs},common|{'C04'})
        self.assertEqual(Counter(p['order'][0] for p in pairs),dict(BCH=11,B2=10))
        schedule=V['schedule'];self.assertEqual(len(schedule),50)
        for arm in ('BCH','B2'):
            rs=[r for r in schedule if r['arm']==arm]
            self.assertEqual(Counter(r['kind'] for r in rs),dict(warmup=1,scored=21,prelude=3))
            self.assertEqual({r['case_id'] for r in rs if r['kind']=='prelude'},{'C05','L02','L03'})
            self.assertEqual({r['case_id'] for r in rs if r.get('comparison')=='common_Q8_20'},common)
            for i,r in enumerate(schedule):
                if r['arm']==arm and r['kind']=='prelude':
                    self.assertEqual(schedule[i+1]['arm'],arm);self.assertEqual(schedule[i+1]['case_id'],r['case_id'])
                    self.assertEqual(schedule[i+1]['kind'],'scored')

    def test_no_product_or_live_binding_changes(self):
        paths=subprocess.check_output(['git','diff','9311fcb^','9311fcb','--name-only'],cwd=ROOT,text=True).splitlines()
        self.assertEqual(len(paths),6)
        self.assertFalse(any(p.startswith(('profiles/','config/','server/brain/t570_entrypoint')) for p in paths))
        self.assertIsNone(V['selected_candidate_max_tokens'])
        self.assertEqual(V['state'],'DESIGN_ONLY_NOT_EXECUTABLE_NOT_GO')
        for option in V['condition_options'].values():
            self.assertIs(option['hedge_enabled'],False);self.assertIs(option['cache_system_prompt'],True)
            self.assertEqual(option['stt_hint_ms'],250)
