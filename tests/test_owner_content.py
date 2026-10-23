"""T5.81: fixture cục bộ, không LLM/TTS/GPU/WS; không đọc hội thoại thật."""
from copy import deepcopy
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from bench import owner_content as C

F=Path(__file__).parent/'fixtures/owner-content'
SID='s_fixture_content';RUN='g2-fixture'

def encoded(value):return json.dumps(value,ensure_ascii=False).encode()

class OwnerContentTests(unittest.TestCase):
    def setUp(self):
        self.raw=(F/'conversation.json').read_bytes();self.log=(F/'turns.jsonl').read_bytes()

    def assess(self,raw=None,log=None,**kwargs):
        return C.assess(self.raw if raw is None else raw,SID,RUN,turn_raw=self.log if log is None else log,**kwargs)

    def decision(self,result,meaning='pass',**fields):
        row=result['records'][0]
        d=dict(record_id=row['record_id'],answer_sha256=row['answer_sha256'],identity_confirmed=True,
               setup_valid=True,answer_complete=True,critical_error=False,meaning=meaning,reason_codes=[])
        d.update(fields)
        return dict(source_sha256=result['source_sha256'],reference_sha256=result['reference_sha256'],reviewer='la-qa-fixture',selected={},decisions=[d])

    def test_review_pins_rubric_and_source(self):
        r=self.assess();v=self.decision(r);v['reference_sha256']['owner-turns.csv']='stale'
        with self.assertRaisesRegex(ValueError,'review_not_pinned'):self.assess(review=v)

    def test_five_auxiliary_types_never_count_as_main_cards_or_inherit_main_marker(self):
        doc=json.loads(self.raw);messages=[];logs=[]
        for turn,aux in enumerate(C.AUXILIARY_IDS,10):
            mark=dict(run_id=RUN,kind='auxiliary',card_id=None,auxiliary_id=aux,
                      card_attempt_id=f'aux-{turn}',marker_id=f'm-{turn}')
            for item in deepcopy(doc['messages']):
                item.update(turn=turn,acceptance=mark);messages.append(item)
            logs.append(dict(v=1,type='assistant_done',session_id=SID,turn=turn,acceptance=mark))
        raw=encoded(dict(schema_version=1,messages=messages));log=b''.join(encoded(x)+b'\n' for x in logs)
        r=self.assess(raw,log)
        self.assertEqual(len(r['records']),5);self.assertEqual(r['summary']['UNRUN'],30)
        self.assertEqual(set(r['auxiliary_summary'].values()),{1});self.assertEqual(r['review_template']['decisions'],[])
        self.assertTrue(all(x['status']=='AUXILIARY_UNASSESSED' for x in r['records']))
        self.assertEqual(self.assess(raw,log,review=self.decision(r))['summary']['PASS'],0)

    def test_marker_discriminant_and_strict_ids_fail_closed(self):
        mark=json.loads(self.raw)['messages'][0]['acceptance']
        for change in ({'kind':'unknown'},{'auxiliary_id':'cancel'},{'kind':'auxiliary'},
                       {'card_attempt_id':'too.long'},{'run_id':'a'*65},
                       {'kind':'auxiliary','card_id':None,'auxiliary_id':'other'}):
            with self.subTest(change=change),self.assertRaises(ValueError):C.marker(dict(mark,**change))

    def test_legacy_four_keys_and_six_key_card_marker_normalize_identically(self):
        mark=json.loads(self.raw)['messages'][0]['acceptance']
        legacy={key:mark[key] for key in ('run_id','card_id','card_attempt_id','marker_id')}
        self.assertEqual(C.marker(legacy),C.marker(mark))

    def test_fixture_hash_manifest(self):
        for line in (F/'SHA256SUMS').read_text().splitlines():
            digest,name=line.split('  ');self.assertEqual(C.sha((F/name).read_bytes()),digest)

    def test_unmarked_is_never_a_content_fail_even_if_review_requests_fail(self):
        doc=json.loads(self.raw)
        for m in doc['messages']:m['acceptance']=None
        raw=encoded(doc);r=self.assess(raw)
        out=self.assess(raw,review=self.decision(r,'fail',reason_codes=['wrong_guidance']))
        self.assertEqual(out['records'][0]['status'],'UNMARKED');self.assertEqual(out['summary']['FAIL'],0)
        self.assertEqual(out['summary']['UNRUN'],30)

    def test_hardlink_and_nonregular_source_fail_closed(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            p=Path(directory)/'source';p.write_bytes(self.raw);p.chmod(0o600)
            os.link(p,Path(directory)/'link')
            with self.assertRaises(ValueError):C.private_read(p)
            with self.assertRaises(ValueError):C.private_read(directory)

    def test_manual_plain_binding_cannot_count_same_turn_twice(self):
        # Nguồn có hai trao đổi riêng, không được ghép vào cùng turn.
        raw=('Bạn: câu một\nTrợ lý: đáp một\nBạn: câu hai\nTrợ lý: đáp hai').encode()
        m=json.loads(self.raw)['messages'][0]['acceptance']
        other=dict(m,marker_id='m-2',card_id='R1-B',card_attempt_id='R1-B-1')
        mapping=dict(source_sha256=C.sha(raw),bindings=[dict(exchange=i,session_id=SID,turn=4,
            acceptance=mark,confirmed=True) for i,mark in ((1,m),(2,other))])
        r=self.assess(raw,log=b'',mapping=mapping)
        self.assertTrue(all('duplicate_turn_identity' in row['issues'] for row in r['records']))
        self.assertEqual(self.assess(raw,log=b'',mapping=mapping,review=self.decision(r))['summary']['PASS'],0)

    def test_marker_id_reuse_with_different_attempt_still_conflicts(self):
        doc=json.loads(self.raw)
        for msg in deepcopy(doc['messages']):
            msg['turn']=5;msg['acceptance']['card_attempt_id']='another-attempt';doc['messages'].append(msg)
        r=self.assess(encoded(doc))
        self.assertTrue(all('marker_reused_across_records' in row['issues'] for row in r['records']))

    def test_correct_words_are_not_automatic_pass(self):
        r=self.assess()
        self.assertEqual(r['cards'][0]['status'],'NEEDS_REVIEW')
        self.assertEqual(r['summary']['PASS'],0);self.assertFalse(r['keyword_auto_pass'])
        self.assertEqual(r['records'][0]['mapping_source'],'turn_log')

    def test_human_pass_requires_pinned_answer_identity_setup_and_no_critical_error(self):
        initial=self.assess();review=self.decision(initial)
        r=self.assess(review=review)
        self.assertEqual(r['cards'][0]['status'],'PASS');self.assertEqual(r['acceptance'],'unassessed')
        for change in ({'identity_confirmed':False},{'setup_valid':None},{'critical_error':None},
                       {'answer_complete':False},{'answer_complete':None}):
            with self.subTest(change=change):
                changed=deepcopy(review);changed['decisions'][0].update(change)
                self.assertEqual(self.assess(review=changed)['summary']['PASS'],0)

    def test_human_fail_and_changed_setup_remain_separate(self):
        initial=self.assess()
        fail=self.decision(initial,'fail',reason_codes=['wrong_number'])
        self.assertEqual(self.assess(review=fail)['cards'][0]['status'],'FAIL')
        invalid=self.decision(initial,setup_valid=False)
        self.assertEqual(self.assess(review=invalid)['cards'][0]['status'],'INVALID_SETUP')

    def test_negation_quotation_and_keywords_do_not_grade_meaning(self):
        doc=json.loads(self.raw);doc['messages'][1]['text']='Không đúng: "fastapi", "venv", "dependency" không phải lý do của ảnh này.'
        r=self.assess(encoded(doc))
        self.assertEqual(r['cards'][0]['status'],'NEEDS_REVIEW');self.assertEqual(r['summary']['FAIL'],0)

    def test_private_question_answer_and_review_note_never_exported(self):
        doc=json.loads(self.raw)
        doc['messages'][0]['text']='PRIVATE-QUESTION-NEVER-EXPORT'
        doc['messages'][1]['text']='PRIVATE-ANSWER-NEVER-EXPORT'
        raw=encoded(doc);r=self.assess(raw);review=self.decision(r)
        review['note']='PRIVATE-REVIEW-NOTE';review['decisions'][0]['note']='PRIVATE-NOTE'
        out=json.dumps(self.assess(raw,review=review),ensure_ascii=False)
        self.assertNotIn('PRIVATE-',out)

    def test_stale_source_answer_and_unknown_record_review_rejected(self):
        r=self.assess();review=self.decision(r)
        for change in ('source','answer','record'):
            with self.subTest(change=change),self.assertRaises(ValueError):
                v=deepcopy(review)
                if change=='source':v['source_sha256']='old'
                else:v['decisions'][0]['answer_sha256' if change=='answer' else 'record_id']='old'
                self.assess(review=v)

    def test_contradictory_review_and_free_text_reason_not_accepted(self):
        r=self.assess()
        for fields in ({'critical_error':True},{'reason_codes':['wrong_number']},{'reason_codes':['PRIVATE-FREE-TEXT']}):
            with self.subTest(fields=fields),self.assertRaises(ValueError):self.assess(review=self.decision(r,**fields))

    def test_message_marker_conflict_cannot_be_overridden_by_pass(self):
        doc=json.loads(self.raw);doc['messages'][1]['acceptance']['card_id']='R1-B'
        raw=encoded(doc);r=self.assess(raw)
        self.assertIn('conflicting_message_markers',r['records'][0]['issues'])
        self.assertEqual(self.assess(raw,review=self.decision(r))['summary']['PASS'],0)

    def test_late_cost_marker_conflict_is_not_last_label_wins(self):
        bad=json.loads(self.log.splitlines()[1]);bad['acceptance']['marker_id']='new-marker'
        log=self.log+encoded(bad)+b'\n';r=self.assess(log=log)
        self.assertIn('log_marker_conflict',r['records'][0]['issues'])
        self.assertEqual(self.assess(log=log,review=self.decision(r))['summary']['PASS'],0)

    def test_missing_log_marker_is_not_trusted_export_annotation(self):
        r=self.assess(log=b'')
        self.assertIn('marker_not_verified',r['records'][0]['issues'])
        self.assertEqual(self.assess(log=b'',review=self.decision(r))['summary']['PASS'],0)

    def test_partial_or_bad_turn_log_blocks_pass(self):
        for extra in (b'{bad}\n',b'{"v":1',encoded(dict(v=1,session_id=SID,type='assistant_done',turn=True))+b'\n'):
            with self.subTest(extra=extra):
                log=self.log+extra;r=self.assess(log=log)
                self.assertTrue(r['turn_log_bad_lines'])
                self.assertEqual(self.assess(log=log,review=self.decision(r))['summary']['PASS'],0)

    def test_unmarked_export_never_maps_by_order(self):
        doc=json.loads(self.raw)
        for m in doc['messages']:m['acceptance']=None
        r=self.assess(encoded(doc))
        self.assertEqual(r['unmarked_exchanges'],1);self.assertEqual(r['summary']['UNRUN'],30)

    def test_reused_marker_across_turns_is_structural_conflict(self):
        doc=json.loads(self.raw)
        for m in deepcopy(doc['messages']):m['turn']=5;doc['messages'].append(m)
        raw=encoded(doc);r=self.assess(raw)
        self.assertTrue(all('marker_reused_across_records' in x['issues'] for x in r['records']))
        self.assertEqual(r['cards'][0]['status'],'AMBIGUOUS')

    def test_repeat_card_different_attempt_requires_explicit_selection(self):
        doc=json.loads(self.raw);log=self.log
        for m in deepcopy(doc['messages']):
            m['turn']=5;m['acceptance'].update(marker_id='m-2',card_attempt_id='a-2');doc['messages'].append(m)
        log+=encoded(dict(v=1,session_id=SID,turn=5,type='assistant_done',acceptance=doc['messages'][-1]['acceptance']))+b'\n'
        raw=encoded(doc);r=self.assess(raw,log)
        self.assertEqual(r['cards'][0]['status'],'AMBIGUOUS')
        review=self.decision(r);review['selected']={'R1-A':r['records'][0]['record_id']}
        out=self.assess(raw,log,review=review)
        self.assertEqual(out['cards'][0]['status'],'PASS');self.assertEqual(len(out['records']),2)

    def test_duplicate_role_does_not_merge_or_choose_best_answer(self):
        doc=json.loads(self.raw);doc['messages'].append(deepcopy(doc['messages'][1]))
        r=self.assess(encoded(doc))
        self.assertIn('duplicate_role',r['records'][0]['issues'])

    def test_scope_filters_other_session_and_run(self):
        doc=json.loads(self.raw)
        for m in deepcopy(doc['messages']):m['session_id']='s-other';doc['messages'].append(m)
        r=self.assess(encoded(doc));self.assertEqual(len(r['records']),1);self.assertEqual(r['filtered_exchanges'],1)
        for m in doc['messages']:m['acceptance']['run_id']='another-run'
        self.assertEqual(self.assess(encoded(doc))['records'],[])

    def test_plain_copy_requires_hash_pinned_manual_binding(self):
        raw=(F/'plain.txt').read_bytes();r=self.assess(raw)
        self.assertEqual(r['source_format'],'plain');self.assertEqual(r['unmarked_exchanges'],2)
        mapping=dict(source_sha256=C.sha(raw),bindings=[dict(exchange=1,session_id=SID,turn=4,
            acceptance=json.loads(self.raw)['messages'][0]['acceptance'],confirmed=True)])
        r=self.assess(raw,mapping=mapping)
        self.assertEqual(r['records'][0]['mapping_source'],'turn_log')
        self.assertEqual(self.assess(raw,mapping=mapping,review=self.decision(r))['summary']['PASS'],1)
        mapping['source_sha256']='stale'
        with self.assertRaises(ValueError):self.assess(raw,mapping=mapping)

    def test_owner_round_answers_are_not_all_guidance_G05(self):
        refs=C.references()
        self.assertIn('135.000 sang 90.000',refs['R2-H']['expected'])
        self.assertNotEqual(refs['R1-H']['expected'],refs['R2-H']['expected'])
        self.assertEqual(len(refs),30);self.assertTrue(refs['R1-C']['real_cursor_required'])

    def test_missing_question_or_answer_remains_pending(self):
        for role in ('user','assistant'):
            doc=json.loads(self.raw);doc['messages']=[m for m in doc['messages'] if m['role']!=role]
            r=self.assess(encoded(doc))
            self.assertTrue(any(i.startswith('missing_') for i in r['records'][0]['issues']))
            self.assertEqual(self.assess(encoded(doc),review=self.decision(r))['summary']['PASS'],0)

    def test_invalid_json_duplicate_keys_and_invalid_turn_types_rejected(self):
        with self.assertRaises(ValueError):C.parse_conversation(b'{"schema_version":1,"schema_version":1}')
        for turn in (None,'4',True,0,4.0):
            doc=json.loads(self.raw);doc['messages'][0]['turn']=turn
            with self.subTest(turn=turn),self.assertRaises(ValueError):C.parse_conversation(encoded(doc))

    def test_private_reader_0600_only_no_symlink_and_no_chmod(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            p=Path(directory)/'conversation';p.write_bytes(self.raw);p.chmod(0o644)
            with self.assertRaises(ValueError):C.private_read(p)
            self.assertEqual(p.stat().st_mode&0o777,0o644)
            p.chmod(0o600);self.assertEqual(C.private_read(p),self.raw)
            linked=Path(directory)/'linked';linked.symlink_to(p)
            with self.assertRaises(OSError):C.private_read(linked)

    def test_outside_project_rejected_before_open(self):
        with mock.patch.object(C.os,'open') as opened,self.assertRaises(ValueError):C.private_read('/etc/passwd')
        opened.assert_not_called()

    def test_cli_private_output_no_text_stdout_and_exclusive_write(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            p=Path(directory);source=p/'conversation';logs=p/'turns';out=p/'out'
            source.write_bytes(self.raw);logs.write_bytes(self.log);source.chmod(0o600);logs.chmod(0o600)
            args=['owner_content','--conversation',str(source),'--turn-log',str(logs),
                  '--session-id',SID,'--run-id',RUN,'--out',str(out)]
            stdout=io.StringIO()
            with mock.patch('sys.argv',args),contextlib.redirect_stdout(stdout):C.main()
            self.assertNotIn('fastapi',stdout.getvalue());self.assertEqual(out.stat().st_mode&0o777,0o600)
            self.assertEqual(json.loads(out.read_text())['summary']['NEEDS_REVIEW'],1)
            with mock.patch('sys.argv',args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):C.main()

if __name__=='__main__':unittest.main()
