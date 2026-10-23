"""T5.50: chỉ hàm thuần/file tự tạo, không app/model/cổng/API."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from bench.owner_turns import collect, template, write_private, ROOT

FIXTURE=ROOT/'tests/fixtures/telemetry/t5.50-turns.jsonl'
MAP=[dict(owner_id='R1-A',session_id='fixture-new',turn=1,confirmed=True)]

def raw(*events): return b''.join((json.dumps(e)+'\n').encode() for e in events)

class OwnerTurnsTests(unittest.TestCase):
    def test_template_has_30_unique_cards_no_invented_measurements(self):
        rows=template()
        self.assertEqual(len(rows),30)
        self.assertEqual(rows[0]['owner_id'],'R1-A');self.assertEqual(rows[-1]['owner_id'],'R3-J')
        self.assertTrue(all(r['status']=='UNRUN' and r['total_vnd'] is None for r in rows))

    def test_late_cost_upserts_not_summed_and_other_session_turn1_separate(self):
        report=collect(FIXTURE.read_bytes(),MAP);r=report['rows'][0]
        self.assertEqual(r['status'],'OBSERVED');self.assertEqual(r['total_vnd'],7)
        self.assertEqual(r['discarded_vnd'],1)  # không cộng thêm thành8
        self.assertEqual(r['client_stopped_ms'],1350)
        self.assertEqual(r['final_to_playback_ms'],250)
        self.assertEqual(r['model'],'claude-haiku-5-5');self.assertFalse(r['unknown'])
        self.assertEqual(len(report['unmapped_turns']),1)
        self.assertEqual(report['unmapped_turns'][0]['session_id'],'fixture-other')
        self.assertEqual(report['unmapped_turns'][0]['playback_start_ms'],None)

    def test_no_automatic_sequential_mapping(self):
        report=collect(FIXTURE.read_bytes())
        self.assertEqual(len(report['unmapped_turns']),2)
        self.assertTrue(all(r['status']=='UNRUN' for r in report['rows']))

    def test_duplicate_cost_does_not_inflate(self):
        data=FIXTURE.read_bytes();data+=data.splitlines(keepends=True)[3]
        self.assertEqual(collect(data,MAP)['rows'][0]['total_vnd'],7)

    def test_unconfirmed_or_duplicate_mapping_rejected(self):
        for mapping in ([dict(MAP[0],confirmed=False)],MAP*2,
                        MAP+[dict(MAP[0],owner_id='R1-B')],
                        [dict(MAP[0],owner_id='not-card')]):
            with self.subTest(mapping=mapping),self.assertRaises(ValueError):collect(b'',mapping)

    def test_partial_line_waits_and_corrupt_complete_line_is_flagged(self):
        data=FIXTURE.read_bytes()+b'{bad}\n{"v":1'
        r=collect(data,MAP)
        self.assertEqual([d['reason'] for d in r['diagnostics']],['invalid_json','pending_partial_line'])
        self.assertEqual(r['rows'][0]['total_vnd'],7)

    def test_missing_nonfinite_fields_are_null_not_zero(self):
        event=dict(v=1,at_ms=1200,session_id='fixture-new',turn=1,type='assistant_done',
                   timing=dict(turn_final_ms=1000,playback_start_ms=float('nan')),
                   turn_timing=dict(output_latency_ms=float('inf')))
        row=collect(raw(event),MAP)['rows'][0]
        self.assertIsNone(row['playback_start_ms']);self.assertIsNone(row['total_vnd'])
        self.assertIsNone(row['final_to_playback_ms'])

    def test_cost_turn_mismatch_cannot_update_another_turn(self):
        event=dict(v=1,at_ms=1200,session_id='fixture-new',turn=1,type='cost',cost=dict(last=dict(turn=2,total_vnd=99)))
        r=collect(raw(event),MAP)
        self.assertIsNone(r['rows'][0]['total_vnd'])
        self.assertEqual(r['diagnostics'][0]['reason'],'cost_turn_mismatch')

    def test_private_fields_never_exported(self):
        event=dict(v=1,at_ms=1200,session_id='fixture-new',turn=1,type='assistant_done',
                   text='private-utterance',timing=dict(text='private-utterance',turn_final_ms=1000))
        self.assertNotIn('private-utterance',json.dumps(collect(raw(event),MAP)))

    def test_output_private_and_exclusive(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as directory:
            out=Path(directory)/'result.json';write_private(out,collect(b''))
            self.assertEqual(out.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):write_private(out,{})
            link=Path(directory)/'link.json';link.symlink_to(out)
            with self.assertRaises(FileExistsError):write_private(link,{})


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.cal=json.loads((ROOT/'tests/fixtures/telemetry/t5.50-calibration.json').read_text())
        self.binding=dict(MAP[0],device_id='fixture-speaker-mic',calibration_confirmed=True,clock_sync_uncertainty_ms=2)

    def test_stt_llm_milestones_and_measured_roundtrip_separate_from_output(self):
        row=collect(FIXTURE.read_bytes(),[self.binding],self.cal)['rows'][0]
        self.assertEqual((row['stt_done_ms'],row['llm_first_text_ms']),(1050,1100))
        self.assertEqual(row['device_roundtrip_ms'],120);self.assertEqual(row['output_latency_ms'],30)
        self.assertEqual(row['perceived_latency_ms'],370)  # 250+120, không cộng output thêm30
        self.assertEqual(row['latency_from_speech_end_ms'],570)
        self.assertEqual(row['latency']['measurement'],'measured_device_roundtrip')
        self.assertTrue(row['latency']['eligible_for_measured_check'])
        self.assertEqual(row['latency']['acceptance'],'unassessed')

    def test_wrong_device_mock_unconfirmed_processing_unknown_never_apply_click(self):
        for mutate_binding,mutate_cal in (
            (lambda b:b.update(device_id='different'),lambda c:None),
            (lambda b:b.update(calibration_confirmed=False),lambda c:None),
            (lambda b:None,lambda c:c.update(mode='mock')),
            (lambda b:None,lambda c:c.update(conditions_match_session=None)),
            (lambda b:None,lambda c:c.update(conditions_match_session=False)),
            (lambda b:None,lambda c:c.update(device_roundtrip_ms=float('nan'))),
            (lambda b:None,lambda c:c.update(status='unavailable'))):
            from copy import deepcopy
            binding=deepcopy(self.binding);cal=deepcopy(self.cal);mutate_binding(binding);mutate_cal(cal)
            with self.subTest(binding=binding,cal=cal):
                row=collect(FIXTURE.read_bytes(),[binding],cal)['rows'][0]
                self.assertIsNone(row['device_roundtrip_ms']);self.assertIsNone(row['perceived_latency_ms'])
                self.assertFalse(row['latency']['eligible_for_measured_check'])
                self.assertIsNotNone(row['calibration_issue'])

    def test_without_click_browser_pair_is_estimated_and_base_latency_is_not_input(self):
        binding=dict(self.binding,input_latency_ms=15,browser_latency_source='fixture-hello-audio-in')
        row=collect(FIXTURE.read_bytes(),[binding])['rows'][0]
        self.assertIsNone(row['device_roundtrip_ms']);self.assertEqual(row['perceived_latency_ms'],295)
        self.assertEqual(row['latency']['measurement'],'estimated_browser_latencies')
        self.assertFalse(row['latency']['eligible_for_measured_check'])
        binding.pop('input_latency_ms');binding['base_latency_ms']=10
        row=collect(FIXTURE.read_bytes(),[binding])['rows'][0]
        self.assertIsNone(row['perceived_latency_ms'])
        self.assertEqual(row['latency']['measurement'],'unavailable')

    def test_bad_calibration_can_fall_back_to_explicit_browser_pair(self):
        binding=dict(self.binding,input_latency_ms=15,browser_latency_source='fixture-hello')
        self.cal['conditions_match_session']=False
        row=collect(FIXTURE.read_bytes(),[binding],self.cal)['rows'][0]
        self.assertEqual(row['perceived_latency_ms'],295)
        self.assertEqual(row['latency']['measurement'],'estimated_browser_latencies')
        self.assertIsNone(row['device_roundtrip_ms'])

    def test_missing_clock_bound_measured_value_reported_but_not_eligible(self):
        self.binding.pop('clock_sync_uncertainty_ms')
        row=collect(FIXTURE.read_bytes(),[self.binding],self.cal)['rows'][0]
        self.assertEqual(row['perceived_latency_ms'],370)
        self.assertFalse(row['latency']['eligible_for_measured_check'])
        self.assertIn('unknown_clock_sync_uncertainty',row['latency']['reasons'])
        self.binding['clock_sync_uncertainty_ms']=float('nan')
        row=collect(FIXTURE.read_bytes(),[self.binding],self.cal)['rows'][0]
        self.assertIsNone(row['clock_sync_uncertainty_ms'])
        json.dumps(row,allow_nan=False)

    def test_timing_arrives_late_without_overwriting_known_milestones_with_null(self):
        data=FIXTURE.read_bytes()+raw(dict(v=1,at_ms=1500,session_id='fixture-new',turn=1,type='cost',
            cost=dict(last=dict(turn=1,total_vnd=7)),turn_timing=dict(stt_done_ms=1060,llm_first_text_ms=None)))
        row=collect(data,MAP)['rows'][0]
        self.assertEqual(row['stt_done_ms'],1060);self.assertEqual(row['llm_first_text_ms'],1100)

    def test_session_allowlist_excludes_old_fake_records_and_separates_mapping(self):
        fake=dict(v=1,type='assistant_done',at_ms=900,session_id='fake-test-old',turn=1,model='fake')
        result=collect(raw(fake)+FIXTURE.read_bytes(),MAP,allowed_sessions=['fixture-new'])
        self.assertEqual(result['filtered_session_lines'],3)
        self.assertEqual(result['unmapped_turns'],[])
        self.assertEqual(result['rows'][0]['model'],'claude-haiku-5-5')
        self.assertNotIn('fake-test-old',json.dumps(result))
        with self.assertRaises(ValueError):collect(FIXTURE.read_bytes(),MAP,allowed_sessions=['different'])

    def test_malformed_session_identity_or_allowlist_is_not_a_crash_or_extra_turn(self):
        bad=dict(v=1,type='assistant_done',at_ms=1200,session_id=['bad'],turn=1,model='fake')
        report=collect(raw(bad),allowed_sessions=['fixture-new'])
        self.assertEqual(report['unmapped_turns'],[])
        self.assertEqual(report['diagnostics'][0]['reason'],'invalid_identity_or_time')
        for allowed in ('fixture-new',[],[['bad']]):
            with self.assertRaises(ValueError):collect(b'',allowed_sessions=allowed)

    def test_cli_requires_session_for_real_file_and_can_pin_calibration(self):
        import contextlib,io,sys
        from unittest import mock
        from bench.owner_turns import main
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as directory:
            mapping=Path(directory)/'mapping.json';mapping.write_text(json.dumps([self.binding]))
            output=Path(directory)/'snapshot.json'
            argv=['owner_turns','--input',str(FIXTURE),'--mapping',str(mapping),'--out',str(output)]
            with mock.patch.object(sys,'argv',argv),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):main()
            argv+=['--session-id','fixture-new','--calibration',str(ROOT/'tests/fixtures/telemetry/t5.50-calibration.json')]
            with mock.patch.object(sys,'argv',argv):main()
            result=json.loads(output.read_text())
            self.assertEqual(result['schema_version'],2)
            self.assertEqual(len(result['calibration_source_sha256']),64)
            self.assertEqual(result['rows'][0]['perceived_latency_ms'],370)

if __name__=='__main__':unittest.main()
