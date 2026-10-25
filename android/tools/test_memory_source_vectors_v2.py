import hashlib
import json
import unittest
import unicodedata
from unittest.mock import patch
import memory_source_vectors as V1
import memory_source_vectors_v2 as V2


class VietnameseSourceVectorsTests(unittest.TestCase):
    def test_frozen_v2_and_old_v1_still_match(self):
        self.assertEqual(json.loads((V2.ROOT/'android/app/src/test/resources/brain/memory-source-v2.json').read_bytes()),V2.artifact())
        self.assertEqual(json.loads((V2.ROOT/'android/app/src/test/resources/brain/memory-source-v1.json').read_bytes()),V1.artifact())
        self.assertEqual('dc76780bf3a643aee928919e0aa66fa00a00a373bce9ee8d3c537d3304fca137',V2.artifact()['v1_artifact_sha256'])

    def test_all_po_ids_and_variants_block_without_echo(self):
        self.assertEqual(set(f'V{i:02}' for i in range(1,17))|set(f'C{i:02}' for i in range(1,6)),{n.split('_')[0] for n,_,_ in V2.PO_CASES})
        for n,text,reason in V2.PO_CASES:
            for value in (text,text.upper(),unicodedata.normalize('NFD',text)):
                with self.subTest(id=n):
                    r=V2.reference(value)
                    self.assertIn(reason,r['reasons']);self.assertFalse(r['can_send']);self.assertIsNone(r['sendable'])
                    self.assertEqual(V1.MASK,r['redacted'])

    def test_messages_split_label_and_value(self):
        for row in V2.artifact()['messages']:
            self.assertFalse(row['expected']['can_send'],row['name'])
            self.assertEqual(V1.MASK,row['expected']['redacted'])

    def test_pc_oracle_and_source_pins_are_real(self):
        with patch.object(V1,'safe_text',wraps=V1.safe_text) as gate:
            doc=V2.artifact()
        self.assertGreaterEqual(gate.call_count,103)
        for path,sha in doc['oracle_sha256'].items():
            self.assertEqual(sha,hashlib.sha256((V2.ROOT/path).read_bytes()).hexdigest())
        self.assertTrue(all(c['pc']['allowed'] or not c['expected']['can_send'] for c in doc['cases']))

    def test_named_numbers_do_not_become_number_validator(self):
        for n,text in V2.NEGATIVES:
            r=V2.reference(text);self.assertTrue(r['can_send'],n);self.assertEqual(text,r['sendable'])
        for s in ('CCCD: 1','STK 0000','ĐT của mình: +84 90 000 0000'):
            self.assertFalse(V2.reference(s)['can_send'])

    def test_scope_stays_bounded_and_rejects_bad_unicode(self):
        for text in ('\ud800','a\x00b','🌱'*12001):
            self.assertFalse(V2.reference(text)['can_send'])
        self.assertTrue(V2.reference('🌱'*12000)['can_send'])


if __name__=='__main__':unittest.main()
