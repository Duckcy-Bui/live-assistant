"""T5.67: chỉ JSONL giả, clock/math, stdout/file riêng; không ASGI/model/socket/API."""
from copy import deepcopy
import contextlib
from datetime import datetime
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from bench import g4_daily as G

F=Path(__file__).parent/'fixtures/g4-daily';DAY='2026-10-23'
BASE=datetime.fromisoformat(DAY+'T09:00:00+07:00').timestamp()*1000

def evidence():
    he,_,_=G.read_health(F);te,_,_=G.read_logs(F,'trial');ue,_,_=G.read_logs(F,'turns')
    review=json.loads((F/'evidence.json').read_text())['days'][DAY]
    policy=json.loads((F/'policy-test-only.json').read_text())
    return [DAY,he,te,ue,review,policy]

def trial(kind,seconds,**fields):return dict(v=1,event=kind,at_ms=BASE+seconds*1000,session_id='g4-fixture-real',**fields)

class G4DailyTests(unittest.TestCase):
    def test_complete_synthetic_evidence_passes_selected_test_parameters(self):
        r=G.daily(*evidence())
        self.assertEqual(r['status'],'đạt');self.assertEqual((r['real_use_minutes'],r['real_turns'],r['with_reply']),(70,30,30))
        self.assertEqual(r['missing'],[]);self.assertEqual(r['manual_restart_confirmed'],0)
        self.assertEqual(r['money']['app_today_vnd'],300)

    def test_no_policy_does_not_pick_recommendations_or_thresholds(self):
        e=evidence();e[5]={};r=G.daily(*e)
        self.assertEqual(r['status'],'chưa đủ bằng chứng')
        self.assertEqual(set(r['policies'].values()),{'chưa chốt'})
        self.assertEqual(r['real_turns'],30)

    def test_missing_trial_is_UNRUN_not_zero_minutes_or_turns(self):
        e=evidence();e[2]=[];r=G.daily(*e)
        self.assertEqual(r['trial_status'],'UNRUN');self.assertIsNone(r['real_use_minutes']);self.assertIsNone(r['real_turns'])
        self.assertEqual(r['status'],'chưa đủ bằng chứng')

    def test_open_interval_not_extended_to_health_stop_or_now(self):
        e=evidence();e[2]=[x for x in e[2] if x['event']!='use_stop'];r=G.daily(*e)
        self.assertIn('unclosed_use_interval',r['missing']);self.assertEqual(r['status'],'chưa đủ bằng chứng')
        self.assertEqual(r['real_use_minutes'],0) # chỉ tổng lowerbound khoảng đã đóng, không đổ70phút uptime vào.

    def test_overlap_sessions_union_and_midnight_clip(self):
        events=[trial('use_start',0),trial('use_stop',4200),dict(trial('use_start',1800),session_id='second'),dict(trial('use_stop',5400),session_id='second')]
        t=G.trial_day(sorted(events,key=lambda x:x['at_ms']),DAY,{})
        self.assertEqual(G.seconds(t['closed_use']),5400)
        start=datetime.fromisoformat(DAY+'T23:50:00+07:00').timestamp()*1000
        events=[dict(trial('use_start',0),at_ms=start),dict(trial('use_stop',0),at_ms=start+1800000)]
        self.assertEqual(G.seconds(G.trial_day(events,DAY,{})['closed_use']),600)
        self.assertEqual(G.seconds(G.trial_day(events,'2026-10-24',{})['closed_use']),1200)

    def test_duplicate_cost_observe_draft_fake_do_not_add_asked_turns(self):
        r=G.daily(*evidence());self.assertEqual(r['real_turns'],30)
        self.assertEqual(r['turn_counts']['excluded'],{'observe':1,'draft_or_cost_only':1,'fake':1})
        self.assertEqual(r['money']['app_today_vnd'],300) # không cộng mọi cost.today hoặc discarded_vnd thêm lần2

    def test_missing_final_is_ambiguous_not_counted_as_real_question(self):
        e=evidence();e[3].append(dict(v=1,type='assistant_done',at_ms=BASE+4190000,session_id='g4-fixture-real',turn=50,model='claude-haiku-5-5'))
        r=G.daily(*e);self.assertEqual(r['real_turns'],30)
        self.assertEqual(r['turn_counts']['ambiguous_without_final'],1);self.assertNotEqual(r['status'],'đạt')

    def test_known_manual_restart_fails_even_when_questions_unsettled(self):
        e=evidence();e[2].append(trial('rescue',4220,rescue='restart_service'));e[5]={}
        r=G.daily(*e);self.assertEqual(r['manual_restart_confirmed'],1)
        self.assertEqual(r['status'],'không đạt');self.assertIn('confirmed_manual_server_restart',r['failed'])

    def test_rescue_none_cannot_erase_earlier_rescue(self):
        e=evidence();e[2].append(trial('rescue',4000,rescue='ctrl_c'))
        r=G.daily(*e);self.assertEqual(r['manual_restart_confirmed'],1)
        self.assertIn('rescue_none_conflicts_with_recorded_rescue',r['missing'])

    def test_absence_of_rescue_records_is_not_zero_without_checked_none(self):
        e=evidence();e[2]=[x for x in e[2] if x['event']!='rescue_none'];r=G.daily(*e)
        self.assertIsNone(r['manual_restart_confirmed']);self.assertNotEqual(r['status'],'đạt')

    def test_reboot_and_other_interventions_use_explicit_policy_parameters(self):
        e=evidence();e[2].append(trial('rescue',4220,rescue='reboot'));e[5]={}
        r=G.daily(*e);self.assertEqual(r['manual_restart_confirmed'],0);self.assertEqual(r['reboot_rescues'],1)
        self.assertEqual(r['status'],'chưa đủ bằng chứng')
        e[5]=evidence()[5];self.assertEqual(G.daily(*e)['status'],'không đạt')
        e=evidence();e[2].append(trial('rescue',4220,rescue='reload_page'))
        self.assertEqual(G.daily(*e)['status'],'không đạt')
        e[5]['Q3']['max_other_interventions']=1;self.assertEqual(G.daily(*e)['status'],'đạt')

    def test_network_recovery_uses_available_time_not_disconnect(self):
        e=evidence();e[4]['disruptions']=[dict(confirmed=True,at_ms=BASE+900000,kind='network',automatic=True,
            started_ms=BASE+900000,ended_ms=BASE+1020000,network_available_ms=BASE+1000000,restored_ms=BASE+1020000,state_restored=True)]
        e[5]['Q5'].update(max_single_downtime_s=300,max_total_downtime_s=300)
        r=G.daily(*e);self.assertEqual(r['automatic_recoveries'],1);self.assertEqual(r['downtime_known_s'],120)
        self.assertEqual(r['real_use_minutes'],68);self.assertNotIn('network_recovery_over_30s',r['failed'])
        e[4]['disruptions'][0]['network_available_ms']=BASE+980000
        self.assertIn('network_recovery_over_30s',G.daily(*e)['failed'])

    def test_unknown_duration_and_availability_stay_unknown(self):
        e=evidence();e[4]['disruptions']=[dict(confirmed=True,at_ms=BASE+900000,kind='network',automatic=True)]
        r=G.daily(*e);self.assertEqual(r['downtime_unknown'],1);self.assertEqual(r['unknown_network_recovery'],1)
        self.assertEqual(r['status'],'chưa đủ bằng chứng')

    def test_overlapping_downtime_is_subtracted_once(self):
        e=evidence();e[4]['disruptions']=[dict(confirmed=True,at_ms=BASE+a*1000,started_ms=BASE+a*1000,ended_ms=BASE+b*1000) for a,b in ((100,200),(150,250))]
        e[5]['Q5'].update(max_single_downtime_s=200,max_total_downtime_s=200)
        r=G.daily(*e);self.assertEqual(r['downtime_known_s'],150);self.assertEqual(r['real_use_minutes'],67.5)

    def test_health_reconnect_is_not_automatically_a_verified_recovery(self):
        e=evidence();e[1].append(dict(e[1][1],event='ws_reconnect',at_ms=BASE+100000))
        e[1].sort(key=lambda x:x['at_ms']);e[4].pop('incidents_complete')
        r=G.daily(*e);self.assertEqual(r['health_signals']['ws_reconnects'],1)
        self.assertIsNone(r['automatic_recoveries']);self.assertEqual(r['status'],'chưa đủ bằng chứng')

    def test_health_missing_or_unclassified_error_blocks_green(self):
        e=evidence();e[1]=[];r=G.daily(*e)
        self.assertTrue(r['health_signals']['no_data']);self.assertIsNone(r['health_signals']['app_errors'])
        self.assertIsNone(r['health_signals']['ws_reconnects'])
        e=evidence();e[1].append(dict(e[1][1],event='app_error',where='message',error='FixtureError',at_ms=BASE+100000))
        e[1].sort(key=lambda x:x['at_ms']);r=G.daily(*e)
        self.assertIn('health_signals_not_classified',r['missing'])

    def test_failed_and_partial_answer_count_separately(self):
        e=evidence();row=next(x for x in e[3] if x['type']=='assistant_done' and x['turn']==1)
        row.update(failed_segs=[1],interrupted=True,reason='tts_failed')
        r=G.daily(*e);self.assertEqual(r['real_turns'],30);self.assertEqual(r['with_reply'],30)
        self.assertEqual(r['turn_errors'],1);self.assertEqual(r['interrupted_turns'],1)

    def test_unknown_money_and_shop_difference_not_hidden(self):
        e=evidence();e[4]['financial']['unknown_vnd']=10
        self.assertIn('unsettled_money',G.daily(*e)['missing'])
        e[4]['financial']['shop_vnd']=500
        self.assertEqual(G.daily(*e)['status'],'không đạt')
        e=evidence();e[4].pop('financial');r=G.daily(*e)
        self.assertEqual(r['money']['app_today_vnd'],300);self.assertIsNone(r['money']['shop_delta_vnd'])
        self.assertEqual(r['status'],'chưa đủ bằng chứng')

    def test_privacy_notes_not_exported_and_source_backup_excluded(self):
        e=evidence();e[2].append(trial('incident',4220,note='PRIVATE-NOTE-DO-NOT-EXPORT'))
        r=G.daily(*e);self.assertNotIn('PRIVATE-NOTE-DO-NOT-EXPORT',json.dumps(r))
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            p=Path(directory);(p/'trial-2026-10-23.test-old.jsonl').write_text(json.dumps(e[2][0])+'\n')
            self.assertEqual(G.read_logs(p,'trial')[0],[])

    def test_bad_line_and_unclosed_last_line_report_missing_evidence(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            p=Path(directory);(p/'trial-2026-10-23.jsonl').write_text('{bad}\n{"v":1')
            events,bad,_=G.read_logs(p,'trial');self.assertEqual(events,[]);self.assertEqual(len(bad),2)
            e=evidence();r=G.daily(*e,bad=bad);self.assertIn('invalid_source_lines',r['missing'])

    def test_cli_one_line_per_day_jsonl_and_private_file(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            out=Path(directory)/'summary.jsonl'
            argv=['g4_daily','--logs-dir',str(F),'--day',DAY,'--day','2026-10-24','--out',str(out)]
            with mock.patch('sys.argv',argv):G.main()
            rows=[json.loads(line) for line in out.read_text().splitlines()]
            self.assertEqual(len(rows),2);self.assertEqual(out.stat().st_mode&0o777,0o600)
            self.assertTrue(all(r['status']=='chưa đủ bằng chứng' for r in rows))
            self.assertEqual(len(rows[0]['sources_sha256']),3)
            with mock.patch('sys.argv',argv),self.assertRaises(FileExistsError):G.main()

if __name__=='__main__':unittest.main()
