import json
import unittest
from unittest.mock import patch
import memory_source_vectors_v3 as V

class EvasionVectorTests(unittest.TestCase):
    def test_current_vector_and_historical_artifacts(self):
        self.assertEqual(3,len(V.history()))
        path=V.ROOT/'android/app/src/test/resources/brain/memory-source-v3.json'
        self.assertEqual(json.loads(path.read_text()),V.artifact())
    def test_every_case_calls_current_pc_gate(self):
        with patch.object(V,'safe_text',wraps=V.safe_text) as gate:
            doc=V.artifact()
        self.assertEqual(162,gate.call_count)
        self.assertEqual(139,len(doc['cases']));self.assertEqual(23,len(doc['messages']))
    def test_explicit_extra_labels_and_negative_expectations(self):
        for name,text,allowed in V.extras():
            r=V.row(name,text)
            self.assertEqual(allowed,r['pc']['allowed'],name)
            self.assertEqual(allowed,r['expected']['can_send'],name)
            if not allowed:
                self.assertIsNone(r['expected']['sendable']);self.assertEqual('[ĐÃ CHE]',r['expected']['redacted'])
