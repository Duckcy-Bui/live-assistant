"""QA 1bceb06: default A3 byte EQ + biên A4; SQLite/JSON giả, chặn mọi I/O ngoài file."""
from copy import deepcopy
from datetime import timedelta
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(os.environ['QA_A4_PARAMS_ROOT']).resolve()
KEYS={str(Path.home()/'.config/shopaikey'/n) for n in ('key','live-assistant.key')}
def guard(ev,args):
    if ev=='open' and isinstance(args[0],(str,bytes,os.PathLike)) and str(Path(os.fsdecode(args[0])).absolute()) in KEYS:raise AssertionError('key blocked')
    if ev in ('socket.bind','socket.connect','socket.connect_ex','socket.sendto','socket.getaddrinfo','subprocess.Popen'):raise AssertionError('I/O blocked')
sys.addaudithook(guard)
sys.path.insert(0,str(ROOT))
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
A=load('new_params',ROOT/'android/tools/a3_doi_soat.py')
B=load('old_params',ROOT/'.scratch/a3_baseline.py');B.ROOT=ROOT
FIX=ROOT/'android/tools/fixtures/a3-doi-soat'

class ParamsReview(unittest.TestCase):
    def setUp(self):
        self.go=A.read_json(FIX/'go.json');self.ledger=A.read_json(FIX/'ledger.json')
        self.before=A.read_json(FIX/'usage-before.json');self.after=A.read_json(FIX/'usage-after.json')
    def equivalent(self,ledger,before,after,go):
        values=[]
        for m in (B,A):
            try:values.append(('returned',m.dump(m.compare(ledger,before,after,go)).encode()))
            except m.Blocked as e:values.append(('blocked',str(e)))
        self.assertEqual(values[0],values[1])
    def test_default_a3_corpus_byte_equivalent(self):
        self.equivalent(self.ledger,self.before,self.after,self.go)
        self.assertEqual(A.dump(A.compare(self.ledger,self.before,self.after,self.go)).encode(),(FIX/'report.json').read_bytes())
        for change in (lambda d:d.update(drain_confirmed_by_operator=False),lambda d:d.update(other_pending_count=1),lambda d:d['rows'][0].update(status='unknown',reserved=d['rows'][0]['amount']),lambda d:d['rows'][0].update(status='reserved',reserved=d['rows'][0]['amount']),lambda d:d['rows'].append({**d['rows'][0],'id':'extra1'}),lambda d:d['rows'][0].update(run_id='wrong'),lambda d:d['rows'][0].update(run_cap_vnd='1000')):
            data=deepcopy(self.ledger);change(data)
            if len(data['rows'])>1:data['total_vnd']=str(sum(A.money(r['amount']) for r in data['rows']))
            self.equivalent(data,self.before,self.after,self.go)
        for key,value in [('vnd_per_usd','1'),('total_usage_cents','0'),('at','2026-10-25T11:00:00+07:00')]:
            after={**self.after,key:value};self.equivalent(self.ledger,self.before,after,self.go)
    def test_default_go_json_and_stdout_exact_baseline(self):
        at=A.timestamp(self.go['het_han'])-timedelta(hours=2)
        self.assertEqual(A.dump(A.go_payload(self.go['run_id'],at)).encode(),B.dump(B.go_payload(self.go['run_id'],at)).encode())
        with tempfile.TemporaryDirectory(dir=ROOT/'.scratch') as folder:
            outputs=[]
            for n,m in enumerate((B,A)):
                out=Path(folder)/f'go-{n}';stream=io.StringIO()
                with patch.object(m,'now',return_value=at),contextlib.redirect_stdout(stream):rc=m.main(['go','--run-id',self.go['run_id'],'--out',str(out)])
                self.assertEqual(rc,0);outputs.append((out.read_bytes(),stream.getvalue().encode()))
            self.assertEqual(outputs[0],outputs[1]);self.assertEqual(outputs[1][0],(FIX/'go.json').read_bytes())
    def test_cap_domains_before_save_or_adb(self):
        for cap in ('0','-1','5001','NaN','Infinity','1e3','1e-1000000'):
            with patch.object(A,'save',side_effect=AssertionError('save forbidden')),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(A.main(['go','--run-id','fixture','--cap-vnd',cap,'--out','unused','--apply','--serial','fake']),2)
        for cap in ('0.01','1000','5000'):
            go=A.go_payload('fixture',A.timestamp(self.before['at']),cap_vnd=cap)
            self.assertEqual(A.money(go['cap_vnd']),A.money(cap))
    def a4(self):
        self.go['cap_vnd']='1000'
        base=self.ledger['rows'][0]
        self.ledger['rows']=[{**base,'id':f'fake-{i}','run_cap_vnd':'1000','amount':'10','reserved':'10','status':'final'} for i in range(17)]
        self.ledger['total_vnd']='170';self.before.update(total_usage_cents='0',vnd_per_usd='1000');self.after.update(total_usage_cents='17',vnd_per_usd='1000')
    def test_a4_caps_limits_and_unknown_not_refunded(self):
        self.a4();options=dict(expected_cap_vnd=1000,max_requests=17)
        self.assertEqual(A.compare(self.ledger,self.before,self.after,self.go,**options)['status'],'MATCH')
        r=A.compare(self.ledger,self.before,self.after,self.go,expected_cap_vnd=1000,max_requests=16)
        self.assertIn('more_than_max_requests',r['reasons'])
        self.ledger['rows'][0]['status']='unknown'
        r=A.compare(self.ledger,self.before,self.after,self.go,**options)
        self.assertEqual(r['status'],'BLOCKED');self.assertEqual(r['unknown'],1);self.assertEqual(A.money(r['ledger_vnd']),170)
        self.assertTrue(r['within_10pct_arithmetic_only'])
    def test_valid_a4_go_and_readback_only_fake_adb(self):
        go=A.go_payload('FAKE-NOT-GO',A.timestamp(self.before['at']),cap_vnd='1000');sent=[]
        def fake(args,input=None,**kw):
            if input is not None:sent.append(input);reply=b''
            else:reply=sent[0].replace(b'"1000"',b'"300"')
            return type('Result',(),dict(returncode=0,stdout=reply))()
        with patch.object(A.subprocess,'run',side_effect=fake),self.assertRaisesRegex(A.Blocked,'go_readback_mismatch'):
            A.Adb('/FAKE/adb','FAKE').put_go(go)
        self.assertEqual(len(sent),1);self.assertEqual(json.loads(sent[0])['cap_vnd'],'1000')
    def test_a4_tool_default_dependency_cli_no_override(self):
        from bench import android_a4 as tool
        self.assertEqual(Path(tool.ROOT),ROOT)
        with tempfile.TemporaryDirectory(dir=ROOT/'.scratch') as d:
            folder=Path(d);args=[]
            for p in (ROOT/'tests/fixtures/android-a4').glob('*.json'):
                dest=folder/p.name;dest.write_bytes(p.read_bytes());dest.chmod(0o600);args+=['--'+p.stem,str(dest)]
            out=folder/'report';stream=io.StringIO()
            with contextlib.redirect_stdout(stream):rc=tool.main([*args,'--out',str(out)])
            self.assertEqual(rc,0);r=json.loads(out.read_text())
            self.assertEqual(r['statuses'],dict(guidance='PASS',limits='PASS',wer='PASS',latency='PASS',cost='PASS'))
            self.assertEqual(r['full_a4_acceptance'],'UNASSESSED');self.assertEqual(out.stat().st_mode&0o777,0o600)
            self.assertNotIn('Câu hỏi fixture',out.read_text())

if __name__=='__main__':unittest.main()
