"""Chỉ câu giả, SQLite/ADB/network không dùng; source tool ghim bằng biến môi trường."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import sys
import unittest

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
SRC=Path(os.environ['QA_CAP_WER_SOURCE']).resolve()
spec=importlib.util.spec_from_file_location('qa_cap_wer',SRC)
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
TSV=ROOT/'docs/spec/g2-wer-script.tsv'
MANIFEST=ROOT/'profiles/manifest.toml'


class QaCapWerReview(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'.scratch',prefix='qa-cap-wer-')
        self.root=Path(self.tmp.name)
        self.rows=[dict(id=r.id,profile=r.profile,text=r.reference,loai='final',by='key',mode='cap',
                        co_tieng_ms=1,het_tieng_ms=2,chot_ms=3,gui_ngay_ms=2) for r in a.load_tsv(TSV)]
        self.source=self.root/'cap-30-fixture.jsonl'
        self.write()
    def tearDown(self):self.tmp.cleanup()
    def write(self):
        self.source.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in self.rows))
        self.source.chmod(0o600)
    def score(self):return a.cham(self.source,TSV,MANIFEST)
    def run_main(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            rc=a.main([str(self.source),'--tsv',str(TSV),'--manifest',str(MANIFEST)])
        return rc
    def test_missing_sentence_stays_in_379_denominator(self):
        self.rows.pop();self.write();r=self.score()
        self.assertEqual(r['tong']['sentences'],30);self.assertEqual(r['tong']['words'],379)
        self.assertGreater(r['tong']['del'],0);self.assertEqual(len(r['khong_chu']),1)
    def test_duplicate_id_is_not_silently_last_wins(self):
        self.rows[0]['text']=''
        self.rows.append(dict(self.rows[0],text=a.load_tsv(TSV)[0].reference));self.write()
        with self.assertRaises((ValueError,RuntimeError)):self.score()
    def test_unknown_id_is_rejected(self):
        self.rows.append(dict(self.rows[0],id='NOT_A_WER_CARD'));self.write()
        with self.assertRaises((ValueError,RuntimeError)):self.score()
    def test_non_cap_input_is_rejected(self):
        self.rows[0]['mode']='google';self.write()
        with self.assertRaises((ValueError,RuntimeError)):self.score()
    def test_existing_0644_output_is_not_rewritten_with_owner_text(self):
        dest=self.source.with_suffix('.cham.json');dest.write_text('owned-fixture-sentinel');dest.chmod(0o644)
        try:rc=self.run_main()
        except (ValueError,OSError,RuntimeError):
            self.assertEqual(dest.read_text(),'owned-fixture-sentinel');return
        if rc != 0:
            self.assertEqual(rc,2);self.assertEqual(dest.read_text(),'owned-fixture-sentinel')
        else:self.assertEqual(dest.stat().st_mode & 0o777,0o600)
    def test_hardlink_output_does_not_clobber_other_owned_fixture(self):
        target=self.root/'other-owned-file';target.write_text('owned-fixture-sentinel');target.chmod(0o600)
        self.source.with_suffix('.cham.json').hardlink_to(target)
        try:self.run_main()
        except (ValueError,OSError,RuntimeError):pass
        self.assertEqual(target.read_text(),'owned-fixture-sentinel')
    def test_raw_unvalidated_by_value_never_reaches_stdout(self):
        self.rows[0]['by']='OWNER_TEXT_FIXTURE_DO_NOT_PRINT';self.write()
        stdout=io.StringIO()
        with contextlib.redirect_stdout(stdout):
            try:a.main([str(self.source),'--tsv',str(TSV),'--manifest',str(MANIFEST)])
            except (ValueError,OSError,RuntimeError):pass
        self.assertNotIn('OWNER_TEXT_FIXTURE_DO_NOT_PRINT',stdout.getvalue())

if __name__=='__main__':unittest.main()
