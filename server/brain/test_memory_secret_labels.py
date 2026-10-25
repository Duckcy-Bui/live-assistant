"""E01–E04: expectations ghim, safe_text thật; không model/kho/net."""
import json
from pathlib import Path
import unittest
from .memory_schema import safe_text, MemoryError

ROOT=Path(__file__).resolve().parents[2]

class SecretLabelTests(unittest.TestCase):
    def test_all_v3_pc_decisions(self):
        doc=json.loads((ROOT/'android/app/src/test/resources/brain/memory-source-v3.json').read_text())
        for row in doc['cases']+doc['messages']:
            with self.subTest(id=row['name']):
                if row['pc']['allowed']:
                    self.assertEqual(row['pc']['normalized'],safe_text(row['input']))
                else:
                    with self.assertRaisesRegex(MemoryError,'^'+row['pc']['reason']+'$'):
                        safe_text(row['input'])
    def test_literal_and_real_evasions(self):
        for s in ['mật kh\u200bẩu là VN_FIXTURE_ONLY',r'mật kh\u200bẩu là VN_FIXTURE_ONLY',
                  'mật khẩu của em là VN_FIXTURE_ONLY','CCCD: ０００００００００００１',
                  'mật kh\nẩu là VN_FIXTURE_ONLY',r'mật kh\nẩu là VN_FIXTURE_ONLY']:
            with self.subTest(id=s[:7]),self.assertRaisesRegex(MemoryError,'^unsafe_content$'):
                safe_text(s)
    def test_safe_source_not_rewritten(self):
        for s in ['Số đơn １２３４５６','Chữ\u200b an toàn 😀.',r'Đây là\n trong tài liệu.',
                  'Mật khẩu của em cần đổi định kỳ.']:
            self.assertEqual(s,safe_text(s))
    def test_long_gaps_and_unrelated_lines(self):
        with self.assertRaisesRegex(MemoryError,'^unsafe_content$'):
            safe_text('mật kh'+'\n'*10000+'ẩu là VN_FIXTURE_ONLY')
        self.assertEqual('khác\nẩu là tài liệu',safe_text('khác\nẩu là tài liệu'))

    def test_old_note_with_newly_blocked_label_is_hidden_but_not_deleted(self):
        import tempfile
        from .memory_store import MemoryStore
        from .test_memory_store import save
        with tempfile.TemporaryDirectory() as tmp:
            store=MemoryStore(Path(tmp)/'memory',now=lambda:10000)
            note=save(store)
            path=store.root/'chung'/(note['id']+'.json')
            obj=json.loads(path.read_text());obj['content']['goal']='CCCD: ０００００００００００１'
            path.write_text(json.dumps(obj,ensure_ascii=False));before=path.read_bytes()
            result=store.list('chung')
            self.assertEqual([],result['notes']);self.assertEqual(['invalid_file'],result['warnings'])
            self.assertEqual(before,path.read_bytes())
            with self.assertRaisesRegex(MemoryError,'^unsafe_content$'):
                store.get('chung',note['id'])
