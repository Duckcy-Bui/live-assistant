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

class GoCapTests(unittest.TestCase):
    def test_default_go_bytes_and_stdout_unchanged(self):
        from datetime import timedelta
        go=a.read_json(FIX/'go.json')
        start=a.timestamp(go['het_han'])-timedelta(hours=2)
        scratch=a.ROOT/'.scratch';scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as folder, patch.object(a,'now',return_value=start), patch.object(a.subprocess,'run',side_effect=AssertionError('No adb/API')):
            out=Path(folder)/'go.json';stdout=io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(a.main(['go','--run-id',go['run_id'],'--out',str(out)]),0)
            self.assertEqual(out.read_bytes(),(FIX/'go.json').read_bytes())
            self.assertEqual(stdout.getvalue().encode(),(FIX/'go-dry-run.txt').read_bytes())

    def test_a4_go_apply_and_exact_readback_with_fake_adb(self):
        from datetime import datetime
        scratch=a.ROOT/'.scratch';scratch.mkdir(exist_ok=True)
        for mismatch in (False,True):
            with self.subTest(mismatch=mismatch), tempfile.TemporaryDirectory(dir=scratch) as folder:
                calls=[]
                def fake(args,input=None,**kw):
                    calls.append((args,input))
                    raw=calls[0][1]
                    if mismatch: raw=raw.replace(b'"1000"',b'"300"')
                    return type('R',(),{'returncode':0,'stdout':raw if 'exec-out' in args else b''})()
                out=Path(folder)/'go.json';stdout=io.StringIO()
                with patch.object(a.subprocess,'run',side_effect=fake),patch.object(a,'now',return_value=datetime.fromisoformat('2026-10-24T11:00:00+07:00')),contextlib.redirect_stdout(stdout):
                    result=a.main(['go','--run-id','a4-fixture','--cap-vnd','1000','--out',str(out),'--apply','--adb','/fake/adb','--serial','fake'])
                self.assertEqual(result,2 if mismatch else 0)
                self.assertEqual(len(calls),2)
                self.assertEqual(json.loads(calls[0][1])['cap_vnd'],'1000')
                self.assertEqual(calls[0][1],out.read_bytes())
                self.assertEqual(calls[1][0][-1],'files/go/a3-run.json')
                if mismatch:self.assertIn('go_readback_mismatch',stdout.getvalue())
                else:a.validate_go(json.loads(out.read_text()),expected_cap_vnd=1000)

    def test_invalid_go_cap_never_saves_or_calls_adb(self):
        from datetime import datetime
        at=datetime.fromisoformat('2026-10-24T11:00:00+07:00')
        for cap in [True,0,-1,5001,'NaN','1e3',None]:
            with self.subTest(cap=cap),self.assertRaises(a.Blocked):a.go_payload('fixture',at,cap_vnd=cap)
        with patch.object(a,'save',side_effect=AssertionError('Must not save')),patch.object(a.subprocess,'run',side_effect=AssertionError('No adb/API')),contextlib.redirect_stdout(io.StringIO()):
            for cap in ['0','-1','5001','NaN','1e3']:
                self.assertEqual(a.main(['go','--run-id','fixture','--cap-vnd',cap,'--out','unused','--apply','--serial','fake']),2)
        self.assertEqual(a.go_payload('fixture',at,cap_vnd='5000')['cap_vnd'],'5000')

if __name__=='__main__':unittest.main()
