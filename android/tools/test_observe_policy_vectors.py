"""Oracle O0 chỉ SQLite RAM/stdlib, không tạo ledger hay gọi môi trường thật."""
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch
import sqlite3
import unittest

spec=importlib.util.spec_from_file_location('observe_vectors',Path(__file__).with_name('observe_policy_vectors.py'))
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)


class ObserveVectorTests(unittest.TestCase):
    def test_rebuild_pinned_artifact_uses_only_memory_sqlite_and_no_network(self):
        real=sqlite3.connect
        calls=[]
        def connect(path,*args,**kwargs):
            self.assertEqual(':memory:',path);calls.append(path)
            return real(path,*args,**kwargs)
        with patch.object(sqlite3,'connect',connect), patch('socket.socket',side_effect=AssertionError('network forbidden')):
            result=v.build()
        self.assertEqual(json.loads(v.OUT.read_bytes()),result)
        self.assertEqual(174,len(calls));self.assertFalse(result['money_admission_proof']);self.assertFalse(result['runtime_proof'])

    def test_pc_boundary_results_are_not_vacuous(self):
        rows={r['id']:r['expected'] for r in json.loads(v.OUT.read_bytes())['snapshots']}
        self.assertEqual(1,rows['view_3599999']['views']);self.assertEqual(0,rows['view_3600000']['views'])
        self.assertEqual(1,rows['view_59999']['viewWaitMs']);self.assertEqual(0,rows['view_60000']['viewWaitMs'])
        self.assertEqual(1,rows['speech_179999']['speechWaitMs']);self.assertEqual(0,rows['speech_180000']['speechWaitMs'])
        self.assertEqual(1,rows['request_extends_view_window']['views'])
        self.assertEqual(24,rows['frames_count_24']['frames']);self.assertGreater(rows['frames_count_24']['rateWaitMs'],0)
        self.assertEqual(6,rows['speeches_count_6']['speeches']);self.assertGreater(rows['speeches_count_6']['rateWaitMs'],0)
        self.assertTrue(rows['monotonic_restart']['active'])

    def test_source_sha_and_case_identity(self):
        result=json.loads(v.OUT.read_bytes())
        for p,sha in result['source_sha256'].items():
            self.assertEqual(sha,v.hashlib.sha256((v.ROOT/p).read_bytes()).hexdigest())
        ids=[r['id'] for r in result['snapshots']]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(10,len({r['tag'] for r in result['fingerprints']}))
