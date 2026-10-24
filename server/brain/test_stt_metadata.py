"""Metadata fixture, không nạp model/GPU hoặc dùng đồng hồ để đo STT."""
import unittest
from .stt_metadata import FIELDS, stt_metadata, SttMeasurements


class MetadataTests(unittest.TestCase):
    def test_exact_whitelist_preserves_zero_false_and_missing(self):
        event=dict(stt_source='early',stt_wait_ms=0,stt_early_busy_at_commit=False,
                   voice_after_pause_ms=0,text='không xuất',audio=b'fixture-private')
        self.assertEqual(stt_metadata(event),{k:event[k] for k in FIELDS})
        self.assertEqual(stt_metadata({}),dict.fromkeys(FIELDS))
        for source in ('given','full','early','early_short_tail'):
            self.assertEqual(stt_metadata({'stt_source':source})['stt_source'],source)

    def test_invalid_fields_are_null_never_guessed_or_logged(self):
        for value in (True,-1,float('nan'),float('inf'),'12',{},10**400):
            with self.subTest(value=value):
                self.assertIsNone(stt_metadata({'stt_wait_ms':value})['stt_wait_ms'])
        for value in (True,-1,1.5,'12'):
            self.assertIsNone(stt_metadata({'voice_after_pause_ms':value})['voice_after_pause_ms'])
        for value in (0,1,'false',None):
            self.assertIsNone(stt_metadata({'stt_early_busy_at_commit':value})['stt_early_busy_at_commit'])
        for value in ('private transcript',{},[],0):
            self.assertIsNone(stt_metadata({'stt_source':value})['stt_source'])

    def test_match_by_session_turn_with_rejected_prelude_and_missing_text(self):
        rows=SttMeasurements();origin=dict(pair=1,arm='A',case_id='D02',session_id='a')
        rows.observe(dict(type='user.utterance_partial',turn=1,stt_source='full'),origin)
        self.assertEqual(rows.rows,[])
        rows.observe(dict(type='user.utterance',turn=1,stt_source='early',stt_wait_ms=25,
            stt_early_busy_at_commit=True,voice_after_pause_ms=0,text='secret'),origin)
        rows.observe(dict(type='user.utterance_rejected',turn=2,stt_source='full'),origin)
        origin.update(arm='B',session_id='b')
        report=dict(results=[dict(session_id='a',turn=1,stt='fixture transcript'),dict(session_id='b',turn=1)],
                    prelude_results=[dict(session_id='a',turn=2)],warmup_results=[dict(session_id='a',turn=3)])
        rows.update_report(report)
        self.assertEqual(report['results'][0]['stt_metadata']['stt_wait_ms'],25)
        self.assertEqual(report['results'][0]['stt'],'fixture transcript')
        self.assertEqual(report['results'][1]['stt_metadata'],dict.fromkeys(FIELDS))
        self.assertEqual(report['warmup_results'][0]['stt_metadata_status'],'missing')
        self.assertEqual(report['prelude_results'][0]['stt_metadata']['stt_source'],'full')
        self.assertEqual(rows.rows[0]['arm'],'A')
        self.assertNotIn('secret',str(report))

    def test_conflict_or_no_identity_does_not_pick_latest(self):
        rows=SttMeasurements();origin=dict(session_id='s',arm='A')
        for source in ('early','full'):
            rows.observe(dict(type='user.utterance',turn=1,stt_source=source),origin)
        rows.observe(dict(type='user.utterance',turn=True,stt_source='early'),origin)
        self.assertEqual(len(rows.rows),2)
        report=dict(results=[dict(session_id='s',turn=1),dict(turn=1)])
        rows.update_report(report)
        self.assertEqual([r['stt_metadata_status'] for r in report['results']],['conflict','missing'])
        self.assertTrue(all(r['stt_metadata']==dict.fromkeys(FIELDS) for r in report['results']))
