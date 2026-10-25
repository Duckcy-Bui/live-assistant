"""Q11: 20 ca chung và C04 riêng; token/reason là metadata, không chấm nghĩa."""
from .t570_analysis import distribution,pair_metrics
from .t570_study import validate_study


def summarize_q11(report, *, pair_review=None):
    if validate_study(report['plan'])!='q11':raise ValueError('q11_plan_required')
    pair_review=pair_review or {};index={};rows=[]
    for row in report['results']:
        key=(row['pair'],row['arm'])
        if key in index:raise ValueError('duplicate_pair_arm')
        index[key]=row
    for pair in report['plan']['pairs']:
        a=index.get((pair['pair'],'BCH'));b=index.get((pair['pair'],'B2'))
        if not all(r and r.get('status')=='DONE' for r in (a,b)):
            metrics,reason=None,'failed_or_unrun'
        else:metrics,reason=pair_metrics(a,b,pair_review.get(str(pair['pair']),{}))
        if metrics is not None:
            metrics={'BCH':metrics['A'],'B2':metrics['B'],
                'text_to_segment_delta_ms':metrics['paired_B_minus_A_ms'],
                'final_to_tts_delta_ms':metrics['B']['final_to_tts_ms']-metrics['A']['final_to_tts_ms']}
        rows.append(dict(pair=pair['pair'],case_id=pair['case_id'],suite=pair['suite'],
            comparison=pair['comparison'],metrics=metrics,excluded_reason=reason))
    def group(selected):
        valid=[r['metrics'] for r in selected if r['metrics'] is not None]
        result=dict(expected=len(selected),eligible=len(valid),missing_or_excluded=len(selected)-len(valid))
        for metric in ('text_to_segment_delta_ms','final_to_tts_delta_ms'):
            result[metric]=distribution([m[metric] for m in valid])
        for arm in ('BCH','B2'):
            vals=[m[arm]['final_to_tts_ms'] for m in valid]
            result[arm]=dict(final_to_tts_ms=distribution(vals),
                text_to_segment_ms=distribution([m[arm]['text_to_segment_ms'] for m in valid]),
                within_3500_ms=dict(count=sum(v<=3500 for v in vals),denominator=len(selected)))
        return result
    common=[r for r in rows if r['comparison']=='common_Q8_20']
    return dict(study='q11',contrast='B2-minus-BCH',pairs=rows,
        common_Q8_20={suite:group([r for r in common if suite=='all' or r['suite']==suite]) for suite in ('guidance','limits','all')},
        extra_C04=group([r for r in rows if r['case_id']=='C04']),
        output_tokens=token_report(report),latency_gate=None,quality_gate='UNASSESSED',
        acceptance='NOT_EVALUATED',sample_scope='exploratory_only',device_roundtrip_ms=None,
        playback_simulated=True)


def token_report(report):
    payloads={}
    for p in report.get('request_payloads',[]):
        rid=p['attempt_id']
        if rid in payloads:raise ValueError('duplicate_request_payload')
        payloads[rid]=p
    attempts={}
    for e in report.get('attempt_trace',[]):
        if e.get('type')!='attempt_end':continue
        rid=e['attempt_id']
        if rid in attempts:raise ValueError('duplicate_attempt_end')
        n=(e.get('usage') or {}).get('output_tokens')
        n=n if type(n) is int and n>=0 else None
        attempts[rid]=dict(attempt_id=rid,arm=e.get('arm'),case_id=e.get('case_id'),
            session_id=e.get('session_id'),turn=e.get('turn'),revision=e.get('revision'),
            outcome=e.get('outcome'),discard_reason=e.get('discard_reason'),
            output_tokens=n,above_240=None if n is None else n>240,
            configured_max_tokens=payloads.get(rid,{}).get('max_tokens'),
            stop_reason=e.get('stop_reason'),finish_reason=e.get('finish_reason'))
    scored=[]
    for row in report['results']:
        # A single successful, non-discarded request for this delivered turn.
        # Ambiguous revisions/missing end are not guessed from character count.
        candidates=[e for e in attempts.values() if
            (e['arm'],e['session_id'],e['turn'])==(row.get('arm'),row.get('session_id'),row.get('turn'))
            and e['outcome']=='complete' and e['discard_reason'] is None
            and e['session_id'] is not None and e['turn'] is not None]
        chosen=candidates[0] if row.get('status')=='DONE' and len(candidates)==1 else None
        scored.append(dict(case_id=row['case_id'],arm=row['arm'],pair=row['pair'],status=row.get('status'),
            comparison='extra_C04' if row['case_id']=='C04' else 'common_Q8_20',
            attempt_id=None if chosen is None else chosen['attempt_id'],
            output_tokens=None if chosen is None else chosen['output_tokens'],
            above_240=None if chosen is None else chosen['above_240'],
            evidence='single_complete_request' if chosen is not None else 'missing_or_ambiguous_or_failed'))
    counts={}
    for arm in ('BCH','B2'):
        counts[arm]={}
        for label,scope in (('common_Q8_20',[r for r in scored if r['case_id']!='C04']),
                            ('extra_C04',[r for r in scored if r['case_id']=='C04'])):
            selected=[r for r in scope if r['arm']==arm]
            counts[arm][label]=dict(expected=20 if label=='common_Q8_20' else 1,
                observed=len(selected),known=sum(r['above_240'] is not None for r in selected),
                above_240=sum(r['above_240'] is True for r in selected))
    return dict(attempts=list(attempts.values()),scored=scored,counts=counts,
        interpretation='Output >240 describes this response at cap320; not a causal claim about wording at cap240.')
