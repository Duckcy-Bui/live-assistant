"""Q11 run5 post-run analysis, stdlib only; no model, network or live ledger."""
import argparse
import csv
from decimal import Decimal
import gzip
import json
from pathlib import Path
from .analyze_t570_run3 import join, dist, sha, write

ARMS = ('BCH', 'B2')
PHASES = ('connect_tcp', 'tls', 'request_headers', 'request_body', 'response_headers')


def unique(items, code):
    if len(items) != 1:
        raise ValueError(code)
    return items[0]


def phases_for(report, attempt_id):
    events = [e for e in report['attempt_trace']
              if e['type'] == 'attempt_transport_phase' and e['attempt_id'] == attempt_id]
    indexed = {}
    for e in events:
        key = (e['phase'], e['phase_state'])
        if key in indexed or e['phase'] not in PHASES or e['phase_state'] not in ('started', 'complete'):
            raise ValueError('phase_duplicate_failed_or_unknown')
        indexed[key] = e
    if len(indexed) != 10:
        raise ValueError('phase_missing')
    out = {}
    previous = -1
    for phase in PHASES:
        start, end = (indexed[(phase, state)] for state in ('started', 'complete'))
        a, b = start['elapsed_ms'], end['elapsed_ms']
        if not (previous <= a <= b) or abs((b-a)-end['phase_ms']) > .01:
            raise ValueError('phase_order_or_duration')
        out[phase+'_ms'] = end['phase_ms']
        previous = b
    body = indexed[('request_body', 'complete')]['elapsed_ms']
    header = indexed[('response_headers', 'complete')]['elapsed_ms']
    out.update(provider_start_to_body_sent_ms=body,
               body_sent_to_headers_complete_ms=header-body,
               provider_start_to_headers_complete_ms=header)
    return out


def details(row, report, *, require_phases):
    j = join(row, report)
    if j is None:
        return None
    end, t = j['end'], row['timing']
    start = unique([e for e in report['attempt_trace'] if e['type']=='attempt_start'
                    and e['attempt_id']==end['attempt_id']], 'start_missing_or_duplicate')
    if start['session_id'] != row['session_id'] or start['turn'] != row['turn']:
        raise ValueError('start_identity_mismatch')
    m = dict(j['metrics'])
    m.update(final_to_stt_ms=t['stt_done_ms']-t['turn_final_ms'],
             final_to_request_ms=start['at_ms']-t['turn_final_ms'],
             request_to_header_ms=end['header_ms'],
             header_to_first_text_ms=end['ttft_ms']-end['header_ms'],
             segment_to_tts_ms=t['tts_first_byte_ms']-t['first_sentence_ready_ms'])
    m['clock_join_residual_ms'] = (m['final_to_tts_ms']-sum(m[k] for k in
        ('final_to_request_ms','request_to_header_ms','header_to_first_text_ms',
         'text_to_segment_ms','segment_to_tts_ms')))
    if require_phases:
        m.update(phases_for(report, end['attempt_id']))
        m['header_boundary_residual_ms'] = m['request_to_header_ms']-m['provider_start_to_headers_complete_ms']
    usage = end.get('usage')
    if not isinstance(usage, dict) or any(type(usage.get(k)) is not int for k in
        ('input_tokens','output_tokens','cache_read_tokens','cache_write_tokens')):
        raise ValueError('usage_missing')
    return dict(metrics=m, join=j, row=row)


def confounds(a, b, *, system=False):
    keys = ('model','image_sha256','history_sha256','prompt_sha256')
    if system:
        keys += ('system_sha256','cache_prefix_sha256','max_tokens','stt_hint_ms')
    mismatches = [k+'_mismatch' for k in keys if a['join']['payload'][k] != b['join']['payload'][k]]
    for k in ('stt','actual_setup'):
        if a['row'].get(k) != b['row'].get(k):
            mismatches.append(k+'_mismatch')
    return mismatches


def summarize(pairs, arms):
    out = {'n':len(pairs), 'case_ids':[p['case_id'] for p in pairs]}
    metrics = sorted(set.intersection(*(set(p['metrics'][a]) for p in pairs for a in arms))) if pairs else []
    for a in arms:
        out[a] = {m:dist([p['metrics'][a][m] for p in pairs]) for m in metrics}
        out[a]['tts_proxy_le_3500'] = {'passed':sum(p['metrics'][a]['final_to_tts_ms']<=3500 for p in pairs),'n':len(pairs)}
    a,b = arms
    out[b+'_minus_'+a] = {m:dist([p['metrics'][b][m]-p['metrics'][a][m] for p in pairs]) for m in metrics}
    return out


def analyze(report, old):
    rows = {(r['case_id'],r['arm']):r for r in report['results']}
    previous = {(r['case_id'],r['arm']):r for r in old['results']}
    if len(rows)!=len(report['results']) or len(previous)!=len(old['results']):
        raise ValueError('duplicate_case_arm')
    common = {p['case_id'] for p in old['plan']['pairs']}
    if len(common)!=20 or {p['case_id'] for p in report['plan']['pairs']} != common|{'C04'}:
        raise ValueError('cohort_mismatch')
    pairs, joined = [], {}
    for p in report['plan']['pairs']:
        item = {k:p[k] for k in ('pair','case_id','suite','mode')}
        item.update(cohort='common_Q8_20' if p['case_id'] in common else 'C04_separate',
                    statuses={}, metrics={}, confounds=[], excluded=None)
        for a in ARMS:
            if (p['case_id'],a) not in rows:
                raise ValueError('missing_case_arm')
            r = rows[(p['case_id'],a)];item['statuses'][a]=r['status']
            d = details(r,report,require_phases=True);joined[(p['case_id'],a)]=d
            if d is not None:item['metrics'][a]=d['metrics']
        if len(item['metrics'])!=2:item['excluded']='FAILED_or_UNRUN'
        else:item['confounds']=confounds(*(joined[(p['case_id'],a)] for a in ARMS))
        pairs.append(item)
    groups = {}
    for cohort in ('common_Q8_20','C04_separate'):
        groups[cohort]={}
        for subset in ('both_DONE','matched_provenance'):
            used = [p for p in pairs if p['cohort']==cohort and not p['excluded']
                    and (subset=='both_DONE' or not p['confounds'])]
            groups[cohort][subset] = {suite:summarize([p for p in used if suite=='all' or p['suite']==suite],ARMS)
                for suite in ('all','guidance','limits')}
    # Same case, different run/time, never an experimental paired treatment effect.
    historical=[]
    for p in pairs:
        if p['case_id'] not in common:continue
        old_d=details(previous[(p['case_id'],'BCH')],old,require_phases=False)
        new_d=joined[(p['case_id'],'BCH')]
        h={'case_id':p['case_id'],'suite':p['suite'],'excluded':None,'confounds':[], 'metrics':{}}
        if old_d is None or new_d is None:h['excluded']='FAILED_or_UNRUN'
        else:
            h['confounds']=confounds(old_d,new_d,system=True)
            h['metrics']={'Q8_BCH':old_d['metrics'],'Q11_BCH':new_d['metrics']}
        historical.append(h)
    history_groups={c:summarize([p for p in historical if not p['excluded'] and
        (c=='all_DONE' or not p['confounds'])],('Q8_BCH','Q11_BCH')) for c in ('all_DONE','matched_provenance')}
    ends=[e for e in report['attempt_trace'] if e['type']=='attempt_end']
    if len({e['attempt_id'] for e in ends})!=len(ends):raise ValueError('duplicate_attempt_end')
    scored={d['join']['end']['attempt_id'] for d in joined.values() if d}
    usage={};requests=[]
    for a in ARMS:
        usage[a]={}
        for cohort in ('all_payloads','scored_21','common_20','C04'):
            selected=[e for e in ends if e['arm']==a and (cohort=='all_payloads' or
                e['attempt_id'] in scored and (cohort=='scored_21' or
                (e['case_id']=='C04' if cohort=='C04' else e['case_id'] in common)))]
            usage[a][cohort]={'requests':len(selected),
                'max_output_tokens':max((e['usage']['output_tokens'] for e in selected),default=None),
                'output_gt_240':[{'case_id':e['case_id'],'attempt_id':e['attempt_id'],'output_tokens':e['usage']['output_tokens'],
                                  'stop_reason':e.get('stop_reason')} for e in selected if e['usage']['output_tokens']>240],
                'stop_reasons':{k:sum(e.get('stop_reason')==k for e in selected) for k in sorted({e.get('stop_reason') or 'missing' for e in selected})},
                'cache_read_requests':sum(e['usage']['cache_read_tokens']>0 for e in selected),
                **{k:sum(e['usage'][k] for e in selected) for k in ('input_tokens','output_tokens','cache_read_tokens','cache_write_tokens')}}
    for e in ends:
        requests.append({k:e.get(k) for k in ('attempt_id','arm','case_id','header_ms','ttft_ms','stop_reason','finish_reason')}|
            {'scored':e['attempt_id'] in scored,'usage':e['usage'],'phases':phases_for(report,e['attempt_id'])})
    costs={a:str(sum((Decimal(report['ledger_requests'][i]['vnd']) for i,owner in report['budget_state']['owners'].items() if owner==a),Decimal(0))) for a in ARMS}
    if sum(map(Decimal,costs.values()),Decimal(0))!=Decimal(report['financial_finalization']['ledger_vnd']):raise ValueError('cost_sum')
    hints={a:{'scored':sum(r['arm']==a for r in rows.values()),
        'used_true':sum(r['arm']==a and r['timing'].get('stt_hint_used') is True for r in rows.values())} for a in ARMS}
    return {'pairs':pairs,'groups':groups,'historical_Q8_BCH':{'pairs':historical,'groups':history_groups},
        'usage':usage,'requests':requests,'cost_vnd':costs,'quality':'UNASSESSED','device_roundtrip_ms':None,
        'hint':hints,
        'playback_simulated':True,'method':'p50 median, p90 nearest rank; signed paired B2-BCH; Q8 historical noncausal'},joined


def export(report_raw, old_raw, output):
    result,_=analyze(json.loads(report_raw),json.loads(old_raw))
    result['source_sha256']={'Q11_run5':sha(report_raw),'Q8':sha(old_raw)}
    output.mkdir(exist_ok=True)
    write(output/'latency-phases-cost.json',result)
    fields=['case_id','suite','mode','cohort','arm','status','excluded','confounds',*result['pairs'][0]['metrics']['BCH']]
    with (output/'latency.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for p in result['pairs']:
            for a in ARMS:w.writerow({**{k:p[k] for k in fields[:4]},'arm':a,'status':p['statuses'][a],
                'excluded':p['excluded'],'confounds':';'.join(p['confounds']),**p['metrics'].get(a,{})})
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--report-gz',type=Path,required=True)
    p.add_argument('--q8-gz',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    export(gzip.decompress(a.report_gz.read_bytes()),gzip.decompress(a.q8_gz.read_bytes()),a.output)
