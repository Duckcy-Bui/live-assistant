"""QA kiểm metadata thuần; không gọi model/transport."""
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(os.environ['QA_T568_ROOT']).resolve();sys.path.insert(0,str(ROOT))
from server.brain.stt_metadata import stt_metadata,SttMeasurements,FIELDS
class MetadataReview(unittest.TestCase):
    def test_whitelist_and_zero_false(self):
        m=stt_metadata(dict(stt_source='early',stt_wait_ms=0,stt_early_busy_at_commit=False,voice_after_pause_ms=0,text='PRIVATE_FIXTURE',audio=b'private'))
        self.assertEqual(set(m),set(FIELDS));self.assertEqual(m['stt_wait_ms'],0);self.assertIs(m['stt_early_busy_at_commit'],False)
        self.assertNotIn('PRIVATE_FIXTURE',str(m))
    def test_late_origin_and_conflict(self):
        a=dict(session_id='A',arm='A',pair=1,case_id='G01');b=dict(session_id='B',arm='B',pair=1,case_id='G01')
        m=SttMeasurements();m.observe(dict(type='user.utterance',turn=1,stt_source='full'),a)
        m.observe(dict(type='user.utterance',turn=1,stt_source='early'),b)
        m.observe(dict(type='user.utterance_rejected',turn=1,stt_source='early_short_tail',text='PRIVATE_FIXTURE'),a)
        report={'results':[dict(session_id='A',turn=1,stt='transcript fixture'),dict(session_id='B',turn=1)]}
        m.update_report(report)
        self.assertEqual([r['stt_metadata_status'] for r in report['results']],['conflict','matched'])
        self.assertEqual(report['results'][0]['stt'],'transcript fixture');self.assertNotIn('PRIVATE_FIXTURE',str(report))
    def test_invalid_scalars(self):
        for v in (True,-1,'0',float('nan'),float('inf')):
            with self.subTest(value=repr(v)):self.assertIsNone(stt_metadata({'stt_wait_ms':v})['stt_wait_ms'])
    def test_oversized_integer_is_invalid_not_exception(self):
        self.assertIsNone(stt_metadata({'stt_wait_ms':10**400})['stt_wait_ms'])
if __name__=='__main__':unittest.main()
