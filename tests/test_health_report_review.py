"""Review T5.56 e2467b5: JSONL giả, chỉ đọc/tính; không server/GPU/socket/model."""
import json
import math
from pathlib import Path
import unittest
from server.app.health_report import read_events, report_day, summarize

FIXTURE=Path(__file__).parent/'fixtures/health'

def load(name):
    rows,bad=read_events(FIXTURE/name)
    if bad:raise AssertionError(f'Fixture {name} có dòng hỏng ngoài dự kiến')
    return rows

class HealthReportControls(unittest.TestCase):
    def test_clean_stop_is_one_30second_session(self):
        r=summarize(load('clean.jsonl'))
        self.assertEqual((r['sessions'],r['session_active_s']),(1,30))
        self.assertEqual((r['server_starts'],r['server_stops'],r['unclean_restarts']),(1,1,0))
        self.assertEqual(r['disconnect_reasons'],{'client':1})

    def test_same_day_crash_cut_is_lower_bound_not_restart_time(self):
        r=summarize(load('crash-restart.jsonl'))
        self.assertEqual(r['unclean_restarts'],1)
        self.assertEqual(r['session_active_s'],120)
        cut=[s for s in r['session_list'] if s['end']=='cut']
        self.assertEqual(cut,[dict(session_id='fixture-a',active_s=60,end='cut')])

    def test_eof_unclosed_has_only_60seconds_confirmed_not_invented_now(self):
        r=summarize(load('eof-unclosed.jsonl'))
        self.assertEqual(r['session_active_s'],60)
        self.assertEqual(r['session_list'][0]['end'],'cut')
        self.assertEqual(r['unclean_restarts'],0)  # Chưa có start sau: không đủ chứng cứ gọi crash.
        # still_running chỉ đếm start chưa có stop; không phải liveness runtime.

    def test_reconnect_can_precede_old_replaced_disconnect_without_extra_session(self):
        r=summarize(load('reconnect-replaced.jsonl'))
        self.assertEqual((r['ws_connects'],r['ws_reconnects'],r['session_resumes']),(1,1,1))
        self.assertEqual((r['sessions'],r['session_active_s']),(1,79))
        self.assertEqual(r['disconnect_reasons'],{'replaced':1,'idle':1})
        self.assertEqual(r['errors'],{})

    def test_tabs_overlap_session_seconds_are_not_server_uptime(self):
        r=summarize(load('multi-tabs.jsonl'))
        self.assertEqual((r['sessions'],r['session_active_s']),(2,71))
        self.assertEqual(r['disconnect_reasons'],{'replaced':1})
        self.assertGreater(r['session_active_s'],63) # 61s A +10s B; không dùng tổng này làm giờ làm việc.

    def test_expiry_of_already_stopped_session_does_not_count_twice(self):
        r=summarize(load('stopped-expiry.jsonl'))
        self.assertEqual((r['sessions'],r['session_active_s']),(1,10))

class HealthReportKnownGaps(unittest.TestCase):
    @unittest.expectedFailure
    def test_H01_daily_time_splits_continuous_session_at_midnight(self):
        a=report_day(FIXTURE/'midnight','2026-10-23')
        b=report_day(FIXTURE/'midnight','2026-10-24')
        self.assertEqual((a['session_active_s'],b['session_active_s']),(60,60))
        self.assertEqual(a['session_active_s']+b['session_active_s'],120)

    @unittest.expectedFailure
    def test_H02_restart_after_midnight_detects_unclosed_prior_process(self):
        r=report_day(FIXTURE/'midnight-restart','2026-10-24')
        self.assertEqual(r['unclean_restarts'],1)

    @unittest.expectedFailure
    def test_H03_distinct_ports_are_not_unclean_restart_and_do_not_duplicate_sessions(self):
        r=summarize(load('parallel-ports.jsonl'))
        self.assertEqual(r['unclean_restarts'],0)
        self.assertEqual((r['sessions'],r['session_active_s']),(2,40))

    @unittest.expectedFailure
    def test_H04_corrupt_metadata_does_not_crash_or_emit_nonfinite_totals(self):
        r=report_day(FIXTURE/'malformed','2026-10-23')
        self.assertEqual(r['bad_lines'],3)
        self.assertEqual(r['server_starts'],0)
        self.assertTrue(math.isfinite(r['session_active_s']))
        json.dumps(r,allow_nan=False)

if __name__=='__main__':unittest.main()
