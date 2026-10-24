"""A4 parameters only; immutable A3 fixtures, no adb/API."""
import contextlib
import copy
import io
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import a3_doi_soat as a

FIX=Path(__file__).parent/'fixtures/a3-doi-soat'

class ParamsTests(unittest.TestCase):
    def setUp(self):
        self.go=a.read_json(FIX/'go.json');self.ledger=a.read_json(FIX/'ledger.json')
        self.before=a.read_json(FIX/'usage-before.json');self.after=a.read_json(FIX/'usage-after.json')
    def a4(self,n=17):
        self.go['cap_vnd']='1000'
        base=self.ledger['rows'][0]
        self.ledger['rows']=[{**base,'id':f'r{i}','run_cap_vnd':'1000','amount':'10','reserved':'20','status':'final'} for i in range(n)]
        self.ledger['total_vnd']=str(n*10)
        self.before['total_usage_cents']='0';self.before['vnd_per_usd']='1000'
        self.after['total_usage_cents']=str(n);self.after['vnd_per_usd']='1000'
    def test_default_a3_report_exact_bytes(self):
        actual=a.dump(a.compare(self.ledger,self.before,self.after,self.go)).encode()
        self.assertEqual(actual,(FIX/'report.json').read_bytes())
        self.assertEqual(actual,a.dump(a.compare(self.ledger,self.before,self.after,self.go,expected_cap_vnd=300,max_requests=5)).encode())
    def test_a4_plan_limit_and_cap(self):
        self.a4()
        self.assertEqual(a.validate_go(self.go,expected_cap_vnd=1000,max_requests=17),self.go)
        r=a.compare(self.ledger,self.before,self.after,self.go,expected_cap_vnd=1000,max_requests=17)
        self.assertEqual(r['status'],'MATCH');self.assertEqual(r['requests'],17)
        r=a.compare(self.ledger,self.before,self.after,self.go,expected_cap_vnd=1000,max_requests=16)
        self.assertIn('more_than_max_requests',r['reasons'])
        with self.assertRaises(a.Blocked):a.compare(self.ledger,self.before,self.after,self.go)
        self.ledger['rows'][0]['amount']='841';self.ledger['total_vnd']='1001';self.after['total_usage_cents']='100.1'
        self.assertIn('run_cap_exceeded',a.compare(self.ledger,self.before,self.after,self.go,expected_cap_vnd=1000,max_requests=17)['reasons'])
    def test_scope_and_unknown_still_block(self):
        self.a4(1)
        self.ledger['rows'][0].update(status='unknown',reserved='10')
        r=a.compare(self.ledger,self.before,self.after,self.go,expected_cap_vnd=1000,max_requests=17)
        self.assertEqual(r['status'],'BLOCKED');self.assertIn('unknown_retained',r['reasons'])
        self.ledger['rows'][0]['run_cap_vnd']='300'
        with self.assertRaises(a.Blocked):a.compare(self.ledger,self.before,self.after,self.go,expected_cap_vnd=1000,max_requests=17)
    def test_invalid_parameters_fail_closed(self):
        for cap in [True,0,-1,5001,'NaN','1e3',None]:
            with self.subTest(cap=cap),self.assertRaises(a.Blocked):a.validate_go(self.go,expected_cap_vnd=cap)
        for limit in [True,0,-1,1.5,'17',None]:
            with self.subTest(limit=limit),self.assertRaises(a.Blocked):a.validate_go(self.go,max_requests=limit)
    def test_cli_a3_byte_identical_and_a4_override(self):
        scratch=a.ROOT/'.scratch';scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as folder,patch.object(a.subprocess,'run',side_effect=AssertionError('No adb/API')):
            root=Path(folder)
            def run(name,extra):
                paths=[]
                for flag,value in [('ledger',self.ledger),('usage-before',self.before),('usage-after',self.after),('go',self.go)]:
                    p=root/(name+flag+'.json');p.write_text(json.dumps(value,ensure_ascii=False,default=str));paths+=['--'+flag,str(p)]
                out=root/(name+'out.json');stream=io.StringIO()
                with contextlib.redirect_stdout(stream):rc=a.main(['compare',*paths,'--out',str(out),*extra])
                self.assertEqual(rc,0);self.assertEqual(stream.getvalue().encode(),out.read_bytes())
                return out.read_bytes()
            self.assertEqual(run('a3',[]),(FIX/'report.json').read_bytes())
            self.a4()
            r=json.loads(run('a4',['--expected-cap-vnd','1000','--max-requests','17']))
            self.assertEqual(r['status'],'MATCH')

if __name__=='__main__':unittest.main()
