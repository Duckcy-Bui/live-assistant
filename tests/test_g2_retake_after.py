"""Hậu kiểm bằng dữ liệu giả; live branch cũng tiêm GET/cleanup giả, không key/mạng."""
import contextlib
from datetime import datetime, timedelta
import io
import json
from pathlib import Path
import sqlite3
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

from bench import g2_retake_after as G

F = G.DEFAULT.parent


class RetakeAfterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='.qa-after-', dir=G.FIXTURES)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.spec = json.loads(G.DEFAULT.read_text())
        for name, item in self.spec['sources'].items():
            path = self.base/(name+'.fixture')
            path.write_bytes((F/item['path']).read_bytes())
            path.chmod(0o600)
            item['path'] = path.name
        self.path = self.base/'manifest.json'
        self.after = self.get('after')

    def get(self, name):
        return json.loads((self.base/self.spec['sources'][name]['path']).read_bytes())

    def put(self, name, value, *, raw=False):
        path = self.base/self.spec['sources'][name]['path']
        path.write_text(value if raw else json.dumps(value, ensure_ascii=False)+'\n')
        self.spec['sources'][name]['sha256'] = G.D.sha(path.read_bytes())

    def execute(self, *, live=False, fetch=None, confirm=None, cap=100):
        self.path.write_text(json.dumps(self.spec))
        with contextlib.redirect_stdout(io.StringIO()):
            return G.run(self.path, self.base/'out', live=live,
                         manifest_sha256=G.D.sha(self.path.read_bytes()), max_run_vnd=cap,
                         usage_fetch=fetch, shutdown_confirm=confirm)

    def prepare_live(self):
        # Dry-run corpus bất biến; nhánh live giả dùng ngày hiện tại để test không đỏ vào ngày mai.
        now = datetime.now().astimezone()
        before = self.get('before'); before['at'] = now.isoformat(); before['ledger']['day'] = now.date().isoformat()
        self.put('before', before)
        rows = self.get('ledger_rows')
        for row in rows:
            row.update(day=now.date().isoformat(), created_wall_s=now.timestamp())
        self.put('ledger_rows', rows)
        path = self.base/self.spec['sources']['trace']['path']
        events = [json.loads(x) for x in path.read_text().splitlines()]
        for event in events: event['at_ms'] = now.timestamp()*1000
        self.put('trace', ''.join(json.dumps(e)+'\n' for e in events), raw=True)
        self.spec['mode'] = 'live'
        self.spec['ledger'] = 'ledger.sqlite3'
        self.spec['live'] = dict(go_ref='FAKE-GO-UNIT-ONLY', port=8770, pids=[99999999],
                                 config=str(G.ROOT/'config/config.toml'))
        with sqlite3.connect(self.base/'ledger.sqlite3') as con:
            con.execute('CREATE TABLE requests(id TEXT,day TEXT,reserved TEXT,amount TEXT,status TEXT,bucket TEXT)')
            con.execute('CREATE TABLE request_clock(id TEXT,wall REAL)')
            for row in self.get('ledger_rows'):
                con.execute('INSERT INTO requests VALUES(?,?,?,?,?,?)', tuple(row[k] for k in
                    ('request_id','day','reserved_vnd','amount_vnd','status','bucket')))
                con.execute('INSERT INTO request_clock VALUES(?,?)', (row['request_id'],row['created_wall_s']))
        self.after['at'] = (now+timedelta(seconds=10)).isoformat()
        self.after['ledger']['day'] = now.date().isoformat()

    @staticmethod
    def clean(*_):
        return dict(clean=True, confirmed=True, fake=True)

    def code(self, result):
        return result['steps'][-1].get('code')

    def test_fixture_full_pipeline_has_exact_stage_order_and_zero_get(self):
        with mock.patch.object(G, 'live_snapshot', side_effect=AssertionError('no GET')):
            r = self.execute()
        self.assertEqual(r['status'], 'COMPLETE_DRAFT'); self.assertEqual(r['get_count'], 0)
        self.assertEqual([s['step'] for s in r['steps']],
            ['drain_check','shutdown','shop_usage_after','diff','owner_turns','owner_content','llm_drain_summary'])
        self.assertTrue(all(x['status'] == 'FIXTURE — KHÔNG NGHIỆM THU' for x in r['table']))

    def test_default_cli_runs_fixture_without_live_flag(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = G.main(['--out-dir', str(self.base/'out')])
        self.assertEqual(code, 0); self.assertIn('GET_attempts=0', out.getvalue())

    def test_outputs_private_exclusive_and_sources_unchanged(self):
        before = {p: p.read_bytes() for p in self.base.iterdir() if p.is_file()}
        self.execute()
        for p in (self.base/'out').iterdir():
            if p.is_file(): self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE((self.base/'out').stat().st_mode), 0o700)
        for p, raw in before.items(): self.assertEqual(p.read_bytes(), raw)
        with self.assertRaises(FileExistsError): self.execute()

    def test_reports_never_contain_conversation_or_unrelated_server_log(self):
        self.execute()
        for path in (self.base/'out').glob('*.json'):
            if path.name == 'fixture-conversation.json': continue
            raw = path.read_text()
            self.assertNotIn('QA_LOG_TEXT_PRIVATE', raw)
            self.assertNotIn('Đầu tiên bạn cần kiểm tra...', raw)
            self.assertNotIn('QA_PAGE_UNMARKED_ONLY', raw)

    def test_summary_stopping_and_duplicate_final_not_double_counted(self):
        self.execute()
        summary = json.loads((self.base/'out/07-llm-drain-summary.json').read_text())
        self.assertEqual(summary['totals']['attempts_sent'], 1)
        self.assertEqual(summary['totals']['recovered_known'], 1)
        self.assertEqual(summary['totals']['unknown'], 0)
        drain = json.loads((self.base/'out/01-drain-check.json').read_text())
        self.assertEqual(drain['totals']['unknown_vnd'], '4')  # TTS: không được dùng LLM summary để xoá

    def test_unmarked_auxiliary_and_missing_answer_stay_unassessed(self):
        self.execute()
        content = json.loads((self.base/'out/06-owner-content.json').read_text())
        self.assertEqual(content['unmarked_exchanges'], 1)
        self.assertEqual(content['auxiliary_summary']['cancel'], 1)
        self.assertEqual(content['summary']['PASS'], 0)

    def test_missing_calibration_never_becomes_zero_latency_or_g2_pass(self):
        r = self.execute(); detail = r['table'][1]['detail']
        self.assertEqual(detail['measured'], 0); self.assertEqual(detail['turns'], 5)
        turns = json.loads((self.base/'out/05-owner-turns.json').read_text())
        self.assertIsNone(turns['rows'][0]['perceived_latency_ms'])

    def test_new_reserved_prevents_every_later_step(self):
        rows = self.get('ledger_rows'); rows[0].update(status='reserved', amount_vnd='20')
        self.put('ledger_rows', rows)
        r = self.execute(fetch=mock.Mock(side_effect=AssertionError('no GET')))
        self.assertEqual(self.code(r), 'drain_gate_blocked')
        self.assertFalse((self.base/'out/02-shutdown.json').exists())

    def test_bad_source_sha_blocks_before_gate(self):
        self.spec['sources']['trace']['sha256'] = '0'*64
        r = self.execute(); self.assertEqual(r['steps'][-1]['step'], 'preflight')
        self.assertFalse((self.base/'out/01-drain-check.json').exists())

    def test_fixture_cannot_open_nonfixture_paths(self):
        self.spec['sources']['trace']['path'] = str(G.ROOT/'config/config.toml')
        self.assertEqual(self.code(self.execute()), 'fixture_source_outside_fixtures')

    def test_no_requests_stopped_confirmation_blocks(self):
        self.spec['requests_stopped_confirmed'] = False
        self.assertEqual(self.code(self.execute()), 'requests_not_stopped')

    def test_live_manifest_without_live_flag_never_attempts_get(self):
        self.prepare_live(); fetch = mock.Mock()
        r = self.execute(fetch=fetch); fetch.assert_not_called()
        self.assertEqual(self.code(r), 'manifest_mode_requires_explicit_live')

    def test_live_cli_without_manifest_sha_never_gets_usage(self):
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(G, 'live_snapshot') as fetch:
            code = G.main(['--live', '--max-run-vnd', '100', '--out-dir', str(self.base/'out')])
        self.assertEqual(code, 3); fetch.assert_not_called()

    def test_old_shared_key_path_rejected_before_snapshot(self):
        from server.voice.spike import shop_usage as shop
        with mock.patch.object(shop, 'shop_config', return_value=SimpleNamespace(key_path=Path('~/.config/shopaikey/key'))), \
             mock.patch.object(shop, 'snapshot') as fetch:
            with self.assertRaisesRegex(G.Blocked, 'wrong_live_key_path'):
                G.live_snapshot(G.ROOT/'config/config.toml', self.base/'unused.sqlite3')
            fetch.assert_not_called()

    def test_live_get_once_only_after_confirm_and_gate(self):
        self.prepare_live(); order = []
        def confirm(digest, control):
            self.assertTrue((self.base/'out/01-drain-check.json').exists())
            self.assertEqual(len(digest), 64); order.append('shutdown'); return self.clean()
        def fetch(*_):
            self.assertTrue((self.base/'out/02-shutdown.json').exists())
            order.append('GET'); return self.after
        r = self.execute(live=True, fetch=fetch, confirm=confirm)
        self.assertEqual(r['status'], 'COMPLETE_DRAFT'); self.assertEqual(order, ['shutdown', 'GET'])
        self.assertEqual(r['get_count'], 1); self.assertEqual(r['table'][2]['status'], 'CHƯA CHỐT')

    def test_live_blocked_gate_does_not_prompt_shutdown_or_get(self):
        self.prepare_live()
        with sqlite3.connect(self.base/'ledger.sqlite3') as c:
            c.execute("UPDATE requests SET status='reserved' WHERE id='qa-after-llm'")
        fetch = mock.Mock(); confirm = mock.Mock()
        r = self.execute(live=True, fetch=fetch, confirm=confirm)
        self.assertEqual(self.code(r), 'drain_gate_blocked'); fetch.assert_not_called(); confirm.assert_not_called()

    def test_live_requires_private_conversation_and_does_not_chmod(self):
        self.prepare_live(); p = self.base/self.spec['sources']['conversation']['path']; p.chmod(0o644)
        fetch = mock.Mock(); r = self.execute(live=True, fetch=fetch, confirm=self.clean)
        self.assertEqual(r['steps'][-1]['step'], 'preflight'); fetch.assert_not_called()
        self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o644)

    def test_live_symlink_conversation_blocked(self):
        self.prepare_live(); p = self.base/self.spec['sources']['conversation']['path']
        p.rename(self.base/'real.json'); p.symlink_to(self.base/'real.json')
        r = self.execute(live=True); self.assertEqual(r['steps'][-1]['step'], 'preflight')

    def test_live_requires_cap_before_get(self):
        self.prepare_live(); fetch = mock.Mock()
        r = self.execute(live=True, cap=None, fetch=fetch)
        self.assertEqual(self.code(r), 'live_cap_required'); fetch.assert_not_called()

    def test_live_rejected_shutdown_never_gets_usage(self):
        self.prepare_live(); fetch = mock.Mock()
        r = self.execute(live=True, confirm=lambda *_: dict(confirmed=True,clean=False), fetch=fetch)
        self.assertEqual(self.code(r), 'shutdown_not_confirmed'); fetch.assert_not_called()

    def test_ledger_change_after_gate_blocks_get(self):
        self.prepare_live(); fetch = mock.Mock()
        def confirm(*_):
            with sqlite3.connect(self.base/'ledger.sqlite3') as c:
                c.execute("UPDATE requests SET amount='9' WHERE id='qa-after-tts'")
            return self.clean()
        r = self.execute(live=True, confirm=confirm, fetch=fetch)
        self.assertEqual(self.code(r), 'ledger_changed_after_gate'); fetch.assert_not_called()

    def test_usage_error_is_one_attempt_no_retry_no_diff(self):
        self.prepare_live(); fetch = mock.Mock(side_effect=RuntimeError('PRIVATE_ERROR_BODY'))
        r = self.execute(live=True, confirm=self.clean, fetch=fetch)
        self.assertEqual(fetch.call_count, 1); self.assertEqual(r['get_count'], 1)
        self.assertFalse((self.base/'out/04-cost-diff.json').exists())
        self.assertNotIn('PRIVATE_ERROR_BODY', (self.base/'out/result.json').read_text())

    def test_usage_day_change_stops_before_diff(self):
        after = self.get('after'); after['at'] = '2026-10-24T01:00:00+07:00'; after['ledger']['day'] = '2026-10-24'
        self.put('after', after); r = self.execute()
        self.assertEqual(self.code(r), 'usage_date_changed'); self.assertFalse((self.base/'out/04-cost-diff.json').exists())

    def test_counter_regression_and_invalid_money_block(self):
        after = self.get('after'); after['vnd'] = -1; self.put('after', after)
        r = self.execute(); self.assertEqual(self.code(r), 'invalid_usage_amount')

    def test_diff_failure_is_evidence_not_hidden_or_retry(self):
        after = self.get('after'); after['vnd'] = 2; self.put('after', after)
        r = self.execute(); self.assertEqual(r['status'], 'COMPLETE_DRAFT')
        self.assertIs(r['table'][2]['detail']['within_10pct'], False)
        self.assertTrue((self.base/'out/06-owner-content.json').exists())

    def test_ledger_delta_must_cover_exact_session_not_other_activity(self):
        before = self.get('before'); before['ledger'].update(total_vnd=1, by_status={'final':dict(count=1,vnd=1)})
        self.put('before', before); r = self.execute()
        self.assertEqual(self.code(r), 'ledger_delta_outside_session_scope')
        self.assertFalse((self.base/'out/05-owner-turns.json').exists())

    def test_real_cap_exceeded_stops_cpu_steps_after_diff(self):
        self.prepare_live(); r = self.execute(live=True, fetch=lambda *_: self.after, confirm=self.clean, cap=1)
        self.assertEqual(self.code(r), 'real_run_cap_exceeded'); self.assertEqual(r['get_count'], 1)
        self.assertFalse((self.base/'out/05-owner-turns.json').exists())

    def test_partial_turn_log_is_already_blocked_at_drain_before_get(self):
        p = self.base/self.spec['sources']['turns']['path']
        self.put('turns', p.read_text().rstrip('\n'), raw=True)
        r = self.execute(); self.assertEqual(self.code(r), 'drain_gate_blocked')
        self.assertFalse((self.base/'out/06-owner-content.json').exists())

    def test_missing_summary_is_not_zero_or_clean(self):
        self.put('server_log', 'INFO nothing\n', raw=True)
        r = self.execute(); self.assertEqual(self.code(r), 'drain_summary_missing_final')

    def test_stopping_only_summary_does_not_count_as_final(self):
        text = (self.base/self.spec['sources']['server_log']['path']).read_text()
        self.put('server_log', text.splitlines(keepends=True)[1], raw=True)
        self.assertEqual(self.code(self.execute()), 'drain_summary_missing_final')

    def test_multiple_disjoint_cohorts_are_summed_once(self):
        text = (self.base/self.spec['sources']['server_log']['path']).read_text()
        row = json.loads(text.splitlines()[2].split('LLM_DRAIN_SUMMARY ')[1]); row['cohort'] = 2
        out = G.read_summaries((text+'INFO LLM_DRAIN_SUMMARY '+json.dumps(row)+'\n').encode(), self.spec['session_id'])
        self.assertEqual(out['totals']['attempts_sent'], 2); self.assertEqual(len(out['cohorts']), 2)

    def test_conflicting_final_for_same_cohort_is_blocked(self):
        text = (self.base/self.spec['sources']['server_log']['path']).read_text()
        row = json.loads(text.splitlines()[2].split('LLM_DRAIN_SUMMARY ')[1]); row['unknown'] = 1
        self.put('server_log', text+'INFO LLM_DRAIN_SUMMARY '+json.dumps(row)+'\n', raw=True)
        self.assertEqual(self.code(self.execute()), 'conflicting_summary_cohort')

    def test_summary_pending_cannot_be_claimed_clean(self):
        text = (self.base/self.spec['sources']['server_log']['path']).read_text()
        row = json.loads(text.splitlines()[2].split('LLM_DRAIN_SUMMARY ')[1]); row['pending'] = 1
        self.put('server_log', 'INFO LLM_DRAIN_SUMMARY '+json.dumps(row)+'\n', raw=True)
        self.assertEqual(self.code(self.execute()), 'summary_clean_conflict')

    def test_cleanup_confirmation_is_bound_to_gate_sha(self):
        with mock.patch.object(G.sys.stdin, 'isatty', return_value=True), \
             mock.patch('builtins.input', return_value='SHUTDOWN wrong'), \
             contextlib.redirect_stdout(io.StringIO()), mock.patch.object(G, 'shutdown_is_clean') as check:
            with self.assertRaisesRegex(G.Blocked, 'shutdown_not_confirmed'):
                G.confirm_shutdown('a'*64, dict(port=8770,pids=[99999]))
            check.assert_not_called()

    def test_cleanup_noninteractive_blocks(self):
        with mock.patch.object(G.sys.stdin, 'isatty', return_value=False):
            with self.assertRaisesRegex(G.Blocked, 'shutdown_needs_interactive_terminal'):
                G.confirm_shutdown('a'*64, {})

    def test_port_listener_blocks_even_if_pid_has_gone(self):
        rows = 'header\n 0: 0100007F:'+format(8770, '04X')+' 00000000:0000 0A\n'
        with mock.patch.object(Path, 'read_text', return_value=rows), mock.patch.object(Path, 'exists', return_value=False):
            self.assertFalse(G.shutdown_is_clean(8770, [99999]))

    def test_pid_still_alive_blocks_without_sending_signal(self):
        with mock.patch.object(Path, 'read_text', return_value='header\n'), mock.patch.object(Path, 'exists', return_value=True):
            self.assertFalse(G.shutdown_is_clean(8770, [99999]))

    def test_closed_port_and_gone_pids_are_clean(self):
        with mock.patch.object(Path, 'read_text', return_value='header\n'), mock.patch.object(Path, 'exists', return_value=False):
            self.assertTrue(G.shutdown_is_clean(8770, [99999]))

    def test_future_cohort_without_prior_ones_is_missing_not_empty_success(self):
        text = (self.base/self.spec['sources']['server_log']['path']).read_text()
        row = json.loads(text.splitlines()[2].split('LLM_DRAIN_SUMMARY ')[1]); row['cohort'] = 999999999999
        with self.assertRaisesRegex(G.Blocked, 'drain_summary_missing_final'):
            G.read_summaries(('LLM_DRAIN_SUMMARY '+json.dumps(row)+'\n').encode(), self.spec['session_id'])

    def test_fixture_hash_manifest_is_correct(self):
        for line in (F/'SHA256SUMS').read_text().splitlines():
            digest,name = line.split('  ')
            self.assertEqual(G.D.sha((F/name).read_bytes()), digest)


if __name__ == '__main__': unittest.main()
