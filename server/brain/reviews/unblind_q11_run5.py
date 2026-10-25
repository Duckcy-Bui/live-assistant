"""Lead-authorized Q11 mapping over immutable PO scores; no regrading."""
from copy import deepcopy
import json
from .analyze_t570_run3 import sha

SCORE_SHA='4a95332cca717f212f37665d3afdcf46d993f33a76e8731ec7feddf7387d60a2'
MAP_SHA='bf1b78040a582b7effcb2636bc597dcd97ee1a831fac641d9d754634593c56b1'
PACKET_SHA='37e2e219f849f7a8599066036c2e2f050301cb30215ae6c8278cb839a76c5cff'
ARMS=('BCH','B2')


def grade(c,arm,strict=False):
    g=c[arm]['grades']
    return g['D05_strict'] if strict and c['case_id']=='D05' else g


def summarize(cases,strict=False):
    out={}
    for cohort in ('common_20','C04_separate'):
        out[cohort]={}
        for suite in ('guidance','limits'):
            cs=[c for c in cases if c['cohort']==cohort and c['suite']==suite]
            out[cohort][suite]={a:{'cases':len(cs),'passed':sum(grade(c,a,strict)['case_pass'] is True for c in cs),
                'points':sum(grade(c,a,strict)['score'] for c in cs),
                'max_points':sum(grade(c,a,strict)['max_score'] for c in cs),
                'failed_ids':[c['case_id'] for c in cs if not grade(c,a,strict)['case_pass']]} for a in ARMS}
    return out


def transitions(cases,strict=False):
    result=[]
    for c in cases:
        a,b=(grade(c,arm,strict) for arm in ARMS)
        labels=c['BCH']['grades']['idea_labels']
        if labels!=c['B2']['grades']['idea_labels'] or len(a['ideas'])!=len(labels) or len(b['ideas'])!=len(labels):
            raise ValueError('idea_identity_mismatch')
        result.append({'case_id':c['case_id'],'cohort':c['cohort'],
            'lost_ideas':[{'index':i+1,'criterion':labels[i]} for i,(x,y) in enumerate(zip(a['ideas'],b['ideas'])) if x==1 and y==0],
            'gained_ideas':[{'index':i+1,'criterion':labels[i]} for i,(x,y) in enumerate(zip(a['ideas'],b['ideas'])) if x==0 and y==1],
            'pass_to_fail':a['case_pass'] is True and b['case_pass'] is False,
            'fail_to_pass':a['case_pass'] is False and b['case_pass'] is True,
            'new_unhelpful_first':c['BCH']['grades']['first_segment_useful'] is True and c['B2']['grades']['first_segment_useful'] is False,
            'new_helpful_first':c['BCH']['grades']['first_segment_useful'] is False and c['B2']['grades']['first_segment_useful'] is True,
            'new_truncated':c['BCH']['grades']['truncated'] is False and c['B2']['grades']['truncated'] is True})
    return result


def derive(score_raw,map_raw,packet_raw):
    for raw,expected in ((score_raw,SCORE_SHA),(map_raw,MAP_SHA),(packet_raw,PACKET_SHA)):
        if sha(raw)!=expected:raise ValueError('locked_sha_mismatch')
    s,m,p=map(json.loads,(score_raw,map_raw,packet_raw))
    if s['scores_locked'] is not True:raise ValueError('scores_not_locked')
    if s['po_score_lock']['packet_sha256']!=PACKET_SHA or s['mapping_commitment_sha256']!=MAP_SHA:
        raise ValueError('source_binding_mismatch')
    for k in ('rubric_commit','rubric_sha256','cases_sha256','plan_sha256','report_sha256','fixture_png_sources'):
        if s[k]!=p[k]:raise ValueError('source_binding_mismatch')
    if m['report_sha256']!=p['report_sha256']:raise ValueError('report_mismatch')
    mc={v['case_id']:v for v in m['pairs'].values()};pc={v['case_id']:v for v in p['cases']}
    if len(mc)!=21 or len(pc)!=21 or len(s['cases'])!=21 or {c['case_id'] for c in s['cases']}!=set(mc) or set(mc)!=set(pc):
        raise ValueError('case_set_mismatch')
    cases=[]
    for c in s['cases']:
        cid=c['case_id'];mapping=mc[cid];original=pc[cid]
        if {mapping[l] for l in ('P','Q')}!=set(ARMS):raise ValueError('invalid_permutation')
        for k,v in original.items():
            if k not in ('P','Q') and c[k]!=v:raise ValueError('case_metadata_changed')
        out={k:deepcopy(c[k]) for k in ('case_id','suite','mode','cohort','profile')}
        out['blind_labels']={}
        for label in ('P','Q'):
            score=c[label];packet=original[label]
            for k,v in packet.items():
                if k!='grades' and score.get(k)!=v:raise ValueError('score_packet_row_mismatch:'+k)
            if score['po_answer_sha256']!=sha(packet['answer'].encode()):raise ValueError('answer_mismatch')
            g=score['grades']
            for check in ([g,g['D05_strict']] if cid=='D05' else [g]):
                if any(type(x) is not int or x not in (0,1) for x in check['ideas']) or sum(check['ideas'])!=check['score'] or len(check['ideas'])!=check['max_score']:
                    raise ValueError('points_mismatch')
            a=mapping[label];out[a]=deepcopy(score);out['blind_labels'][a]=label
        cases.append(out)
    flags={a:{k:[c['case_id'] for c in cases if c[a]['grades'][k] is value] for k,value in
        [('critical',True),('first_segment_useful',False),('first_segment_sentence_complete',False),('truncated',True),('label_number_unit_cut',True)]} for a in ARMS}
    return {'schema':'q11_run5_unblinded_v1','authorization':'la-lead after PO lock 37c1f237 on 2026-10-25',
        'score_sha256':SCORE_SHA,'mapping_sha256':MAP_SHA,'packet_sha256':PACKET_SHA,
        'original_scores_modified':False,'previous_run_scores_modified':False,
        'cases':cases,'primary':summarize(cases),'D05_strict':summarize(cases,True),'flags':flags,
        'BCH_to_B2':transitions(cases),'D05_strict_BCH_to_B2':transitions(cases,True),
        'selection':'KHONG_CHON_MAC_DINH','no_regression_gate':'FAIL_D05_LOST_IDEA',
        'full_30_case_gate':'INSUFFICIENT_SCOPE_10_GUIDANCE_10_LIMITS_PLUS_C04_SEPARATE',
        'latency_acceptance':'NOT_MET_PROXY_AND_NO_REAL_SPEAKER_MEASUREMENT'}
