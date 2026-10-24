"""Probes QA: chỉ SQLite/shell giả trong thư mục QA; không adb/network/key."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta

SRC = Path(os.environ['QA_A3_TOOL_SOURCE']).resolve()
spec = importlib.util.spec_from_file_location('qa_reviewed_a3_tool', SRC)
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class QaA3ToolReview(unittest.TestCase):
    def setUp(self):
        folder = a.ROOT / '.scratch'
        folder.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(prefix='qa-reconcile-', dir=folder)
        self.root = Path(self.tmp.name)
        self.start = datetime.fromisoformat('2026-10-24T10:00:00+07:00')
        self.end = self.start + timedelta(minutes=5)
        self.go = a.go_payload('qa-a3-run', self.start)
        self.before = dict(at=self.start.isoformat(), endpoint=a.ENDPOINT,
                           total_usage_cents='100.125', vnd_per_usd='3250')
        self.after = dict(self.before, at=self.end.isoformat(), total_usage_cents='101.125')
        self.db = self.root / 'ledger.db'
        with sqlite3.connect(self.db) as con:
            con.execute('PRAGMA user_version=2')
            con.execute('CREATE TABLE requests(id TEXT PRIMARY KEY,day TEXT,reserved TEXT,amount TEXT,'
                        'status TEXT,bucket TEXT,speculative INTEGER,wall_ms INTEGER,mono_ms INTEGER,'
                        'run_id TEXT,run_cap_vnd TEXT)')
            con.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                        ('qa-1','2026-10-24','40','32.5','estimated','NOT_FOR_EXPORT',0,
                         int((self.start+timedelta(minutes=1)).timestamp()*1000),0,'qa-a3-run','300'))

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self):
        return a.extract(self.db,'qa-a3-run',drained=True,captured_at=self.end)

    def test_local_output_exclusive_and_private(self):
        out = self.root/'out.json'
        a.save(out,self.go)
        raw = out.read_bytes()
        self.assertEqual(out.stat().st_mode & 0o777,0o600)
        with self.assertRaises(FileExistsError): a.save(out,dict(changed=True))
        self.assertEqual(out.read_bytes(),raw)
        link = self.root/'link.json';link.symlink_to(out)
        with self.assertRaises(FileExistsError): a.save(link,dict(changed=True))
        self.assertEqual(out.read_bytes(),raw)

    def test_remote_go_existing_or_pending_or_symlink_never_overwritten(self):
        outer = self
        class ShellFixture(a.Adb):
            def __init__(self): pass
            def run(self,args,input=None):
                if args[0]=='exec-out':return (outer.root/'files/go/a3-run.json').read_bytes()
                self_script = shlex.split(args[-1])
                outer.assertEqual(len(self_script),1)
                result = subprocess.run(['/bin/bash','-c',self_script[0]],cwd=outer.root,
                                        input=input,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                a.need(result.returncode==0,'adb_failed')
                return result.stdout
        base=self.root/'files/go';base.mkdir(parents=True)
        target=self.root/'sentinel';target.write_bytes(b'preserve-owned-fixture')
        for name,symlink in [('a3-run.json',False),('a3-run.json',True),('a3-run.json.pending',False),('a3-run.json.pending',True)]:
            path=base/name
            if symlink:path.symlink_to(target)
            else:path.write_bytes(b'old-owned-go')
            with self.assertRaises(a.Blocked):ShellFixture().put_go(self.go)
            self.assertEqual(target.read_bytes(),b'preserve-owned-fixture')
            if not symlink:self.assertEqual(path.read_bytes(),b'old-owned-go')
            path.unlink()  # chỉ fixture vừa tạo ở thư mục riêng
        ShellFixture().put_go(self.go)
        self.assertEqual((base/'a3-run.json').read_bytes(),a.dump(self.go).encode())
        self.assertEqual((base/'a3-run.json').stat().st_mode & 0o777,0o600)

    def test_collect_default_dry_run_does_not_invoke_adb(self):
        out=self.root/'not-created.json'
        with patch.object(a.subprocess,'run',side_effect=AssertionError('No process in dry run')):
            with contextlib.redirect_stdout(io.StringIO()):
                code=a.main(['collect','--run-id','qa-a3-run','--adb','/DO_NOT_CALL_ADB','--out',str(out)])
        self.assertEqual(code,0);self.assertFalse(out.exists())

    def test_wal_change_blocks_after_exactly_two_copies(self):
        raw=self.db.read_bytes()
        class Fake:
            n=0
            def ledger_pair(self):
                self.n+=1
                return raw,(None if self.n==1 else b'new-wal')
        adb=Fake()
        with self.assertRaisesRegex(a.Blocked,'ledger_changed_during_capture'):
            a.collect_remote(adb,self.root/'copy','qa-a3-run',True)
        self.assertEqual(adb.n,2);self.assertEqual(list((self.root/'copy').iterdir()),[])

    def test_fractional_cent_decimal_and_unknown_money_preserved(self):
        snap=self.snapshot()
        self.assertNotIn('NOT_FOR_EXPORT',a.dump(snap))
        self.assertEqual(set(snap['rows'][0]),set(a.COLUMNS))
        result=a.compare(snap,self.before,self.after,self.go)
        self.assertEqual(a.Decimal(result['shop_delta_vnd']),a.Decimal('32.5'))
        self.assertEqual(result['status'],'MATCH')
        snap['rows'][0].update(status='unknown',reserved='32.5')
        result=a.compare(snap,self.before,self.after,self.go)
        self.assertEqual(result['status'],'BLOCKED');self.assertEqual(result['ledger_vnd'],'32.5')
        self.assertIn('unknown_retained',result['reasons'])

    def test_other_run_pending_blocks_without_exporting_other_rows(self):
        with sqlite3.connect(self.db) as con:
            con.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                        ('old-pending','2026-10-23','10','10','reserved','PRIVATE_BUCKET',0,1,0,None,None))
        snap=self.snapshot()
        self.assertEqual(len(snap['rows']),1);self.assertEqual(snap['other_pending_count'],1)
        self.assertNotIn('PRIVATE_BUCKET',a.dump(snap))
        self.assertIn('pending_reserved',a.compare(snap,self.before,self.after,self.go)['reasons'])

if __name__=='__main__':unittest.main()
