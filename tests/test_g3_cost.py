"""T5.41: tiền và gate phiên dài bằng JSON, không app/Whisper/API."""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from unittest import mock
import unittest
from bench import g3_cost
from bench.soak_server import VoiceMetrics

def stamp(ms):return datetime.fromtimestamp(ms/1000,timezone(timedelta(hours=7))).isoformat()
def evidence():
    rows=[dict(session_id='fixture',turn=i,case_started_ms=1000+i,answer='fixture',
               sentences_total=1,seg_status=['played']) for i in range(120)]
    run=dict(active_started_ms=1000,active_stopped_ms=1801000,results=rows,prelude_results=[],
             session_ids=['fixture'],connections=[{}],exclusive_paid_grant=True)
    before=dict(at=stamp(0),vnd=100,ledger=dict(total_vnd=200,unknown_vnd=10,day='2026-10-23'))
    after=dict(at=stamp(1901000),vnd=3100,ledger=dict(total_vnd=3450,unknown_vnd=35,day='2026-10-23'))
    return [run,before,after,dict(pending_attempts=[],ledger_statuses=[['estimated',120],['unknown',1]]),
            dict(at=stamp(1851000),all_clear=True)]

class G3CostTests(unittest.TestCase):
    def test_historical_actual_shop_and_recost_not_zero_unknown(self):
        projection=g3_cost.historical_projection();h,i=projection['groups']
        self.assertEqual(h['asked_including_preludes'],36)
        self.assertAlmostEqual(h['shop_vnd'],213.122,places=4)
        self.assertAlmostEqual(h['ledger_all_in_vnd'],213.09605,places=4)
        self.assertAlmostEqual(i['shop_vnd'],312.234,places=4)
        self.assertAlmostEqual(i['ledger_all_in_vnd'],353.039,places=4)
        self.assertAlmostEqual(i['projected_shop_vnd_h'],2081.56,places=3)
        self.assertGreater(i['unknown_vnd'],40)
        self.assertEqual(projection['historical_max_output_tokens'],160)
        self.assertEqual(projection['acceptance'],'UNASSESSED')
        self.assertEqual(len(projection['sources_sha256']),10)

    def test_projection_different_density_is_explicit(self):
        x=g3_cost.historical_projection(turns_per_hour=120)['groups'][0]
        y=g3_cost.historical_projection()['groups'][0]
        self.assertAlmostEqual(x['projected_shop_vnd_h']*2,y['projected_shop_vnd_h'])
        self.assertEqual(g3_cost.session_plan()['mode'],'PREPARED_NOT_RUN')

    def test_financial_rate_uses_active_window_and_includes_unknown(self):
        result=g3_cost.assess_session(*evidence())
        self.assertEqual(result['active_s'],1800);self.assertEqual(result['shop_vnd_h'],6000)
        self.assertEqual(result['ledger_all_in_vnd_h'],6500);self.assertEqual(result['unknown_delta_vnd'],25)
        self.assertTrue(result['eligible_continuous']);self.assertTrue(result['accounting_within_10pct'])
        self.assertEqual(result['acceptance'],'UNASSESSED')

    def test_missing_drain_or_pre_shutdown_snapshot_does_not_pass(self):
        for mutate in (lambda e:e.__setitem__(3,{}),lambda e:e[3].update(pending_attempts=['fixture']),
                       lambda e:e[3].update(ledger_statuses=[['reserved',1]]),
                       lambda e:e[4].update(at=stamp(1700000)),
                       lambda e:e[2].update(at=stamp(1801001)),
                       lambda e:e[4].update(all_clear=False)):
            e=evidence();mutate(e);self.assertFalse(g3_cost.assess_session(*e)['eligible_continuous'])

    def test_short_sparse_error_missing_audio_multi_session_or_duplicate_never_pass(self):
        for mutate in (lambda r:r.update(active_stopped_ms=1800999),lambda r:r['results'].pop(),
                       lambda r:r['results'][0].update(error='timeout'),
                       lambda r:r['results'][0].update(seg_status=['unacked']),
                       lambda r:r['session_ids'].append('extra'),lambda r:r['connections'].append({}),
                       lambda r:r['results'].__setitem__(1,deepcopy(r['results'][0])),
                       lambda r:r.update(exclusive_paid_grant=False)):
            e=evidence();mutate(e[0]);self.assertFalse(g3_cost.assess_session(*e)['eligible_continuous'])

    def test_high_unknown_affects_full_rate_and_accounting(self):
        e=evidence();e[2]['ledger'].update(total_vnd=4000,unknown_vnd=610)
        r=g3_cost.assess_session(*e)
        self.assertFalse(r['within_7000_ledger_all_in']);self.assertFalse(r['accounting_within_10pct'])
        self.assertTrue(r['within_7000_shop'])

    def test_day_change_and_counter_regression(self):
        e=evidence();e[2]['ledger']['day']='2026-10-24'
        self.assertFalse(g3_cost.assess_session(*e)['eligible_continuous'])
        e=evidence();e[2]['vnd']=99
        with self.assertRaises(ValueError):g3_cost.assess_session(*e)

    def test_invalid_duration_rejected_before_import_or_network(self):
        for duration in (0,float('nan'),float('inf'),1799):
            with self.assertRaises(ValueError):asyncio.run(g3_cost.run_session('unused',before={},revision='fixture',max_run_vnd=3500,duration_s=duration))
        for density in (0,True,float('nan'),float('inf')):
            with self.assertRaises(ValueError):g3_cost.historical_projection(turns_per_hour=density)

    def test_vad_observation_uses_actual_detection_clock_and_no_text(self):
        metrics=VoiceMetrics()
        with mock.patch('bench.soak_server.time.time',return_value=1000),mock.patch('bench.soak_server.time.monotonic_ns',return_value=1000000000):
            metrics.record(dict(type='user.speech_start',turn=3,barge_in=True,prev_state='speaking',
                                t_mono_ns=990000000,text='do-not-export'))
        self.assertEqual(metrics.speech_starts[0]['detected_server_ms'],999990)
        self.assertNotIn('text',metrics.speech_starts[0])
        for _ in range(110):metrics.record(dict(type='user.speech_start',t_mono_ns=None))
        self.assertEqual(len(metrics.speech_starts),100)
        self.assertIsNone(metrics.speech_starts[-1]['detected_server_ms'])


class VirtualSessionTests(unittest.TestCase):
    def simulate(self, *, fail=False, cap=3500, day_changed=False):
        import bench
        from types import SimpleNamespace
        from contextlib import asynccontextmanager
        import tempfile
        from pathlib import Path
        ticks=[0.0];gets=[];reports=[]
        balance=dict(day='2026-10-23',total_vnd=0)
        @asynccontextmanager
        async def page(report):
            reports.append(report);report['session_ids'].append('fixture');report['connections'].append({})
            yield object()
        async def case(connection,fixture,mode,report,**options):
            ticks[0]+=15
            if fail:raise TimeoutError('fixture')
            return dict(id=fixture['id'],session_id='fixture',turn=len(report['results'])+1,
                        case_started_ms=ticks[0]*1000,answer='fixture',sentences_total=1,seg_status=['played'])
        class Guard:
            def __init__(self,before,cap,snapshotter):
                self.current=before;self.cap=cap;self.calls=0;self.delta_vnd=0;self.snapshotter=snapshotter
            async def after_case(self,row):
                self.calls+=1;self.current=self.snapshotter();self.delta_vnd=self.current['vnd']
                return self.delta_vnd<self.cap
        def snapshot():gets.append(ticks[0]);return dict(vnd=len(gets)*.5,ledger=dict(day='2026-10-24' if day_changed else '2026-10-23'))
        async def sleeper(seconds):ticks[0]+=seconds
        fake=SimpleNamespace(preload_audio=lambda *a:{},spent=lambda:balance.copy(),ShopGuard=Guard,
            page_connection=page,CASES={cid:dict(id=cid) for cid in g3_cost.session_plan()['cycle']},
            P=SimpleNamespace(now_ms=lambda:1000+ticks[0]*1000),run_guidance_case=case,apply_cost_evidence=lambda r:None)
        with tempfile.TemporaryDirectory(dir=g3_cost.ROOT/'tests') as directory:
            # run_session dùng `from bench import live_selftest`: Python ưu tiên
            # thuộc tính package đã có sau collection, không tra sys.modules lại.
            # Patch đúng binding và tự khôi phục cả khi runner lỗi.
            with mock.patch.object(bench,'live_selftest',fake,create=True):
                result=asyncio.run(g3_cost.run_session(Path(directory)/'result.json',before=dict(vnd=0),
                    revision='fixture',max_run_vnd=cap,clock=lambda:ticks[0],sleeper=sleeper,shop_snapshotter=snapshot))
        return result,gets

    def test_preloaded_real_runner_is_not_used_or_replaced_after_simulation(self):
        import bench
        import importlib
        import sys
        live=importlib.import_module('bench.live_selftest')
        with mock.patch.object(bench,'live_selftest',live,create=True), \
             mock.patch.object(live,'preload_audio',side_effect=AssertionError('virtual_test_used_real_runner')):
            result,gets=self.simulate(cap=1)
            self.assertEqual(result['stopped'],'shop_guard');self.assertEqual(len(gets),2)
            self.assertIs(bench.live_selftest,live)
            self.assertIs(sys.modules['bench.live_selftest'],live)

    def test_30min_virtual_clock_one_connection_120_turns_shop_each_case(self):
        result,gets=self.simulate()
        self.assertEqual(result['active_s'],1800)
        self.assertEqual(len(result['connections']),1)
        self.assertEqual(len(result['results']),120);self.assertEqual(len(gets),120)
        self.assertEqual(result['financial_finalization'],'PENDING_POST_SHUTDOWN_SNAPSHOT_AND_DIFF')

    def test_failed_case_still_gets_shop_and_stops_without_retry(self):
        result,gets=self.simulate(fail=True)
        self.assertEqual(len(gets),1);self.assertEqual(len(result['results']),1)
        self.assertEqual(result['results'][0]['error'],'TimeoutError')
        self.assertEqual(result['stopped'],'TimeoutError')

    def test_usage_new_day_stops_even_when_cumulative_counter_increases(self):
        result,gets=self.simulate(day_changed=True)
        self.assertEqual(len(gets),1)
        self.assertEqual(result['stopped'],'shop_day_changed')

    def test_real_shop_cap_can_stop_even_when_fake_ledger_flat(self):
        result,gets=self.simulate(cap=1)
        self.assertEqual(len(gets),2);self.assertEqual(len(result['results']),2)
        self.assertEqual(result['stopped'],'shop_guard')

if __name__=='__main__':unittest.main()
