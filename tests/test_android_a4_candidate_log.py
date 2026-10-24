"""Log số do JVM giả của ứng viên997188a tạo; kiểm mapping sang JSON, không logcat reader thật."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from bench import android_a4 as a4

HERE=Path(__file__).parent/'fixtures/a4-candidate-review'
BASE=Path(__file__).parent/'fixtures/android-a4'
def pack(doc):return (json.dumps(doc,ensure_ascii=False,indent=2)+'\n').encode()
def fields(line):
    # Chỉ adapter fixture kiểm tên trường, không thêm giao diện nhận logcat vào CLI sản phẩm.
    kind,*tokens=line.split();out={}
    for token in tokens:
        key,value=token.split('=',1)
        if key in out:raise ValueError('duplicate_field')
        out[key]=value
    return kind,out

class CandidateLogTests(unittest.TestCase):
    def setUp(self):
        self.raw={p.stem:p.read_bytes() for p in BASE.glob('*.json')}
        self.rubric=a4.load_json(self.raw['rubric'])
        self.rubric.update(voice_id='fixture-voice',audio_route='a06-speaker')
        self.judged=a4.content(*(self.raw[k] for k in ('conversation','rubric','mapping','review')))
    def latency(self,moc):
        timing=a4.load_json(self.raw['timing']);row=timing['records'][0]
        row.update(turn_final_ms=int(moc['chot_ms']),tts_on_start_ms=None if moc['am_dau_cb_ms']=='-' else int(moc['am_dau_cb_ms']),
                   method='calibrated_callback',voice_id='fixture-voice',audio_route='a06-speaker',uncertainty_ms=5)
        timing['records']=[row]
        cal=dict(schema_version=1,device_id=self.rubric['device_id'],android_apk_sha256=self.rubric['android_apk_sha256'],
                 voice_id='fixture-voice',audio_route='a06-speaker',owner_consented=True,clock_alignment_confirmed=True,
                 callback_to_audio_ms=100,uncertainty_ms=10,measured_at='2026-10-24T22:00:00+07:00',samples=1,
                 evidence_sha256=a4.digest((HERE/'qa-a4-timing.txt').read_bytes()))
        raw=pack(cal);timing['calibration_sha256']=a4.digest(raw)
        return a4.latency_result(pack(timing),self.rubric,self.raw['mapping'],self.judged,raw)['rows'][0]
    def test_real_formatter_moc_fields_map_to_estimated_callback_not_physical(self):
        lines=(HERE/'qa-a4-timing.txt').read_text().splitlines();kind,m=fields(lines[0])
        self.assertEqual(kind,'moc');self.assertEqual(set(m),{'luot','mau','ly_do','chot_ms','tuong_chot_ms','chu_nhan_cuoi_ms','chu_dau_ms','doan_dau_ms','am_dau_cb_ms','ket_ms'})
        row=self.latency(m)
        self.assertEqual((row['status'],row['measurement']),('PASS','ESTIMATED'))
        self.assertEqual((row['latency_ms'],row['lower_bound_ms'],row['upper_bound_ms']),(250,235,265))
        _,listen=fields(lines[1]);self.assertEqual(listen['luot'],m['luot'])
        self.assertGreaterEqual(int(listen['mono_ms']),int(m['ket_ms']))
    def test_word_commit_time_not_stale_and_missing_audio_never_zero(self):
        # Hai bối cảnh JVM riêng: Xong/Doan. Cùng số lượt không có nghĩa cùng SID.
        lines=(HERE/'qa-a4-word.txt').read_text().splitlines();self.assertEqual(len(lines),4)
        for line in lines:
            _,m=fields(line)
            if m['luot']=='1':self.assertEqual(m['chu_nhan_cuoi_ms'],m['chot_ms'])
            else:self.assertEqual(m['chu_nhan_cuoi_ms'],'-')
            row=self.latency(m);self.assertEqual(row['status'],'UNASSESSED')
            self.assertEqual(row['reason'],'missing_callback');self.assertIsNone(row['latency_ms'])
    def test_actual_frame_body_formatter_maps_all_15_assets_and_57ms_gate(self):
        rows=a4.load_json(self.raw['mapping'])['items'];lines=(HERE/'qa-a4-frames.txt').read_text().splitlines()
        self.assertEqual(len(lines),15)
        for original,line in zip(rows,lines):
            kind,m=fields(line);self.assertEqual(kind,'khung');self.assertEqual(m['ca'],original['case_id'])
            self.assertEqual(int(m['luot']),original['turn']);self.assertEqual(m['co_anh'],'true')
            binding=deepcopy(original)
            binding['frame_evidence']=dict(session_id=binding['session_id'],turn=binding['turn'],attempt_id=binding['attempt_id'],
                seq=int(m['seq']),request_id=m['yeu_cau'],khung_sau_doi_anh_ms=int(m['khung_sau_doi_anh_ms']),
                gan_nhat=m['gan_nhat'],hoa=int(m['hoa']),gap=float(m['gap']),khop_anh=float(m['khop_anh']))
            self.assertEqual(m['yeu_cau'],f"{binding['session_id']}-{binding['turn']}")
            result=a4.frame_gate(binding,binding['case_id'])
            self.assertEqual(result['status'],'PASS');self.assertEqual(result['khung_sau_doi_anh_ms'],57)

if __name__=='__main__':unittest.main()
