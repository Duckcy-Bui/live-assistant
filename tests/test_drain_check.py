"""T5.89: đồng hồ/ledger/trace giả, không model, server, shop hoặc key."""
from copy import deepcopy
import contextlib
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock
from bench import drain_check as D

F = Path(__file__).parent/'fixtures/drain-check'
SID = 's_fixture'


def raw(value):
    return json.dumps(value).encode()


def lines(values):
    return b''.join(raw(x)+b'\n' for x in values)


def create_db(path, rows, *, clock=True):
    c = sqlite3.connect(path)
    c.execute('CREATE TABLE requests(id TEXT PRIMARY KEY,day TEXT,reserved TEXT,amount TEXT,status TEXT,bucket TEXT)')
    if clock:
        c.execute('CREATE TABLE request_clock(id TEXT PRIMARY KEY,wall REAL)')
    for row in rows:
        c.execute('INSERT INTO requests VALUES(?,?,?,?,?,?)', tuple(row[k] for k in
                  ('request_id','day','reserved_vnd','amount_vnd','status','bucket')))
        if clock:
            c.execute('INSERT INTO request_clock VALUES(?,?)',(row['request_id'],row['created_wall_s']))
    c.commit()
    return c


class DrainCheckTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((F/'ledger-rows.json').read_text())
        self.events = [json.loads(x) for x in (F/'trace.jsonl').read_text().splitlines()]
        self.turns = (F/'turns.jsonl').read_bytes()
        self.cohort = json.loads((F/'cohort.json').read_text())

    def assess(self, **kwargs):
        opts = dict(turn_logs=[self.turns],cohort=self.cohort,checked_ms=250000)
        opts.update(kwargs)
        return D.inspect(self.rows,[lines(self.events)],[SID],100000,**opts)

    def test_unknown_four_reasons_other_and_recovered_known_are_exact(self):
        r=self.assess()
        self.assertTrue(r['gate']['clean']);self.assertEqual(r['gate']['pending'],[])
        self.assertEqual(r['totals']['unknown_vnd'],'87.5');self.assertEqual(r['totals']['known_vnd'],'3.25')
        self.assertEqual(r['totals']['ledger_vnd'],'90.75');self.assertEqual(r['totals']['recovered_known_count'],1)
        for reason in ('header_timeout','pool_full','idle_30s','drain_90s','other'):
            self.assertEqual(r['totals']['unknown_by_reason'][reason]['count'],1)
        self.assertEqual(r['acceptance'],'UNASSESSED')

    def test_old_reserved_is_listed_without_blocking_current_session(self):
        r=self.assess()
        self.assertEqual([x['request_id'] for x in r['before_baseline']],['r-old'])
        self.assertEqual(r['before_baseline'][0]['ledger_status'],'reserved')
        self.assertEqual(r['gate']['reserved_count'],0);self.assertTrue(r['sessions'][SID]['clean'])

    def test_other_session_exact_bucket_not_prefix_match(self):
        self.rows[-1]['bucket']=SID+'-extra:1:utt'
        r=self.assess()
        self.assertEqual([x['request_id'] for x in r['other_sessions']],['r-foreign'])
        self.assertTrue(r['gate']['clean'])

    def test_new_unassigned_reserved_blocks_entire_run_and_is_not_dropped(self):
        self.rows.append(dict(self.rows[0],request_id='unassigned',bucket=None,status='reserved',amount_vnd='9'))
        r=self.assess();self.assertFalse(r['gate']['clean'])
        self.assertIn('unassigned',r['gate']['pending']);self.assertEqual(r['totals']['unassigned_vnd'],'9')
        self.assertEqual(r['totals']['ledger_vnd'],'99.75');self.assertFalse(r['sessions'][SID]['clean'])

    def test_unassigned_unknown_still_counts_in_total_and_missing_group(self):
        self.rows.append(dict(self.rows[0],request_id='null-unknown',bucket=None,amount_vnd='8'))
        r=self.assess();self.assertFalse(r['gate']['clean'])
        self.assertEqual(r['totals']['unknown_vnd'],'95.5');self.assertEqual(r['totals']['unassigned_vnd'],'8')
        self.assertEqual(r['totals']['unknown_by_reason']['missing']['vnd'],'8')

    def test_selected_multiple_sessions_cannot_hide_pending_in_prior_session(self):
        r=D.inspect(self.rows,[lines(self.events)],[SID,'s_foreign'],100000,
            turn_logs=[self.turns],cohort=self.cohort,checked_ms=250000)
        self.assertFalse(r['gate']['clean']);self.assertIn('r-foreign',r['gate']['pending'])
        self.assertFalse(r['sessions']['s_foreign']['clean']);self.assertTrue(r['sessions'][SID]['clean'])

    def test_multiple_trace_and_turn_snapshots_dedup_late_records(self):
        r=D.inspect(self.rows,[lines(self.events[:6]),lines(self.events[6:]),lines(self.events)],
            [SID],100000,turn_logs=[self.turns,self.turns],cohort=self.cohort,checked_ms=250000)
        self.assertTrue(r['gate']['clean']);self.assertEqual(r['totals']['ledger_vnd'],'90.75')

    def test_exact_baseline_creation_time_is_included(self):
        self.rows[-2]['created_wall_s']=100
        self.assertIn('r-old',self.assess()['gate']['reserved'])

    def test_all_null_mapping_uses_turn_log_then_confirmed_cohort_for_tts(self):
        r=self.assess();by={x['request_id']:x for x in r['requests']}
        self.assertEqual(by['r-recovered']['session_id'],SID);self.assertEqual(by['r-recovered']['kind'],'llm')
        self.assertEqual(by['r-tts']['session_id'],SID);self.assertEqual(by['r-tts']['kind'],'tts')
        self.assertFalse(self.assess(cohort=None)['gate']['clean'])
        self.assertFalse(self.assess(turn_logs=[])['gate']['clean'])

    def test_cohort_is_never_accepted_without_explicit_confirmation(self):
        self.cohort['confirmed']=False
        with self.assertRaises(ValueError):self.assess()

    def test_bucket_turn_log_and_manual_mapping_conflict_blocks_pass(self):
        self.cohort['entries'].append(dict(request_id='r-recovered',session_id='s_other',kind='llm'))
        r=self.assess();self.assertFalse(r['gate']['clean'])
        self.assertIn('r-recovered',r['gate']['incomplete'])

    def test_known_unassigned_is_retained_and_cannot_prove_per_session_scope(self):
        r=self.assess(cohort=None)
        self.assertIn('r-tts',r['gate']['unassigned']);self.assertFalse(r['gate']['clean'])
        self.assertEqual(len(r['requests']),7)

    def test_warning_and_end_duplicates_count_one_request_not_two(self):
        self.events += deepcopy(self.events)
        r=self.assess()
        self.assertTrue(r['gate']['clean']);self.assertEqual(r['totals']['unknown_by_reason']['pool_full']['count'],1)
        self.assertEqual(r['totals']['unknown_vnd'],'87.5')

    def test_conflicting_end_or_reason_blocks_not_last_wins(self):
        e=next(e for e in self.events if e.get('attempt_id')=='r-header' and e['type']=='attempt_end')
        self.events.append(dict(e,outcome='pool_full'))
        self.assertFalse(self.assess()['gate']['clean'])
        self.events.pop()
        w=next(e for e in self.events if e['type']=='drain_warning');w['reason']='drain_90s'
        self.assertFalse(self.assess()['gate']['clean'])

    def test_end_without_start_is_missing_evidence(self):
        self.events=[e for e in self.events if not(e['type']=='attempt_start' and e['attempt_id']=='r-header')]
        r=self.assess();self.assertFalse(r['gate']['clean'])
        self.assertEqual(r['totals']['unknown_by_reason']['missing']['count'],1)

    def test_start_without_end_is_pending_even_if_ledger_settled(self):
        self.events=[e for e in self.events if not(e['type']=='attempt_end' and e['attempt_id']=='r-recovered')]
        r=self.assess();self.assertIn('r-recovered',r['gate']['pending'])
        self.assertFalse(r['gate']['clean']);self.assertEqual(r['totals']['known_vnd'],'3.25')

    def test_usage_alone_cannot_turn_unknown_into_known(self):
        end=next(e for e in self.events if e['type']=='attempt_end' and e['attempt_id']=='r-header')
        end['usage']={'input_tokens':100,'output_tokens':1};end['discard_reason']='cancelled'
        r=self.assess();rec=next(x for x in r['requests'] if x['request_id']=='r-header')
        self.assertEqual(rec['financial'],'unknown');self.assertFalse(rec['recovered_known'])
        self.assertEqual(r['totals']['unknown_vnd'],'87.5')

    def test_trace_cost_cannot_overwrite_conflicting_ledger_amount(self):
        next(r for r in self.rows if r['request_id']=='r-recovered')['amount_vnd']='1'
        r=self.assess();self.assertFalse(r['gate']['clean']);self.assertEqual(r['totals']['known_vnd'],'1')

    def test_absent_ledger_with_sent_trace_is_pending_or_missing(self):
        self.rows=[r for r in self.rows if r['request_id']!='r-header']
        r=self.assess();self.assertFalse(r['gate']['clean'])
        self.assertIn('r-header',r['gate']['incomplete'])

    def test_missing_or_future_clock_keeps_reserved_in_scope(self):
        for stamp in (None,200,300):
            with self.subTest(stamp=stamp):
                rows=deepcopy(self.rows);rows[-2]['created_wall_s']=stamp
                events=[e for e in self.events if e.get('attempt_id')!='r-old']
                r=D.inspect(rows,[lines(events)],[SID],100000,turn_logs=[self.turns],cohort=self.cohort,checked_ms=250000)
                self.assertIn('r-old',r['gate']['reserved']);self.assertFalse(r['gate']['clean'])

    def test_conflicting_creation_anchors_do_not_hide_new_reservation(self):
        next(r for r in self.rows if r['request_id']=='r-old')['created_wall_s']=120
        self.assertIn('r-old',self.assess()['gate']['reserved'])

    def test_reservation_created_before_baseline_stays_old_even_if_http_starts_later(self):
        next(e for e in self.events if e.get('attempt_id')=='r-old')['at_ms']=120000
        r=self.assess();self.assertTrue(r['gate']['clean'])
        self.assertEqual([x['request_id'] for x in r['before_baseline']],['r-old'])

    def test_no_clock_table_does_not_silently_discard_old_reserved(self):
        self.rows[-2]['created_wall_s']=None
        self.events=[e for e in self.events if e.get('attempt_id')!='r-old']
        self.assertIn('r-old',self.assess()['gate']['reserved'])

    def test_new_metadata_deadline_30_8_and_old_trace_unknown(self):
        r=self.assess();h=next(x for x in r['requests'] if x['request_id']=='r-header')
        self.assertEqual(h['effective_header_timeout_s'],30);self.assertFalse(h['deadline_unknown'])
        for e in self.events:
            if e.get('attempt_id')=='r-header':e.update(collect_header=False,effective_header_timeout_s=8)
        h=next(x for x in self.assess()['requests'] if x['request_id']=='r-header')
        self.assertEqual(h['effective_header_timeout_s'],8)
        for e in self.events:
            e.pop('collect_header',None);e.pop('effective_header_timeout_s',None)
        h=next(x for x in self.assess()['requests'] if x['request_id']=='r-header')
        self.assertIsNone(h['effective_header_timeout_s']);self.assertTrue(h['deadline_unknown'])

    def test_conflicting_effective_metadata_cannot_be_inferred_from_elapsed(self):
        e=next(e for e in self.events if e['type']=='attempt_end' and e['attempt_id']=='r-header')
        e['effective_header_timeout_s']=8;e['elapsed_ms']=30001
        self.assertFalse(self.assess()['gate']['clean'])

    def test_unsent_null_deadline_and_off_custom_deadline_do_not_break_reader(self):
        self.rows.append(dict(self.rows[0],request_id='r-unsent',status='final',amount_vnd='0'))
        self.events.append(dict(type='attempt_end',attempt_id='r-unsent',at_ms=130000,
            outcome='cancelled_before_send',cost={'vnd':'0'},usage=None,
            collect_header=False,effective_header_timeout_s=None))
        self.assertTrue(self.assess()['gate']['clean'])
        for e in self.events:
            if e.get('attempt_id')=='r-header':e.update(collect_header=False,effective_header_timeout_s=45)
        h=next(x for x in self.assess()['requests'] if x['request_id']=='r-header')
        self.assertEqual(h['effective_header_timeout_s'],45)

    def test_bad_effective_deadline_type_is_not_silently_accepted(self):
        self.events[0]['collect_header']='true'
        self.assertFalse(self.assess()['gate']['clean'])

    def test_unknown_additional_trace_fields_do_not_break_reader_or_export_text(self):
        for e in self.events:e.update(text='PRIVATE-SENTINEL',prompt='PRIVATE-SENTINEL',future_metadata={'anything':1})
        r=self.assess();self.assertTrue(r['gate']['clean']);self.assertNotIn('PRIVATE-SENTINEL',json.dumps(r))

    def test_malformed_and_partial_trace_or_turn_logs_are_not_ignored(self):
        for extra in (b'{broken}\n',b'{"type":'):
            r=D.inspect(self.rows,[lines(self.events)+extra],[SID],100000,turn_logs=[self.turns],cohort=self.cohort,checked_ms=250000)
            self.assertFalse(r['gate']['clean']);self.assertTrue(r['gate']['source_issues'])
        self.assertFalse(self.assess(turn_logs=[self.turns+b'{bad}\n'])['gate']['clean'])

    def test_bad_end_schema_is_not_completion_or_recovered_usage(self):
        index=next(i for i,e in enumerate(self.events) if e['type']=='attempt_end' and e['attempt_id']=='r-header')
        original=deepcopy(self.events[index])
        for change in ({'outcome':None},{'cost':'bad'},{'usage':{}},
                       {'usage':{'input_tokens':True,'output_tokens':1}}):
            with self.subTest(change=change):
                self.events[index]=dict(original,**change)
                r=self.assess();self.assertFalse(r['gate']['clean']);self.assertIn('r-header',r['gate']['pending'])

    def test_negative_nan_or_duplicate_money_and_identity_fail_closed(self):
        for value in ('-1','NaN','Infinity',True):
            rows=deepcopy(self.rows);rows[0]['amount_vnd']=value
            with self.subTest(value=value),self.assertRaises(ValueError):D.inspect(rows,[],[SID],100000,checked_ms=250000)
        with self.assertRaises(ValueError):D.inspect(self.rows+[self.rows[0]],[],[SID],100000,checked_ms=250000)
        for stamp in (True,-1,float('nan')):
            rows=deepcopy(self.rows);rows[0]['created_wall_s']=stamp
            with self.subTest(stamp=stamp),self.assertRaises(ValueError):D.inspect(rows,[],[SID],100000,checked_ms=250000)

    def test_trace_is_required_to_match_sha_no_chmod_or_symlink(self):
        path=F/'trace.jsonl';mode=path.stat().st_mode
        self.assertEqual(D.pinned(path,D.sha(path.read_bytes())),path.read_bytes())
        self.assertEqual(path.stat().st_mode,mode)
        with self.assertRaises(ValueError):D.pinned(path,'0'*64)
        with tempfile.TemporaryDirectory(dir=F) as tmp:
            link=Path(tmp)/'link';link.symlink_to(path.resolve())
            with self.assertRaises(ValueError):D.pinned(link,D.sha(path.read_bytes()))

    def test_sqlite_read_only_snapshot_sees_wal_and_leaves_db_unchanged(self):
        with tempfile.TemporaryDirectory(dir=F) as tmp:
            path=Path(tmp)/'ledger.sqlite3';writer=create_db(path,self.rows)
            writer.execute('PRAGMA journal_mode=WAL')
            writer.execute("UPDATE requests SET amount='21' WHERE id='r-header'");writer.commit()
            prior={p.name:p.read_bytes() for p in Path(tmp).iterdir() if p.suffix!='-shm' and not p.name.endswith('-shm')}
            rows,pin=D.ledger_snapshot(path)
            self.assertEqual(next(r for r in rows if r['request_id']=='r-header')['amount_vnd'],'21')
            self.assertTrue(pin['clock_available'])
            for name,data in prior.items():self.assertEqual((Path(tmp)/name).read_bytes(),data)
            writer.close()

    def test_missing_clock_table_supported_and_missing_db_never_created(self):
        with tempfile.TemporaryDirectory(dir=F) as tmp:
            path=Path(tmp)/'ledger';create_db(path,self.rows,clock=False).close()
            rows,pin=D.ledger_snapshot(path)
            self.assertFalse(pin['clock_available']);self.assertTrue(all(r['created_wall_s'] is None for r in rows))
            missing=Path(tmp)/'missing'
            with self.assertRaises(ValueError):D.ledger_snapshot(missing)
            self.assertFalse(missing.exists())

    def test_cli_report_exclusive_0600_and_no_shell_or_api(self):
        with tempfile.TemporaryDirectory(dir=F) as tmp:
            p=Path(tmp);db=p/'ledger';create_db(db,self.rows).close()
            args=['drain_check','--ledger',str(db),'--trace',str(F/'trace.jsonl'),'--trace-sha256',D.sha((F/'trace.jsonl').read_bytes()),
                  '--turn-log',str(F/'turns.jsonl'),'--turn-log-sha256',D.sha(self.turns),
                  '--cohort',str(F/'cohort.json'),'--cohort-sha256',D.sha((F/'cohort.json').read_bytes()),
                  '--session-id',SID,'--since','1970-01-01T00:01:40+00:00','--out',str(p/'out.json')]
            stdout=io.StringIO()
            with mock.patch('sys.argv',args),mock.patch.object(D.time,'time',return_value=250),contextlib.redirect_stdout(stdout),self.assertRaises(SystemExit) as exit:
                D.main()
            self.assertEqual(exit.exception.code,0);self.assertIn('CLEAN_AT_SNAPSHOT',stdout.getvalue())
            self.assertIn('r-header',stdout.getvalue());self.assertEqual((p/'out.json').stat().st_mode&0o777,0o600)
            with mock.patch('sys.argv',args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as exit:D.main()
            self.assertEqual(exit.exception.code,2)

    def test_cli_pending_exit_three_and_invalid_hash_never_writes_report(self):
        with tempfile.TemporaryDirectory(dir=F) as tmp:
            p=Path(tmp);db=p/'ledger';create_db(db,self.rows).close()
            args=['drain_check','--ledger',str(db),'--trace',str(F/'trace.jsonl'),
                '--trace-sha256',D.sha((F/'trace.jsonl').read_bytes()),'--session-id',SID,
                '--since','1970-01-01T00:01:40+00:00','--out',str(p/'blocked.json')]
            # Thiếu turn-log/cohort nên NULL chưa gán: phải chặn, không giả cổng sạch.
            with mock.patch('sys.argv',args),mock.patch.object(D.time,'time',return_value=250),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as exit:D.main()
            self.assertEqual(exit.exception.code,3);self.assertTrue((p/'blocked.json').exists())
            args[-1]=str(p/'invalid.json');args[args.index('--trace-sha256')+1]='0'*64
            with mock.patch('sys.argv',args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as exit:D.main()
            self.assertEqual(exit.exception.code,2);self.assertFalse((p/'invalid.json').exists())

    def test_fixture_hashes(self):
        for line in (F/'SHA256SUMS').read_text().splitlines():
            digest,name=line.split('  ');self.assertEqual(D.sha((F/name).read_bytes()),digest)


if __name__=='__main__':unittest.main()
