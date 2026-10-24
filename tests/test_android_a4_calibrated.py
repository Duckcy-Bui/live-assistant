"""Lead21:37: hiệu chỉnh số A06 giả, không ghi âm/phát tiếng/thiết bị/HTTP."""
import json
import contextlib
import io
import os
import tempfile
from pathlib import Path
import unittest
from bench import android_a4 as a4

FIX=Path(__file__).parent/'fixtures/android-a4'
def pack(value):return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()

class CalibratedTests(unittest.TestCase):
    def setUp(self):
        self.raw={p.stem:p.read_bytes() for p in FIX.glob('*.json')}
        self.rubric=a4.load_json(self.raw['rubric']);self.rubric.update(voice_id='fixture-vi-vn-1',audio_route='a06-speaker')
        self.raw['rubric']=pack(self.rubric)
        m=a4.load_json(self.raw['mapping']);m['rubric_sha256']=a4.digest(self.raw['rubric']);self.raw['mapping']=pack(m)
        v=a4.load_json(self.raw['review']);v.update(rubric_sha256=a4.digest(self.raw['rubric']),mapping_sha256=a4.digest(self.raw['mapping']));self.raw['review']=pack(v)
        self.cal=dict(schema_version=1,device_id=self.rubric['device_id'],android_apk_sha256=self.rubric['android_apk_sha256'],voice_id='fixture-vi-vn-1',audio_route='a06-speaker',owner_consented=True,clock_alignment_confirmed=True,callback_to_audio_ms=100,uncertainty_ms=10,measured_at='2026-10-24T21:00:00+07:00',samples=1,evidence_sha256='d'*64)
        self.timing=a4.load_json(self.raw['timing']);self.timing['mapping_sha256']=a4.digest(self.raw['mapping'])
        for row in self.timing['records']:row.update(method='calibrated_callback',uncertainty_ms=5,voice_id='fixture-vi-vn-1',audio_route='a06-speaker')
    def result(self,cal=True):
        raw=pack(self.cal) if cal else None
        self.timing['calibration_sha256']=a4.digest(raw) if cal else None
        content=a4.content(*(self.raw[k] for k in ('conversation','rubric','mapping','review')))
        return a4.latency_result(pack(self.timing),self.rubric,self.raw['mapping'],content,raw)
    def test_calibrated_is_estimated_and_uses_callback_not_uncertified_audio_value(self):
        r=self.result();self.assertEqual(r['status'],'PASS');self.assertEqual(r['estimated'],15)
        for row in r['rows']:
            self.assertEqual(row['method'],'calibrated_callback');self.assertEqual(row['measurement'],'ESTIMATED')
            self.assertEqual((row['latency_ms'],row['lower_bound_ms'],row['upper_bound_ms']),(1100,1085,1115))
    def test_upper_6000_pass_straddling_unassessed_lower_over_6000_fail(self):
        self.cal.update(callback_to_audio_ms=80,uncertainty_ms=10)
        for callback,expected in ((5900,'PASS'),(5901,'UNASSESSED'),(5941,'FAIL')):
            row=self.timing['records'][0];row.update(tts_on_start_ms=row['turn_final_ms']+callback,uncertainty_ms=10)
            self.assertEqual(self.result()['status'],expected)
        self.timing['records'][0]['tts_on_start_ms']=self.timing['records'][0]['turn_final_ms']+5940
        self.assertEqual(self.result()['status'],'UNASSESSED') # lower ==6000, không suy >6000
    def test_same_device_apk_voice_route_mandatory(self):
        for field in ('device_id','android_apk_sha256','voice_id','audio_route'):
            before=self.cal[field];self.cal[field]='other'
            r=self.result();self.assertEqual(r['status'],'UNASSESSED');self.assertIn(field,r['rows'][0]['reason'])
            self.cal[field]=before
    def test_turn_voice_route_mismatch_or_missing_is_unassessed(self):
        row=self.timing['records'][0]
        for key in ('voice_id','audio_route'):
            saved=row.pop(key)
            self.assertEqual(self.result()['rows'][0]['reason'],'turn_voice_or_route_changed')
            row[key]='other'
            self.assertEqual(self.result()['status'],'UNASSESSED')
            row[key]=saved

    def test_missing_consent_alignment_uncertainty_cannot_pass(self):
        cases=[('owner_consented',False),('clock_alignment_confirmed',False),('uncertainty_ms',None),('uncertainty_ms',-1),('uncertainty_ms',True),('samples',0),('evidence_sha256',None),('measured_at','not-time')]
        for field,value in cases:
            before=self.cal[field];self.cal[field]=value
            self.assertEqual(self.result()['status'],'UNASSESSED');self.cal[field]=before
        self.assertEqual(self.result(cal=False)['status'],'UNASSESSED')
        self.timing['records'][0]['tts_on_start_ms']=None
        self.assertEqual(self.result()['rows'][0]['reason'],'missing_callback')
    def test_calibration_sha_not_just_numeric_value_must_match(self):
        good=pack(self.cal);self.timing['calibration_sha256']=a4.digest(good)
        changed=good+b' '
        content=a4.content(*(self.raw[k] for k in ('conversation','rubric','mapping','review')))
        r=a4.latency_result(pack(self.timing),self.rubric,self.raw['mapping'],content,changed)
        self.assertEqual(r['status'],'UNASSESSED');self.assertEqual(r['rows'][0]['reason'],'calibration_sha_changed')
    def test_unknown_audio_or_text_fields_rejected(self):
        self.cal['audio_base64']='OWNER_FIXTURE_NOT_AUDIO'
        with self.assertRaisesRegex(ValueError,'invalid_calibration_fields'):self.result()
    def test_physical_audio_preferred_even_if_unused_calibration_is_wrong(self):
        physical=dict(first_audible_ms=12000,uncertainty_ms=0,evidence_sha256='e'*64,clock='a06_monotonic',clock_alignment_confirmed=True,useful_first_sentence_confirmed=True)
        self.timing['records'][0]['physical_audio']=physical
        self.cal['voice_id']='wrong'
        r=self.result();row=r['rows'][0]
        self.assertEqual(row['status'],'PASS');self.assertEqual(row['method'],'physical_audio');self.assertEqual(row['measurement'],'MEASURED');self.assertEqual(row['latency_ms'],2000)
        self.assertEqual(r['status'],'UNASSESSED') # còn14ca không khớp hiệu chỉnh
    def test_signed_correction_and_extreme_arithmetic_are_not_zeroed(self):
        self.cal['callback_to_audio_ms']=-100
        self.assertEqual(self.result()['rows'][0]['latency_ms'],900)
        self.cal['callback_to_audio_ms']=-2000
        self.assertEqual(self.result()['status'],'UNASSESSED')
        self.cal['callback_to_audio_ms']=1e308;self.cal['uncertainty_ms']=1e308
        r=self.result();self.assertEqual(r['status'],'UNASSESSED');self.assertNotIn('Infinity',json.dumps(r,allow_nan=False))

    def test_cli_calibration_is_private_pinned_and_estimated(self):
        module=Path(os.environ.get('QA_A4_RECONCILE_MODULE',a4.ROOT/'android/tools/a3_doi_soat.py'))
        if not module.exists():self.skipTest('Chờ dependency A4 compare của brain')
        reconciler,_=a4.load_reconciler(module)
        import inspect
        if 'expected_cap_vnd' not in inspect.signature(reconciler.compare).parameters:
            self.skipTest('Bản compare A3 chưa có tham số A4')
        self.raw['calibration']=pack(self.cal)
        self.timing['calibration_sha256']=a4.digest(self.raw['calibration'])
        self.raw['timing']=pack(self.timing)
        with tempfile.TemporaryDirectory(dir=FIX.parent,prefix='a4-cal-unit-') as folder:
            args=[]
            for key,value in self.raw.items():
                path=Path(folder)/(key+'.json');path.write_bytes(value);path.chmod(0o600)
                args+=['--'+key,str(path)]
            output=Path(folder)/'result.json'
            args+=['--reconcile-module',str(module),'--out',str(output)]
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(a4.main(args),0)
            report=json.loads(output.read_text())
            self.assertEqual(output.stat().st_mode&0o777,0o600)
            self.assertEqual(report['input_sha256']['calibration'],a4.digest(self.raw['calibration']))
            self.assertEqual(report['latency']['estimated'],15)
            self.assertEqual(report['latency']['status'],'PASS')
            self.assertEqual(report['full_a4_acceptance'],'UNASSESSED')

if __name__=='__main__':unittest.main()
