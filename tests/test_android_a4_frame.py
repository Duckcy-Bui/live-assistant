"""Cổng A4 lead22:23: chỉ fixture số/ảnh team, không đọc log hoặc dùng A06."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from bench import android_a4 as a4

FIX=Path(__file__).parent/'fixtures/android-a4'
def pack(doc):return (json.dumps(doc,ensure_ascii=False,indent=2)+'\n').encode()

class FrameGateTests(unittest.TestCase):
    def setUp(self):
        self.raw={p.stem:p.read_bytes() for p in FIX.glob('*.json')}
        self.mapping=a4.load_json(self.raw['mapping'])
        self.binding=deepcopy(self.mapping['items'][0])
    def gate(self):return a4.frame_gate(self.binding,'A4-G01')
    def test_static_frame_0_57_241ms_no_300_floor(self):
        for delay in (0,57,241,299,300):
            self.binding['frame_evidence']['khung_sau_doi_anh_ms']=delay
            self.assertEqual(self.gate()['status'],'PASS')
    def test_boundaries_gap_and_match_are_inclusive(self):
        e=self.binding['frame_evidence'];e.update(gap=0.00010,khop_anh=0.99990)
        self.assertEqual(self.gate()['status'],'PASS')
        e['gap']=0.00009999;self.assertEqual(self.gate()['reason'],'frame_gap_too_small')
        e.update(gap=0.00010,khop_anh=0.99989999)
        self.assertEqual(self.gate()['reason'],'frame_match_too_low')
    def test_old_negative_frame_cannot_pass_even_perfect_pixel(self):
        self.binding['frame_evidence']['khung_sau_doi_anh_ms']=-1
        self.assertEqual(self.gate()['reason'],'frame_not_after_draw')
    def test_wrong_image_or_tie_cannot_pass(self):
        e=self.binding['frame_evidence'];e['gan_nhat']='general-05'
        self.assertEqual(self.gate()['reason'],'wrong_nearest_image')
        e['gan_nhat']='general-01'
        for value in (1,None,False):
            e['hoa']=value;self.assertEqual(self.gate()['reason'],'nearest_not_unique')
    def test_absent_evidence_or_identity_is_unassessed(self):
        e=self.binding.pop('frame_evidence');self.assertEqual(self.gate()['status'],'UNASSESSED')
        self.binding['frame_evidence']=e
        for field in tuple(e):
            value=e.pop(field)
            self.assertEqual(self.gate()['status'],'UNASSESSED',field);e[field]=value
        for field,value in (('session_id','other'),('turn',2),('attempt_id','other'),('seq',False),('seq',0),('request_id','')):
            old=e[field];e[field]=value;self.assertEqual(self.gate()['status'],'UNASSESSED',field);e[field]=old
    def test_bad_numbers_cannot_pass(self):
        e=self.binding['frame_evidence']
        for field in ('gap','khop_anh','khung_sau_doi_anh_ms'):
            for value in (None,True,'1',float('nan'),float('inf'),-1):
                old=e[field];e[field]=value;self.assertEqual(self.gate()['status'],'UNASSESSED',(field,value));e[field]=old
        for field in ('gap','khop_anh'):
            old=e[field];e[field]=1.0001;self.assertEqual(self.gate()['status'],'UNASSESSED');e[field]=old
    def test_every_case_uses_expected_asset_and_black_requires_pixel_gate(self):
        for binding in self.mapping['items']:
            self.assertEqual(a4.frame_gate(binding,binding['case_id'])['status'],'PASS')
        row=deepcopy(self.mapping['items'][13]);row['frame_evidence']['gan_nhat']='general-01'
        self.assertEqual(a4.frame_gate(row,'A4-L04')['status'],'UNASSESSED')
    def test_missing_g03_g04_g10_not_auto_failed_or_passed(self):
        for i in (2,3,9):self.mapping['items'][i].pop('frame_evidence')
        raw=pack(self.mapping);review=a4.load_json(self.raw['review']);review['mapping_sha256']=a4.digest(raw)
        result=a4.content(self.raw['conversation'],self.raw['rubric'],raw,pack(review))
        self.assertEqual(result['guidance']['status'],'INSUFFICIENT')
        for i in (2,3,9):
            row=result['records'][i];self.assertEqual(row['status'],'INSUFFICIENT')
            self.assertIn('frame_setup_unassessed',row['issues'])
            self.assertEqual(row['frame_gate']['status'],'UNASSESSED')
        self.assertEqual(result['guidance']['failed'],0)

if __name__=='__main__':unittest.main()
