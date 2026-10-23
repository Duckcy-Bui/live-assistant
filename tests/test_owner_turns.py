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

if __name__=='__main__':unittest.main()
