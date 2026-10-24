"""SQLite giả + subprocess/mock adb, tuyệt đối không chạy adb thật/HTTP/key."""
import contextlib
import copy
from datetime import datetime,timedelta
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import a3_doi_soat as a


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        scratch=a.ROOT/'.scratch';scratch.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=scratch,prefix='test-a3-');self.root=Path(self.tmp.name)
        self.start=datetime.fromisoformat('2026-10-24T10:00:00+07:00')
        self.end=self.start+timedelta(minutes=10)
        self.go=a.go_payload('a3-fixture',self.start)
        self.db=self.root/'ledger.db'
        self.make_db()
        self.before={'at':self.start.isoformat(),'total_usage_cents':'100','vnd_per_usd':3250,'endpoint':a.ENDPOINT,'ledger':{'total_vnd':9999}}
        self.after={**self.before,'at':self.end.isoformat(),'total_usage_cents':'101'}
    def tearDown(self):self.tmp.cleanup()
    def make_db(self):
        with sqlite3.connect(self.db) as c:
            c.execute('''CREATE TABLE requests(id TEXT PRIMARY KEY,day TEXT,reserved TEXT,amount TEXT,
                status TEXT,bucket TEXT,speculative INTEGER,wall_ms INTEGER,mono_ms INTEGER,run_id TEXT,run_cap_vnd TEXT)''')
            c.execute('PRAGMA user_version=2')
            c.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?,?)',('r1','2026-10-24','40','32.5','estimated','fixture:1:0',0,int((self.start+timedelta(minutes=1)).timestamp()*1000),1,'a3-fixture','300'))
            # Ngoài cohort, không được cộng/đưa bucket vào export.
            c.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?,?)',('old','2026-10-23','999','99','final','NOT_EXPORTED',0,1,1,None,None))
    def snapshot(self):return a.extract(self.db,'a3-fixture',drained=True,captured_at=self.end)
    def test_go_fixed_scope_expiry_and_midnight(self):
        self.assertEqual(set(self.go),{'version','run_id','cap_vnd','go_ref','het_han'})
        self.assertEqual(self.go['cap_vnd'],'300');self.assertEqual(self.go['go_ref'],'L-60')
        self.assertEqual(a.timestamp(self.go['het_han'])-self.start,timedelta(hours=2))
        for bad in ['../run','r;cmd','',"r'bad"]:
            with self.assertRaises(a.Blocked):a.go_payload(bad,self.start)
        with self.assertRaises(a.Blocked):a.go_payload('r',self.start.replace(hour=23))
    def test_fake_database_whitelist_and_exact_cost(self):
        s=self.snapshot();self.assertEqual(s['total_vnd'],'32.5');self.assertEqual(len(s['rows']),1)
        self.assertEqual(set(s['rows'][0]),set(a.COLUMNS));self.assertNotIn('NOT_EXPORTED',a.dump(s))
        result=a.compare(s,self.before,self.after,self.go)
        self.assertEqual(result['status'],'MATCH');self.assertEqual(a.Decimal(result['diff_vnd']),a.Decimal(0))
        self.assertEqual(result['shop_delta_vnd'],'32.50')
    def test_pending_unknown_never_match_even_when_arithmetic_matches(self):
        for status in ['reserved','unknown']:
            s=self.snapshot();s['rows'][0].update(status=status,reserved='32.5')
            r=a.compare(s,self.before,self.after,self.go)
            self.assertTrue(r['within_10pct_arithmetic_only']);self.assertEqual(r['status'],'BLOCKED')
        s=self.snapshot();s['other_pending_count']=1
        self.assertIn('pending_reserved',a.compare(s,self.before,self.after,self.go)['reasons'])
        s=self.snapshot();s['drain_confirmed_by_operator']=False
        self.assertIn('drain_not_confirmed',a.compare(s,self.before,self.after,self.go)['reasons'])
    def test_ten_percent_boundary_and_run_cap(self):
        for value,expected in [('35.75',True),('35.75000001',False),('29.25',True),('29.24999999',False)]:
            s=self.snapshot();s['rows'][0]['amount']=s['total_vnd']=value
            r=a.compare(s,self.before,self.after,self.go)
            self.assertEqual(r['within_10pct_arithmetic_only'],expected)
        s=self.snapshot();s['rows'][0]['amount']=s['total_vnd']='301'
        after={**self.after,'total_usage_cents':str(100+a.Decimal('301')/a.Decimal('32.5'))}
        self.assertIn('run_cap_exceeded',a.compare(s,self.before,after,self.go)['reasons'])
    def test_snapshot_scope_rate_day_errors_fail_closed(self):
        changes=[('vnd_per_usd',1),('endpoint','wrong'),('at','2026-10-25T00:01:00+07:00'),('at',self.before['at']),('total_usage_cents','99')]
        for key,val in changes:
            with self.assertRaises(a.Blocked):a.compare(self.snapshot(),self.before,{**self.after,key:val},self.go)
        for field,value in [('run_id','other'),('run_cap_vnd','1000'),('day','2026-10-23'),('wall_ms',0)]:
            s=self.snapshot();s['rows'][0][field]=value
            with self.assertRaises(a.Blocked):a.compare(s,self.before,self.after,self.go)
        s=self.snapshot();s['rows'].append(s['rows'][0].copy())
        with self.assertRaises(a.Blocked):a.compare(s,self.before,self.after,self.go)
    def test_zero_shop_or_empty_run_is_not_success(self):
        s=self.snapshot();s['rows'][0]['amount']=s['total_vnd']='0'
        r=a.compare(s,self.before,{**self.after,'total_usage_cents':'100'},self.go)
        self.assertIn('no_paid_usage_evidence',r['reasons'])
        s['rows']=[]
        with self.assertRaises(a.Blocked):a.compare(s,self.before,self.after,self.go)
    def test_json_duplicate_nonfinite_and_money_unsafe_rejected(self):
        p=self.root/'bad.json'
        for text in ['{"x":1,"x":2}','{"x":NaN}']:
            p.write_text(text)
            with self.assertRaises(a.Blocked):a.read_json(p)
        for value in [True,'-1','NaN','1e999','1e-999',None]:
            with self.assertRaises(a.Blocked):a.money(value)
    def test_local_cli_dry_run_flow_and_no_adb(self):
        go=self.root/'go.json';snap=self.root/'rows.json';b=self.root/'before.json';c=self.root/'after.json';report=self.root/'report.json'
        b.write_text(json.dumps(self.before));c.write_text(json.dumps(self.after))
        with patch.object(a,'now',return_value=self.end),patch.object(a.subprocess,'run',side_effect=AssertionError('No adb')):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(a.main(['go','--run-id','a3-fixture','--out',str(go)]),0)
                self.assertEqual(a.main(['collect','--run-id','a3-fixture','--sqlite',str(self.db),'--drain-clean','--out',str(snap)]),0)
                self.assertEqual(a.main(['compare','--go',str(go),'--ledger',str(snap),'--usage-before',str(b),'--usage-after',str(c),'--out',str(report)]),0)
        self.assertEqual(json.loads(report.read_text())['status'],'MATCH')
        self.assertEqual(go.stat().st_mode & 0o777,0o600)
        with self.assertRaises(FileExistsError):a.save(go,{})
    def test_fake_adb_readback_argv_and_fixed_paths(self):
        calls=[];raw=a.dump(self.go).encode()
        def fake(args,input=None,capture_output=None,timeout=None):
            calls.append((args,input))
            return type('R',(),{'returncode':0,'stdout':raw if 'exec-out' in args else b''})()
        with patch.object(a.subprocess,'run',side_effect=fake):a.Adb('/fake/adb','fixture-serial').put_go(self.go)
        self.assertEqual(len(calls),2);self.assertEqual(calls[0][1],raw)
        self.assertEqual(calls[1][0][-1],'files/go/a3-run.json')
        self.assertIn('test ! -e files/go/a3-run.json',calls[0][0][-1])
    def test_remote_pair_consistency_and_cleanup_with_fake_adb(self):
        raw=self.db.read_bytes()
        class Fake:
            def __init__(self,changed=False):self.n=0;self.changed=changed
            def ledger_pair(self):
                self.n+=1
                return (raw+(b'x' if self.changed and self.n==2 else b''),None)
        scratch=self.root/'scratch'
        result=a.collect_remote(Fake(),scratch,'a3-fixture',True)
        self.assertEqual(result['total_vnd'],'32.5');self.assertEqual(list(scratch.iterdir()),[])
        with self.assertRaises(a.Blocked):a.collect_remote(Fake(True),scratch,'a3-fixture',True)
        with self.assertRaises(a.Blocked):a.collect_remote(Fake(),scratch,'a3-fixture',False)
        self.assertEqual(list(scratch.iterdir()),[])
    def test_fake_capture_keeps_uncheckpointed_wal_rows(self):
        writer=sqlite3.connect(self.db)
        try:
            writer.execute('PRAGMA journal_mode=WAL');writer.execute('PRAGMA wal_autocheckpoint=0')
            writer.execute("UPDATE requests SET amount='33' WHERE id='r1'");writer.commit()
            db=self.db.read_bytes();wal=Path(str(self.db)+'-wal').read_bytes()
            class Fake:
                def ledger_pair(self):return db,wal
            result=a.collect_remote(Fake(),self.root/'wal-scratch','a3-fixture',True)
            self.assertEqual(result['total_vnd'],'33')
        finally:writer.close()

    def test_wrong_schema_and_amount_mismatch_fail_closed(self):
        with sqlite3.connect(self.db) as c:c.execute('PRAGMA user_version=1')
        with self.assertRaises(a.Blocked):self.snapshot()
        with sqlite3.connect(self.db) as c:
            c.execute('PRAGMA user_version=2');c.execute("UPDATE requests SET status='unknown' WHERE id='r1'")
        with self.assertRaises(a.Blocked):self.snapshot()

if __name__=='__main__':unittest.main()
