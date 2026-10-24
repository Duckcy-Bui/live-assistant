"""A4 offline: phiếu chấm nghĩa + WER cáp + độ trễ có chứng cứ + đối soát ledger; không adb/HTTP."""
from __future__ import annotations

import argparse
from decimal import Decimal
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re

from bench.owner_content import private_read, private_write, load_json, parse_conversation
from server.voice.wer import load_tsv, normalize, score

ROOT = Path(__file__).resolve().parents[1]
CASES = tuple(f'A4-G{i:02}' for i in range(1, 11)) + tuple(f'A4-L{i:02}' for i in range(1, 6))
SHA = re.compile('[0-9a-f]{64}')


FRAME_IMAGES = dict(zip(CASES, (
    'general-01', 'general-05', 'docs-01', 'docs-02', 'docs-05',
    'nest-02', 'nest-01', 'code-03', 'code-02', 'docs-04',
    'general-01', 'limit-obscured-number', 'limit-occluded-button',
    'limit-black', 'limit-tiny-text',
)))
FRAME_RULE = dict(min_after_draw_ms=0, min_gap='0.00010', min_match='0.99990')


def frame_gate(binding, case_id):
    """Lead22:23: pixel thay sàn300ms; không suy nguồn từ tên asset hoặc tuổi khung."""
    result = dict(status='UNASSESSED', reason='missing_frame_evidence', expected_image=FRAME_IMAGES[case_id])
    evidence = binding.get('frame_evidence')
    if not isinstance(evidence, dict):return result
    # Cùng snapshot đã gắn đúng request/lượt bởi người vận hành (setup_confirmed).
    if type(evidence.get('seq')) is not int or evidence['seq'] <= 0 or \
       not isinstance(evidence.get('request_id'), str) or not evidence['request_id'].strip():
        result['reason']='missing_frame_identity';return result
    if any(evidence.get(k) != binding.get(k) for k in ('session_id','turn','attempt_id')) or \
       type(evidence.get('turn')) is not int:
        result['reason']='frame_identity_changed';return result
    after=evidence.get('khung_sau_doi_anh_ms')
    if not number(after):result['reason']='frame_not_after_draw';return result
    if evidence.get('gan_nhat') != FRAME_IMAGES[case_id]:
        result['reason']='wrong_nearest_image';return result
    if type(evidence.get('hoa')) is not int or evidence['hoa'] != 0:
        result['reason']='nearest_not_unique';return result
    gap=evidence.get('gap');match=evidence.get('khop_anh')
    if not number(gap) or not number(match) or gap > 1 or match > 1:
        result['reason']='invalid_frame_scores';return result
    if Decimal(str(gap)) < Decimal(FRAME_RULE['min_gap']):
        result['reason']='frame_gap_too_small';return result
    if Decimal(str(match)) < Decimal(FRAME_RULE['min_match']):
        result['reason']='frame_match_too_low';return result
    result.update(status='PASS',reason=None,seq=evidence['seq'],request_id=evidence['request_id'],
                  khung_sau_doi_anh_ms=after,gan_nhat=evidence['gan_nhat'],hoa=0,gap=gap,khop_anh=match)
    return result


def need(ok, code):
    if not ok:
        raise ValueError(code)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def number(x):
    return type(x) is int and 0 <= x <= 10**18 or type(x) is float and math.isfinite(x) and x >= 0


def version(doc):
    need(isinstance(doc, dict) and type(doc.get('schema_version')) is int and doc['schema_version'] == 1,
         'invalid_schema')


def identity(row):
    need(isinstance(row, dict) and isinstance(row.get('session_id'), str) and row['session_id'] and
         type(row.get('turn')) is int and row['turn'] > 0, 'invalid_turn_identity')
    return row['session_id'], row['turn']


def validate_rubric(doc):
    version(doc)
    for name in ('run_id', 'device_id', 'android_revision', 'pc_revision'):
        need(isinstance(doc.get(name), str) and doc[name].strip(), 'missing_' + name)
    for name in ('android_apk_sha256', 'pc_config_sha256', 'wer_reference_sha256'):
        need(isinstance(doc.get(name), str) and SHA.fullmatch(doc[name]), 'missing_' + name)
    need(type(doc.get('cost_max_requests')) is int and doc['cost_max_requests'] >= 15, 'invalid_request_plan')
    cases = doc.get('cases')
    need(isinstance(cases, list) and len(cases) == 15, 'rubric_requires_15_cases')
    by_id = {}
    for item in cases:
        need(isinstance(item, dict) and item.get('id') in CASES and item['id'] not in by_id,
             'invalid_or_duplicate_case')
        need(item.get('profile') == 'chung', 'a4_profile_requires_chung')
        need(all(isinstance(item.get(k), str) and item[k].strip() for k in ('expected', 'setup')),
             'rubric_requires_answer_and_setup')
        by_id[item['id']] = item
    return by_id


def content(conversation, rubric_raw, mapping_raw, review_raw=None):
    rubric = load_json(rubric_raw); validate_rubric(rubric)
    mapping = load_json(mapping_raw); version(mapping)
    pins = {'conversation_sha256': digest(conversation), 'rubric_sha256': digest(rubric_raw),
            'mapping_sha256': digest(mapping_raw)}
    need(all(mapping.get(k) == pins[k] for k in ('conversation_sha256', 'rubric_sha256')),
         'mapping_source_changed')
    need(isinstance(mapping.get('items'), list), 'invalid_mapping')
    exchanges, fmt = parse_conversation(conversation)
    need(fmt == 'json', 'requires_json_transcript_with_identity')
    source = {identity(r): r for r in exchanges}
    bindings = {}; bound_turns = set()
    for row in mapping['items']:
        need(isinstance(row, dict) and row.get('case_id') in CASES and row['case_id'] not in bindings,
             'duplicate_or_unknown_mapping')
        key = identity(row)
        need(key not in bound_turns, 'turn_reused_for_multiple_cases')
        need(isinstance(row.get('attempt_id'), str) and row['attempt_id'], 'missing_attempt_id')
        bound_turns.add(key); bindings[row['case_id']] = row
    decisions = {}; reviewer = None
    if review_raw is not None:
        review = load_json(review_raw); version(review)
        need(all(review.get(k) == v for k, v in pins.items()), 'review_source_changed')
        reviewer = review.get('reviewer')
        need(isinstance(reviewer, str) and reviewer.strip() and isinstance(review.get('decisions'), list),
             'review_requires_reviewer')
        for decision in review['decisions']:
            need(isinstance(decision, dict) and decision.get('case_id') in bindings and
                 decision['case_id'] not in decisions, 'invalid_review_case')
            need(decision.get('meaning') in ('pass', 'fail', 'unassessed'), 'invalid_meaning')
            decisions[decision['case_id']] = decision
    rows = []; template = []
    for cid in CASES:
        binding = bindings.get(cid)
        row = dict(case_id=cid, status='UNRUN', session_id=None, turn=None, attempt_id=None,
                   answer_sha256=None, question_sha256=None, issues=[], critical_error=None)
        if binding is not None:
            key = identity(binding); actual = source.get(key)
            row.update(session_id=key[0], turn=key[1], attempt_id=binding['attempt_id'], status='INSUFFICIENT')
            if binding.get('marked_before_question') is not True:
                row['issues'].append('UNMARKED')
            if binding.get('setup_confirmed') is not True:
                row['issues'].append('setup_not_confirmed')
            row['frame_gate'] = frame_gate(binding, cid)
            if row['frame_gate']['status'] != 'PASS':
                row['issues'].append('frame_setup_unassessed')
            if cid == 'A4-G02':
                first = bindings.get('A4-G01')
                if first is None or first['session_id'] != key[0] or first['turn'] >= key[1]:
                    row['issues'].append('comparison_history_not_verified')
            if actual is None:
                row['issues'].append('missing_exchange')
            else:
                row['issues'] += actual['issues']
                for source_name, output in (('question', 'question_sha256'), ('answer', 'answer_sha256')):
                    value = actual.get(source_name)
                    if value is not None:
                        row[output] = digest(value.encode())
                if not actual.get('question'): row['issues'].append('missing_question')
            decision = decisions.get(cid)
            if decision is not None:
                need(all(decision.get(k) == row[k] for k in ('session_id', 'turn', 'attempt_id', 'answer_sha256')),
                     'review_answer_or_identity_changed')
                row['critical_error'] = decision.get('critical_error')
                eligible = not row['issues'] and decision.get('identity_confirmed') is True and decision.get('setup_valid') is True
                if eligible and decision.get('critical_error') is True:
                    row['status'] = 'FAIL'
                elif eligible and decision['meaning'] == 'pass' and decision.get('critical_error') is False and \
                        decision.get('answer_complete') is True and actual and actual.get('answer'):
                    row['status'] = 'PASS'
                elif eligible and decision['meaning'] == 'fail' and type(decision.get('critical_error')) is bool:
                    row['status'] = 'FAIL'
        rows.append(row)
        template.append(dict(case_id=cid, **{k: row[k] for k in ('session_id','turn','attempt_id','answer_sha256')},
                             identity_confirmed=False, setup_valid=None, answer_complete=None,
                             meaning='unassessed', critical_error=None))
    def group(ids, minimum):
        selected = [r for r in rows if r['case_id'] in ids]
        passed = sum(r['status'] == 'PASS' for r in selected)
        failed = sum(r['status'] == 'FAIL' for r in selected)
        critical = sum(r['critical_error'] is True and r['status'] == 'FAIL' for r in selected)
        complete = passed + failed == len(selected)
        state = 'FAIL' if critical or failed > len(selected)-minimum else \
            'PASS' if complete and passed >= minimum else 'UNRUN' if all(r['status']=='UNRUN' for r in selected) else 'INSUFFICIENT'
        return dict(status=state, passed=passed, failed=failed, required=minimum, total=len(selected), critical_errors=critical)
    return dict(**pins, records=rows, guidance=group(CASES[:10],9), limits=group(CASES[10:],5),
                reviewer=reviewer, unmapped_exchanges=sum(k not in bound_turns for k in source),
                keyword_auto_pass=False,
                review_template=dict(schema_version=1, **pins, reviewer='', decisions=template))


def wer_result(raw, reference, rubric):
    doc = load_json(raw); version(doc)
    need(doc.get('run_id') == rubric['run_id'] and doc.get('device_id') == rubric['device_id'], 'wer_run_or_device_changed')
    need(doc.get('reference_sha256') == rubric['wer_reference_sha256'] == digest(reference.read_bytes()), 'wer_reference_changed')
    need(doc.get('android_apk_sha256') == rubric['android_apk_sha256'] and
         doc.get('pc_revision') == rubric['pc_revision'] and doc.get('pc_config_sha256') == rubric['pc_config_sha256'],
         'wer_build_or_config_changed')
    refs = load_tsv(reference)
    need(len(refs) == 30 and len({r.id for r in refs}) == 30 and
         sum(len(normalize(r.reference)) for r in refs) == 379, 'reference_requires_30_sentences_379_words')
    need(isinstance(doc.get('sentences'), list), 'invalid_wer_sentences')
    ref_by_id = {r.id: r.reference for r in refs}; seen=set(); rows=[]
    for item in doc['sentences']:
        need(isinstance(item,dict) and item.get('id') in ref_by_id and item['id'] not in seen, 'duplicate_or_unknown_wer_id')
        need(isinstance(item.get('text'),str) and item.get('mode') in ('usb_whisper','google_on_device'), 'invalid_wer_text_or_mode')
        need(item.get('source') in ('final','partial','segments','none'), 'invalid_wer_source')
        seen.add(item['id']); sc=score(ref_by_id[item['id']],item['text'])
        rows.append(dict(id=item['id'],mode=item['mode'],source=item['source'],n=sc.n,sub=sc.s,delete=sc.d,insert=sc.i,
                         errors=sc.errors, text_sha256=digest(item['text'].encode()),
                         owner_read_confirmed=item.get('owner_read_confirmed') is True))
    groups={}
    for mode in ('usb_whisper','google_on_device'):
        selected=[r for r in rows if r['mode']==mode]; n=sum(r['n'] for r in selected); errors=sum(r['errors'] for r in selected)
        groups[mode]=dict(sentences=len(selected),words=n,errors=errors,wer=errors/n if n else None)
    cable=groups['usb_whisper']; complete=cable['sentences']==30 and cable['words']==379 and len(rows)==30 and \
        all(r['owner_read_confirmed'] for r in rows) and doc.get('speaker')=='owner'
    state='PASS' if complete and cable['errors']*10 <= cable['words'] else 'FAIL' if complete else 'UNRUN' if not rows else 'INSUFFICIENT'
    return dict(status=state,reference_sha256=doc['reference_sha256'],required_sentences=30,required_words=379,
                missing_ids=sorted(set(ref_by_id)-seen),groups=groups,rows=rows,threshold_wer=0.1)


def signed_number(value):
    return type(value) is int and abs(value) <= 10**18 or type(value) is float and math.isfinite(value)


def calibration_for(raw, rubric, timing_doc):
    """L-60/lead21:37: chỉ số hiệu chỉnh A06, không âm thanh/chữ; không tự đo thiết bị."""
    if raw is None:return None, 'missing_calibration'
    doc=load_json(raw);version(doc)
    allowed={'schema_version','device_id','android_apk_sha256','voice_id','audio_route',
             'owner_consented','clock_alignment_confirmed','callback_to_audio_ms','uncertainty_ms',
             'measured_at','samples','evidence_sha256'}
    need(set(doc)==allowed,'invalid_calibration_fields')
    if timing_doc.get('calibration_sha256')!=digest(raw):return None,'calibration_sha_changed'
    for key in ('device_id','android_apk_sha256','voice_id','audio_route'):
        expected=rubric.get(key)
        if not isinstance(expected,str) or not expected or doc.get(key)!=expected:
            return None,'calibration_'+key+'_changed'
    if doc.get('owner_consented') is not True:return None,'calibration_without_consent'
    if doc.get('clock_alignment_confirmed') is not True:return None,'calibration_clock_unconfirmed'
    if not signed_number(doc.get('callback_to_audio_ms')) or not number(doc.get('uncertainty_ms')):
        return None,'invalid_calibration_numbers'
    if type(doc.get('samples')) is not int or doc['samples']<1:return None,'invalid_calibration_samples'
    if not isinstance(doc.get('evidence_sha256'),str) or SHA.fullmatch(doc['evidence_sha256']) is None:
        return None,'missing_calibration_evidence'
    from datetime import datetime
    try:
        measured=datetime.fromisoformat(doc['measured_at'])
        need(measured.tzinfo is not None,'calibration_timezone_required')
    except (TypeError,ValueError):return None,'invalid_calibration_time'
    return doc,None


def latency_result(raw, rubric, mapping_raw, content_result, calibration_raw=None):
    if raw is None:return dict(status='UNRUN',rows=[],p50_ms=None,p90_ms=None,max_ms=None,over_6000=0,missing=15)
    doc=load_json(raw);version(doc)
    need(doc.get('mapping_sha256')==digest(mapping_raw) and doc.get('device_id')==rubric['device_id'] and
         doc.get('android_apk_sha256')==rubric['android_apk_sha256'], 'timing_source_changed')
    need(isinstance(doc.get('records'),list),'invalid_timing_records')
    source={}
    for row in doc['records']:
        need(isinstance(row,dict) and row.get('case_id') in CASES and row['case_id'] not in source,'duplicate_or_unknown_timing')
        source[row['case_id']]=row
    results=[];calibration=None;calibration_error=None;checked_calibration=False
    for bound in content_result['records']:
        original=source.get(bound['case_id'])
        result=dict(case_id=bound['case_id'],status='UNRUN',latency_ms=None,raw_callback_ms=None,reason='missing',
                    method=None,measurement=None,lower_bound_ms=None,upper_bound_ms=None)
        if original is not None:
            need(all(original.get(k)==bound[k] for k in ('session_id','turn','attempt_id')),'timing_identity_changed')
            # Số đo vật lý có provenance riêng luôn ưu tiên hơn ước tính callback.
            row=dict(original)
            if 'physical_audio' in row:
                physical=row['physical_audio'];need(isinstance(physical,dict),'invalid_physical_audio')
                row.update(physical);row['method']='physical_audio'
            final=original.get('turn_final_ms');callback=original.get('tts_on_start_ms')
            result.update(status='UNASSESSED',reason='audio_evidence_required',method=row.get('method'))
            if number(final) and number(callback):result['raw_callback_ms']=callback-final
            eligible=not bound['issues'] and bound['session_id'] is not None and number(final) and \
                row.get('clock')=='a06_monotonic' and row.get('clock_alignment_confirmed') is True
            delta=None;uncertainty=None
            if eligible and row.get('method')=='physical_audio':
                result['measurement']='MEASURED'
                evidence=row.get('evidence_sha256')
                evidence_ok=isinstance(evidence,str) and SHA.fullmatch(evidence) and number(row.get('uncertainty_ms'))
                if evidence_ok and row.get('audio_absent_confirmed') is True and number(row.get('observation_until_ms')) and row['observation_until_ms']-final>=6000:
                    result.update(status='FAIL',reason='no_audio_confirmed')
                elif evidence_ok and number(row.get('first_audible_ms')) and row.get('useful_first_sentence_confirmed') is True:
                    delta=row['first_audible_ms']-final;uncertainty=row['uncertainty_ms']
            elif eligible and row.get('method')=='calibrated_callback':
                result['measurement']='ESTIMATED'
                if not checked_calibration:
                    calibration,calibration_error=calibration_for(calibration_raw,rubric,doc);checked_calibration=True
                if calibration is None:result['reason']=calibration_error
                elif any(original.get(k)!=rubric.get(k) or not isinstance(original.get(k),str) or not original[k] for k in ('voice_id','audio_route')):
                    result['reason']='turn_voice_or_route_changed'
                elif not number(callback):result['reason']='missing_callback'
                elif row.get('useful_first_sentence_confirmed') is not True:result['reason']='useful_sentence_not_confirmed'
                elif not number(row.get('uncertainty_ms')):result['reason']='missing_turn_uncertainty'
                else:
                    delta=callback-final+calibration['callback_to_audio_ms']
                    # Cộng biên bảo thủ: hiệu chỉnh + sai số mốc của lượt; không giảm bằng căn tổng bình phương.
                    uncertainty=calibration['uncertainty_ms']+row['uncertainty_ms']
                    result.update(calibration_sha256=digest(calibration_raw),callback_to_audio_ms=calibration['callback_to_audio_ms'])
            if delta is not None and (not signed_number(delta) or not number(uncertainty) or not signed_number(delta-uncertainty) or not signed_number(delta+uncertainty)):
                result.update(status='UNASSESSED',reason='invalid_timing_arithmetic');delta=None
            if delta is not None:
                result.update(latency_ms=delta,uncertainty_ms=uncertainty,
                              lower_bound_ms=delta-uncertainty,upper_bound_ms=delta+uncertainty)
                if delta<0:result.update(status='UNASSESSED',reason='inverted_timing')
                elif delta+uncertainty<=6000:result.update(status='PASS',reason=None)
                elif delta-uncertainty>6000:result.update(status='FAIL',reason='over_6000')
                else:result.update(status='UNASSESSED',reason='uncertainty_crosses_6000')
        results.append(result)
    values=sorted(r['latency_ms'] for r in results if r['latency_ms'] is not None and r['latency_ms']>=0)
    n=len(values)
    p50=(values[(n-1)//2]+values[n//2])/2 if n else None
    state='FAIL' if any(r['status']=='FAIL' for r in results) else 'PASS' if all(r['status']=='PASS' for r in results) else 'UNASSESSED'
    return dict(status=state,rows=results,p50_ms=p50,p90_ms=values[math.ceil(.9*n)-1] if n else None,
                max_ms=values[-1] if n else None,over_6000=sum(x>6000 for x in values),
                missing=sum(r['latency_ms'] is None for r in results),required=15,
                estimated=sum(r['measurement']=='ESTIMATED' for r in results),
                note='physical_audio ưu tiên; calibrated_callback là ESTIMATED, PASS chỉ khi biên trên ≤6000ms (lead21:37).')


def load_reconciler(path):
    path=Path(path).resolve()
    spec=importlib.util.spec_from_file_location('a4_reconcile_dependency',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module,digest(path.read_bytes())


def cost_result(reconciler, ledger_raw, before_raw, after_raw, go_raw, rubric):
    def decode(raw):
        return json.loads(raw,parse_float=Decimal,object_pairs_hook=reconciler.pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite_json')))
    ledger,before,after,go=map(decode,(ledger_raw,before_raw,after_raw,go_raw))
    need(isinstance(ledger,dict) and type(ledger.get('version')) is int and ledger['version']==1,'invalid_ledger_version')
    need(isinstance(go,dict) and go.get('run_id')==rubric['run_id'],'cost_run_changed')
    try:
        result=reconciler.compare(ledger,before,after,go,expected_cap_vnd=1000,max_requests=rubric['cost_max_requests'])
    except reconciler.Blocked as e:
        return dict(status='INSUFFICIENT',comparison_status='BLOCKED',reasons=[str(e)])
    return dict(status='PASS' if result['status']=='MATCH' else 'FAIL',comparison=result,
                comparison_module='a3_doi_soat.compare',cap_vnd=1000,max_requests=rubric['cost_max_requests'])


def assess(raws,reference,reconciler):
    rubric=load_json(raws['rubric']);validate_rubric(rubric)
    judged=content(raws['conversation'],raws['rubric'],raws['mapping'],raws.get('review'))
    wer=wer_result(raws['wer'],reference,rubric)
    latency=latency_result(raws.get('timing'),rubric,raws['mapping'],judged,raws.get('calibration'))
    cost=cost_result(reconciler,*(raws[k] for k in ('ledger','before','after','go')),rubric)
    statuses={k:v['status'] for k,v in dict(guidance=judged['guidance'],limits=judged['limits'],wer=wer,latency=latency,cost=cost).items()}
    gate='FAIL' if 'FAIL' in statuses.values() else 'PASS' if all(s=='PASS' for s in statuses.values()) else 'INSUFFICIENT'
    return dict(schema_version=1,run_id=rubric['run_id'],threshold_gate=gate,full_a4_acceptance='UNASSESSED',
                statuses=statuses,content=judged,wer=wer,latency=latency,cost=cost,frame_rule=FRAME_RULE,
                input_sha256={k:digest(v) for k,v in raws.items()},
                limits=['Không tự chấm nghĩa; không keyword PASS.','Ngưỡng L-60/L-61, không thay GĐ3.',
                        'Chưa chấm quyền/riêng tư/điều khiển P01–P08; không tự nghiệm thu A4.',
                        'Lead xác nhận cùng key, PC HOLD và shop đã cập nhật; script không GET/adb.'])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('rubric','conversation','mapping','wer','ledger','before','after','go'):
        parser.add_argument('--'+key,type=Path,required=True)
    for key in ('review','timing','calibration'):parser.add_argument('--'+key,type=Path)
    parser.add_argument('--wer-reference',type=Path,default=ROOT/'docs/spec/g2-wer-script.tsv')
    parser.add_argument('--reconcile-module',type=Path,default=ROOT/'android/tools/a3_doi_soat.py')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        raws={k:private_read(getattr(args,k)) for k in ('rubric','conversation','mapping','wer','ledger','before','after','go','review','timing','calibration') if getattr(args,k) is not None}
        reconciler,source_sha=load_reconciler(args.reconcile_module)
        report=assess(raws,args.wer_reference,reconciler);report['reconcile_source_sha256']=source_sha
        private_write(args.out,report)
        print(json.dumps(dict(status=report['threshold_gate'],metrics=report['statuses'],full_a4_acceptance='UNASSESSED'),ensure_ascii=False))
        return 0 if report['threshold_gate']=='PASS' else 3
    except Exception as error:
        # Không in message lỗi parser/path/SQLite hoặc text hội thoại/key.
        print(json.dumps(dict(status='BLOCKED',error_type=type(error).__name__),ensure_ascii=False))
        return 2


if __name__=='__main__':raise SystemExit(main())
