"""Apply lead-authorized Q8 mapping to immutable PO scores; no regrading."""
from copy import deepcopy
import json
from .analyze_t570_run3 import sha

SCORE_SHA='5d865a90afd70b4e0c0bcbe9e0eb941c1cba178701cb4f7ed3d9e8eb900af86e'
MAP_SHA='60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078'
PACKET_SHA='1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca'
ARMS=('B','BC','BCH')


def summarize(cases, strict=False):
    out={}
    for suite in ('guidance','limits'):
        cs=[c for c in cases if c['suite']==suite];out[suite]={}
        for a in ARMS:
            rows=[(c[a]['D05_strict'] if strict and c['case_id']=='D05' else c[a]) for c in cs]
            out[suite][a]={'cases':len(cs),'passed':sum(r['case_pass'] is True for r in rows),
                'points':sum(r['points'] for r in rows),'max_points':sum(c[a]['max_points'] for c in cs),
                'failed_ids':[c['case_id'] for c,r in zip(cs,rows) if not r['case_pass']]}
    return out


def transition(cases, before, after, strict=False):
    rows=[]
    for c in cases:
        a,b=c[before],c[after]
        if strict and c['case_id']=='D05':a,b=a['D05_strict'],b['D05_strict']
        ia={i['index']:i for i in a['ideas']};ib={i['index']:i for i in b['ideas']}
        if set(ia)!=set(ib) or any(ia[k]['criterion']!=ib[k]['criterion'] for k in ia):
            raise ValueError('idea_identity_mismatch')
        rows.append({'case_id':c['case_id'],
            'lost_ideas':[{'index':k,'criterion':ia[k]['criterion']} for k in ia if ia[k]['score']==1 and ib[k]['score']==0],
            'gained_ideas':[{'index':k,'criterion':ia[k]['criterion']} for k in ia if ia[k]['score']==0 and ib[k]['score']==1],
            'pass_to_fail':a['case_pass'] is True and b['case_pass'] is False,
            'fail_to_pass':a['case_pass'] is False and b['case_pass'] is True,
            'new_truncated':c[before]['truncated'] is False and c[after]['truncated'] is True,
            'new_unhelpful_first':c[before]['first_segment_useful'] is True and c[after]['first_segment_useful'] is False})
    return rows


def derive(score_raw,map_raw,packet_raw):
    for raw,expected in ((score_raw,SCORE_SHA),(map_raw,MAP_SHA),(packet_raw,PACKET_SHA)):
        if sha(raw)!=expected:raise ValueError('locked_sha_mismatch')
    s,m,p=map(json.loads,(score_raw,map_raw,packet_raw))
    if not s['scores_locked']:raise ValueError('scores_not_locked')
    for k in ('packet_sha256','mapping_commitment_sha256'):
        if s[k] != {'packet_sha256':PACKET_SHA,'mapping_commitment_sha256':MAP_SHA}[k]:raise ValueError('source_binding_mismatch')
    for k in ('rubric_commit','rubric_sha256','cases_sha256','plan_sha256'):
        if s[k]!=p[k]:raise ValueError('source_binding_mismatch')
    if m['report_sha256']!=p['report_sha256']:raise ValueError('report_mismatch')
    mc={v['case_id']:v for v in m['pairs'].values()};pc={v['case_id']:v for v in p['cases']}
    if len(mc)!=20 or len(pc)!=20 or len(s['cases'])!=20 or {c['case_id'] for c in s['cases']}!=set(mc) or set(mc)!=set(pc):
        raise ValueError('case_set_mismatch')
    cases=[]
    for c in s['cases']:
        cid=c['case_id'];mapping=mc[cid];original=pc[cid]
        if {mapping[l] for l in ('P','Q','R')}!=set(ARMS):raise ValueError('invalid_permutation')
        out={k:deepcopy(c[k]) for k in ('case_id','suite','mode','profile','history_hash_equal','input_comparison')}
        out['blind_labels']={}
        for label in ('P','Q','R'):
            score=c[label];packet=original[label]
            # Every supplied input/output field must still match the blinded packet.
            for k,v in packet.items():
                if k!='grades' and score.get(k)!=v:raise ValueError('score_packet_row_mismatch:'+k)
            if score['answer_verbatim']!=packet['answer'] or score['answer_sha256']!=sha(packet['answer'].encode()):
                raise ValueError('answer_mismatch')
            if sum(i['score'] for i in score['ideas'])!=score['points']:raise ValueError('points_mismatch')
            a=mapping[label];out[a]=deepcopy(score);out['blind_labels'][a]=label
        cases.append(out)
    flags={a:{k:[c['case_id'] for c in cases if c[a][k] is value] for k,value in
        [('critical',True),('additional_major_error',True),('first_segment_useful',False),('truncated',True),('label_number_unit_cut',True),('markdown',True)]} for a in ARMS}
    return {'schema':'q8_unblinded_v1','authorization':'la-lead 2026-10-25 11:25',
        'score_sha256':SCORE_SHA,'mapping_sha256':MAP_SHA,'packet_sha256':PACKET_SHA,
        'original_scores_modified':False,'previous_run_scores_modified':False,
        'cases':cases,'primary':summarize(cases),'D05_strict':summarize(cases,True),'flags':flags,
        'transitions':{a+'_to_'+b:transition(cases,a,b) for a,b in [('B','BC'),('BC','BCH'),('B','BCH')]},
        'D05_strict_transitions':{a+'_to_'+b:transition(cases,a,b,True) for a,b in [('B','BC'),('BC','BCH'),('B','BCH')]},
        'selection':'KHONG_CHON_MAC_DINH','full_30_case_gate':'INSUFFICIENT_SCOPE_10_GUIDANCE_10_LIMITS',
        'latency_acceptance':'NOT_MET_PROXY_AND_NO_REAL_SPEAKER_MEASUREMENT'}
