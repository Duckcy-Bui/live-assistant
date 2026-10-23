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
