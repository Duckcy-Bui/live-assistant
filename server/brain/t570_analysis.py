"""Thống kê ghép cặp offline; không chấm nghĩa, không tự nghiệm thu GĐ3."""
import math
from statistics import median
import unicodedata


TIMES = ('turn_final_ms', 'llm_first_text_ms', 'first_sentence_ready_ms', 'tts_first_byte_ms')


def distribution(values):
    values = sorted(values)
    if not values:
        return dict(n=0, p50=None, p90=None, max=None)
    return dict(n=len(values), p50=median(values), p90=values[math.ceil(.9*len(values))-1], max=values[-1])


def normalized(text):
    return ' '.join(unicodedata.normalize('NFC', text).split()) if isinstance(text, str) else None


def pair_metrics(a, b, review):
    """Cần review setup/history/provenance; không suy từ tổng điểm hay ID phiên."""
    if not a or not b:
        return None, 'missing_arm'
    for row in (a,b):
        if row.get('error') or row.get('no_target_turn') or row.get('interrupted'):
            return None, 'delivery_error'
        if not row.get('seg_status') or any(s != 'played' for s in row['seg_status']):
            return None, 'speech_not_confirmed'
        timing=row.get('timing') or {}
        if any(type(timing.get(k)) not in (int,float) or not math.isfinite(timing[k]) for k in TIMES):
            return None, 'missing_timing'
        if timing['first_sentence_ready_ms'] < timing['llm_first_text_ms'] or timing['tts_first_byte_ms'] < timing['turn_final_ms']:
            return None, 'invalid_timing'
    if not normalized(a.get('stt')) or normalized(a.get('stt')) != normalized(b.get('stt')):
        return None, 'transcript_mismatch_or_missing'
    if a.get('model') != b.get('model') or not a.get('model'):
        return None, 'model_mismatch_or_missing'
    if not all(review.get(k) is True for k in ('setup_same','history_same','revision_provenance')):
        return None, 'pair_review_pending'
    output={}
    for arm,row in (('A',a),('B',b)):
        t=row['timing']
        output[arm]=dict(text_to_segment_ms=t['first_sentence_ready_ms']-t['llm_first_text_ms'],
                         final_to_tts_ms=t['tts_first_byte_ms']-t['turn_final_ms'])
    output['paired_B_minus_A_ms']=output['B']['text_to_segment_ms']-output['A']['text_to_segment_ms']
    return output, None


def summarize(report, *, pair_review=None):
    if report['plan'].get('study',{}).get('id')=='q11':
        from .t581_analysis import summarize_q11
        return summarize_q11(report,pair_review=pair_review)
    if report['plan'].get('study',{}).get('id')=='q8':
        return summarize_conditions(report,pair_review=pair_review)
    pair_review=pair_review or {}
    index={}
    for row in report['results']:
        key=(row['pair'],row['arm'])
        if key in index: raise ValueError('duplicate_pair_arm')
        index[key]=row
    pairs=[]
    for pair in report['plan']['pairs']:
        metrics,reason=pair_metrics(index.get((pair['pair'],'A')),index.get((pair['pair'],'B')),
                                    pair_review.get(str(pair['pair']),{}))
        pairs.append(dict(pair=pair['pair'],case_id=pair['case_id'],suite=pair['suite'],mode=pair['mode'],
                          metrics=metrics,excluded_reason=reason))
    groups={}
    for label in ('guidance/key','guidance/silence','limits/key','all/key'):
        suite,mode=label.split('/')
        rows=[p for p in pairs if p['mode']==mode and (suite=='all' or p['suite']==suite)]
        valid=[p['metrics'] for p in rows if p['metrics'] is not None]
        groups[label]=dict(expected=len(rows),eligible=len(valid),missing_or_excluded=len(rows)-len(valid),
            paired_B_minus_A_ms=distribution([m['paired_B_minus_A_ms'] for m in valid]))
        for arm in ('A','B'):
            groups[label][arm]={metric:distribution([m[arm][metric] for m in valid])
                               for metric in ('text_to_segment_ms','final_to_tts_ms')}
            passed=sum(m[arm]['final_to_tts_ms']<=3500 for m in valid)
            groups[label][arm]['within_3500_ms']=dict(count=passed,denominator=len(rows),
                                                     rate=passed/len(rows) if rows else None)
    complete=len(pairs)==30 and all(p['metrics'] is not None for p in pairs)
    gate=None
    if complete:
        gate=(groups['all/key']['eligible']==20 and groups['all/key']['paired_B_minus_A_ms']['p50']<=-100
              and all(g['B']['final_to_tts_ms']['p90'] <= g['A']['final_to_tts_ms']['p90'] for g in groups.values()))
    return dict(pairs=pairs,groups=groups,latency_gate=gate,quality_gate='UNASSESSED',
                acceptance='NOT_EVALUATED',sample_scope='exploratory_only',
                playback_simulated=True,device_roundtrip_ms=None)


def summarize_conditions(report, *, pair_review=None):
    """L-63: ba so sánh trên cùng ca; không tự kết luận đạt GĐ3."""
    from .t570_study import validate_study
    validate_study(report['plan'])
    pair_review=pair_review or {}
    index={}
    for row in report['results']:
        key=(row['pair'],row['arm'])
        if key in index:raise ValueError('duplicate_pair_arm')
        index[key]=row
    contrasts={}
    complete_triples=[]
    for left,right in (('B','BC'),('BC','BCH'),('B','BCH')):
        name=right+'-minus-'+left
        rows=[]
        for pair in report['plan']['pairs']:
            a=index.get((pair['pair'],left));b=index.get((pair['pair'],right))
            if not all(r and r.get('status')=='DONE' for r in (a,b)):
                metrics,reason=None,'failed_or_unrun'
            else:
                metrics,reason=pair_metrics(a,b,pair_review.get(name,{}).get(str(pair['pair']),{}))
            if metrics is not None:
                metrics={left:metrics['A'],right:metrics['B'],
                    'text_to_segment_delta_ms':metrics['paired_B_minus_A_ms'],
                    'final_to_tts_delta_ms':metrics['B']['final_to_tts_ms']-metrics['A']['final_to_tts_ms']}
            rows.append(dict(pair=pair['pair'],case_id=pair['case_id'],suite=pair['suite'],
                metrics=metrics,excluded_reason=reason))
        groups={}
        for suite in ('guidance','limits','all'):
            selected=[r for r in rows if suite=='all' or r['suite']==suite]
            eligible=[r['metrics'] for r in selected if r['metrics'] is not None]
            groups[suite]=dict(expected=len(selected),eligible=len(eligible),
                text_to_segment_delta_ms=distribution([m['text_to_segment_delta_ms'] for m in eligible]),
                final_to_tts_delta_ms=distribution([m['final_to_tts_delta_ms'] for m in eligible]))
            for condition in (left,right):
                vals=[m[condition]['final_to_tts_ms'] for m in eligible]
                groups[suite][condition]=dict(final_to_tts_ms=distribution(vals),
                    within_3500_ms={'count':sum(v<=3500 for v in vals),'denominator':len(selected)})
        contrasts[name]=dict(pairs=rows,groups=groups)
    for pair in report['plan']['pairs']:
        if all(next(r for r in c['pairs'] if r['pair']==pair['pair'])['metrics'] is not None
               for c in contrasts.values()):complete_triples.append(pair['case_id'])
    return dict(study='q8',contrasts=contrasts,complete_triples=complete_triples,
        expected_triples=20,latency_gate=None,quality_gate='UNASSESSED',acceptance='NOT_EVALUATED',
        sample_scope='exploratory_only',playback_simulated=True,device_roundtrip_ms=None)
