"""JSON được Node sinh bằng web/g2-card.js thật → reader T5.81; chỉ hội thoại giả."""
from copy import deepcopy
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from bench import owner_content as C

F=Path(__file__).parent/'fixtures/owner-content-page'
SID='s_page_export_fixture'
RUN='g2-page-export-fixture'


class PageExportReaderTests(unittest.TestCase):
    def setUp(self):
        self.raw=(F/'page-export.json').read_bytes()
        self.log=(F/'turns.jsonl').read_bytes()
        self.export=json.loads(self.raw)

    def read(self, **kwargs):
        return C.assess(self.raw,SID,RUN,turn_raw=self.log,**kwargs)

    def review(self, result, turn, **fields):
        review=deepcopy(result['review_template']);review['reviewer']='fixture-human-review'
        row=next(r for r in result['records'] if r['turn']==turn)
        d=next(d for d in review['decisions'] if d['record_id']==row['record_id'])
        d.update(identity_confirmed=True,setup_valid=True,answer_complete=True,
                 meaning='pass',critical_error=False,reason_codes=[],**fields)
        return review

    def test_real_page_producer_source_and_fixture_hashes_are_pinned(self):
        provenance=json.loads((F/'provenance.json').read_text())
        self.assertEqual(provenance['source_revision'],'f0411b1f3364c29f5f32dd06a0c481207820ec21')
        self.assertEqual(provenance['producer'],'taoTheG2().banChep()')
        self.assertEqual(C.sha((C.ROOT/'web/g2-card.js').read_bytes()),provenance['module_sha256'])
        self.assertFalse(provenance['browser_executed']);self.assertFalse(provenance['clipboard_executed'])
        for line in (F/'SHA256SUMS').read_text().splitlines():
            digest,name=line.split('  ');self.assertEqual(C.sha((F/name).read_bytes()),digest)

    def test_nine_page_messages_become_five_exact_session_turn_records(self):
        r=self.read()
        self.assertEqual(len(self.export['messages']),9);self.assertEqual(len(r['records']),5)
        self.assertEqual([x['turn'] for x in r['records']],[4,5,6,7,8])
        self.assertTrue(all(x['session_id']==SID for x in r['records']))
        self.assertEqual(r['source_format'],'json');self.assertEqual(r['turn_log_bad_lines'],[])
        self.assertEqual(r['filtered_exchanges'],0)

    def test_saved_reader_result_matches_source_code_and_live_fixture_result(self):
        stored=json.loads((F/'reader-result.json').read_text());r=self.read()
        self.assertEqual(stored['producer_module_sha256'],json.loads((F/'provenance.json').read_text())['module_sha256'])
        self.assertEqual(stored['consumer_module_sha256'],C.sha(Path(C.__file__).read_bytes()))
        self.assertEqual(stored['source_sha256'],r['source_sha256']);self.assertEqual(stored['turn_log_sha256'],r['turn_log_sha256'])
        self.assertEqual(stored['summary'],r['summary']);self.assertEqual(stored['unmarked_exchanges'],1)
        self.assertEqual(stored['records'],[{k:x[k] for k in ('session_id','turn','status','issues','mapping_source','answer_sha256')} for x in r['records']])

    def test_real_export_is_never_automatic_pass_or_fail(self):
        r=self.read()
        self.assertEqual(r['summary']['PASS'],0);self.assertEqual(r['summary']['FAIL'],0)
        self.assertEqual(r['summary']['NEEDS_REVIEW'],3);self.assertEqual(r['summary']['UNRUN'],27)
        self.assertEqual(r['unmarked_exchanges'],1);self.assertEqual(r['auxiliary_summary']['cancel'],1)
        self.assertFalse(r['keyword_auto_pass']);self.assertEqual(r['acceptance'],'unassessed')

    def test_marker_sid_turn_and_final_user_are_preserved(self):
        r=self.read();first=r['records'][0]
        actual=self.export['messages'][0]
        self.assertEqual(first['acceptance'],actual['acceptance'])
        self.assertEqual(first['mapping_source'],'turn_log')
        self.assertEqual(first['question_sha256'],C.sha('Lỗi này nói gì?'.encode()))
        self.assertNotIn('Bản chốt trước được sửa.',self.raw.decode())

    def test_interrupted_done_text_remains_partial_and_requires_human_completeness(self):
        done=next(json.loads(line) for line in self.log.splitlines() if json.loads(line)['type']=='assistant_done' and json.loads(line)['turn']==5)
        self.assertTrue(done['interrupted']);self.assertEqual(done['reason'],'barge_in')
        answer=next(m for m in self.export['messages'] if m['turn']==5 and m['role']=='assistant')
        self.assertEqual(answer['text'],'Đầu tiên bạn cần kiểm tra...')
        r=self.read();review=self.review(r,5)
        next(d for d in review['decisions'] if d['record_id']==r['records'][1]['record_id'])['answer_complete']=False
        out=self.read(review=review)
        self.assertEqual(next(c for c in out['cards'] if c['card_id']=='R1-B')['status'],'NEEDS_REVIEW')

    def test_unmarked_real_export_never_inherits_last_card_or_fails_content(self):
        r=self.read();row=next(x for x in r['records'] if x['turn']==6)
        self.assertIsNone(row['acceptance']);self.assertEqual(row['status'],'UNMARKED')
        review=self.review(r,6);d=next(d for d in review['decisions'] if d['record_id']==row['record_id'])
        d.update(meaning='fail',reason_codes=['wrong_label'])
        out=self.read(review=review)
        self.assertEqual(out['summary']['FAIL'],0);self.assertEqual(out['unmarked_exchanges'],1)

    def test_aux_cancel_stays_outside_thirty_card_rubric(self):
        r=self.read();aux=next(x for x in r['records'] if x['turn']==7)
        self.assertEqual(aux['acceptance']['auxiliary_id'],'cancel');self.assertIsNone(aux['reference'])
        self.assertEqual(aux['status'],'AUXILIARY_UNASSESSED')
        self.assertNotIn(aux['record_id'],[d['record_id'] for d in r['review_template']['decisions']])
        self.assertEqual(len(r['cards']),30)

    def test_absent_done_text_is_missing_answer_not_replaced_by_stream(self):
        r=self.read();row=next(x for x in r['records'] if x['turn']==8)
        self.assertIn('missing_answer',row['issues']);self.assertIsNone(row['answer_sha256'])
        self.assertEqual(len([m for m in self.export['messages'] if m['turn']==8]),1)
        self.assertEqual(self.read(review=self.review(r,8))['summary']['PASS'],0)

    def test_manual_pass_is_explicit_fixture_decision_not_acceptance(self):
        r=self.read();out=self.read(review=self.review(r,4))
        self.assertEqual(out['summary']['PASS'],1);self.assertEqual(out['summary']['NEEDS_REVIEW'],2)
        self.assertEqual(out['summary']['UNRUN'],27);self.assertEqual(out['unmarked_exchanges'],1)
        self.assertEqual(out['acceptance'],'unassessed')

    def test_late_log_marker_conflict_still_blocks_real_export_pass(self):
        cost=deepcopy(next(json.loads(line) for line in self.log.splitlines() if json.loads(line)['type']=='cost' and json.loads(line)['turn']==4))
        cost['acceptance']['marker_id']='qa-wrong-marker'
        changed=self.log+json.dumps(cost).encode()+b'\n'
        r=C.assess(self.raw,SID,RUN,turn_raw=changed)
        self.assertIn('log_marker_conflict',r['records'][0]['issues'])
        out=C.assess(self.raw,SID,RUN,turn_raw=changed,review=self.review(r,4))
        self.assertEqual(out['summary']['PASS'],0)

    def test_real_page_json_through_private_cli_produces_no_transcript(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            p=Path(tmp);source=p/'page-export.json';log=p/'turns.jsonl';out=p/'reader.json'
            source.write_bytes(self.raw);source.chmod(0o600);log.write_bytes(self.log);log.chmod(0o600)
            argv=['owner_content','--conversation',str(source),'--turn-log',str(log),
                  '--session-id',SID,'--run-id',RUN,'--out',str(out)]
            stdout=io.StringIO()
            with mock.patch('sys.argv',argv),contextlib.redirect_stdout(stdout):C.main()
            result=json.loads(out.read_text())
            self.assertEqual(out.stat().st_mode&0o777,0o600)
            self.assertEqual(result['source_sha256'],C.sha(self.raw));self.assertEqual(result['turn_log_sha256'],C.sha(self.log))
            self.assertEqual(result['summary']['NEEDS_REVIEW'],3)
            self.assertNotIn('QA_PAGE_UNMARKED_ONLY',out.read_text()+stdout.getvalue())
            self.assertNotIn('"text":',out.read_text())


if __name__=='__main__':unittest.main()
