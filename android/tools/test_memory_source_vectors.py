"""Kiểm oracle/vector M2; chỉ fixture, không kho nhớ/model/key."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import memory_source_vectors as V


class SourceVectorTests(unittest.TestCase):
    def test_source_limits_match_pc_policy(self):
        from server.brain.memory_policy import MemoryPolicy
        self.assertEqual(12000,MemoryPolicy().max_source_chars)
        self.assertEqual(40,MemoryPolicy().max_source_messages)

    def test_frozen_file_and_source_pins(self):
        raw=(V.ROOT/'android/app/src/test/resources/brain/memory-source-v1.json').read_bytes()
        self.assertEqual(json.loads(raw),V.artifact())
        for p,sha in json.loads(raw)['oracle_sha256'].items():
            self.assertEqual(hashlib.sha256((V.ROOT/p).read_bytes()).hexdigest(),sha)

    def test_real_pc_gate_is_called_for_every_fixture(self):
        with patch.object(V,'safe_text',wraps=V.safe_text) as gate:
            cases=V.cases()
        self.assertEqual(len(cases),gate.call_count)
        blocked=[c for c in cases if not c['pc']['allowed']]
        self.assertGreaterEqual(len(blocked),20)
        self.assertTrue(all(not c['expected']['can_send'] for c in blocked))

    def test_safe_negatives_are_not_blanket_rejected(self):
        for text in ('Mã đơn 123456','240 token đầu ra','4111111111111112','Mật khẩu không được ghi lại.'):
            with self.subTest(text=text):
                self.assertTrue(V.reference(text)['can_send'])
                self.assertEqual(text,V.reference(text)['sendable'])

    def test_extensions_are_labeled_separately_from_pc(self):
        for text,reason in [('fixture@example.invalid','EMAIL'),('OTP 123456','OTP'),('4111111111111111','CARD'),('token=fixture','CREDENTIAL')]:
            with self.subTest(reason=reason):
                self.assertTrue(V.pc_gate(text)['allowed'])
                result=V.reference(text)
                self.assertFalse(result['can_send']); self.assertIsNone(result['sendable'])
                self.assertIn(reason,result['reasons'])

    def test_invalid_text_and_limits_do_not_echo(self):
        for text,reason in [(None,'INVALID_TEXT'),('a\rfixture','INVALID_TEXT'),('\ud800','INVALID_TEXT'),('🌱'*12001,'TOO_LONG')]:
            with self.subTest(reason=reason):
                self.assertEqual({'redacted':V.MASK,'reasons':[reason],'can_send':False,'sendable':None},V.reference(text))
        self.assertTrue(V.reference('🌱'*12000)['can_send'])

    def test_credentials_mask_entire_source_not_only_first_word(self):
        self.assertEqual(V.MASK,V.reference('password: "fixture one\nfixture two"')['redacted'])
        self.assertEqual(V.MASK,V.reference('-----BEGIN PRIVATE KEY-----\nfixture\n-----END PRIVATE KEY-----')['redacted'])


if __name__=='__main__': unittest.main()
