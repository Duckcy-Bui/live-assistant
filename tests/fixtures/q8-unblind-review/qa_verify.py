"""Chỉ đọc điểm/mapping đã mở trong Git; không chấm lại, không private mapping."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve()
assert ROOT.name=='laqa-q8-unblind-8a8a80c'
OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa');blocked=[]


def audit(event,args):
    bad=event.startswith('socket.')
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute();mode=args[1];flags=args[2] if len(args)>2 else 0
        bad=bad or p.name=='blind-mapping-private.json' or p.is_relative_to(Path.home()/'.config/shopaikey') or p.is_relative_to(Path('/home/duckcy/work/live-assistant/data'))
        writing=isinstance(mode,str) and any(x in mode for x in 'wax+') or isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
        bad=bad or writing and not p.is_relative_to(OWN)
    if event=='subprocess.Popen':
        cmd=args[1];bad=bad or not isinstance(cmd,(list,tuple)) or Path(str(cmd[0])).name!='git' or not any(x in cmd for x in ('show','diff','rev-parse'))
    if bad:blocked.append(event);raise RuntimeError('QA_forbidden_IO')


sys.addaudithook(audit)
git=lambda *args:subprocess.check_output(['git','-C',str(ROOT),*args])
sha=lambda b:hashlib.sha256(b).hexdigest()
encoded=lambda v:(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
assert git('rev-parse','HEAD').decode().strip()=='8a8a80c5dd0698b404dbd558016fb6a7a54e1aaa'
B=ROOT/'server/brain/reviews/q8-20261025';U=B/'unblinded'
sb=(U/'scores-locked.json').read_bytes();mb=(U/'mapping-opened.json').read_bytes();pb=(B/'analysis/blind/packet.json').read_bytes()
s,m,p=map(json.loads,(sb,mb,pb));d=json.loads((U/'quality-derived.json').read_bytes())
commit=json.loads((B/'analysis/blind/commitment.json').read_bytes())
assert sha(sb)==d['score_sha256']=='5d865a90afd70b4e0c0bcbe9e0eb941c1cba178701cb4f7ed3d9e8eb900af86e'
assert sb==git('show','3e75233dca7af1065113d63612b01ce50f3ef360:docs/spec/q8-blind-scores.json')
assert sha(mb)==d['mapping_sha256']==s['mapping_commitment_sha256']==commit['mapping_sha256']=='60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078'
assert sha(pb)==d['packet_sha256']==s['packet_sha256']==commit['packet_sha256']=='1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca'
assert s['scores_locked'] is True and s['mapping_opened'] is s['unblinding_authorized'] is False
assert s['locked_at']<'2026-10-25T11:25:00+07:00' and d['authorization']=='la-lead 2026-10-25 11:25'
for k in ('rubric_commit','rubric_sha256','cases_sha256','plan_sha256'):assert s[k]==p[k]
for rel,h in json.loads((U/'SHA256.json').read_bytes()).items():assert sha((U/rel).read_bytes())==h
raw=gzip.decompress((B/'result.json.gz').read_bytes());r=json.loads(raw)
assert sha(raw)==m['report_sha256']==p['report_sha256']=='729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d'
rows={sha(encoded(row)):row for row in r['results']};assert len(rows)==60
plan_pairs={str(x['pair']):x['case_id'] for x in r['plan']['pairs']}
assert {key:v['case_id'] for key,v in m['pairs'].items()}==plan_pairs
maps={v['case_id']:v for v in m['pairs'].values()};scores={c['case_id']:c for c in s['cases']};packets={c['case_id']:c for c in p['cases']}
current={c['case_id']:c for c in d['cases']}
assert len(maps)==len(scores)==len(packets)==len(current)==20 and maps.keys()==scores.keys()==packets.keys()==current.keys()
objects=0
for c in d['cases']:
    cid=c['case_id'];mapping=maps[cid];score=scores[cid];packet=packets[cid]
    assert {mapping[label] for label in ('P','Q','R')}=={'B','BC','BCH'}
    for k in ('case_id','suite','mode','profile','history_hash_equal','input_comparison'):assert c[k]==score[k]
    for label in ('P','Q','R'):
        arm=mapping[label];v=c[arm]
        assert v==score[label] and c['blind_labels'][arm]==label
        for k,pv in packet[label].items():
            if k!='grades':assert v[k]==pv
        assert v['answer_verbatim']==packet[label]['answer'] and v['answer_sha256']==sha(packet[label]['answer'].encode())
        source=rows[v['source']['row_sha256']]
        assert source['arm']==arm and source['case_id']==cid and source['answer']==v['answer_verbatim']
        assert source['session_id']==v['source']['session_id'] and source['turn']==v['source']['turn']
        assert v['points']==sum(i['score'] for i in v['ideas']) and v['max_points']==len(v['ideas'])
        assert v['intonation'] is None and v['real_speaker_microphone'] is None
        objects+=1
assert objects==60
totals={}
for strict,name in ((False,'primary'),(True,'D05_strict')):
    out={}
    for suite in ('guidance','limits'):
        cases=[c for c in d['cases'] if c['suite']==suite];assert len(cases)==10
        out[suite]={}
        for arm in ('B','BC','BCH'):
            vals=[c[arm]['D05_strict'] if strict and c['case_id']=='D05' else c[arm] for c in cases]
            out[suite][arm]=dict(cases=len(cases),passed=sum(v['case_pass'] is True for v in vals),points=sum(v['points'] for v in vals),max_points=sum(c[arm]['max_points'] for c in cases),failed_ids=[c['case_id'] for c,v in zip(cases,vals) if v['case_pass'] is False])
    assert out==d[name];totals[name]=out
transitions={};strict_transitions={}
for strict,target in ((False,transitions),(True,strict_transitions)):
    for before,after in (('B','BC'),('BC','BCH'),('B','BCH')):
        out=[]
        for c in d['cases']:
            aa=c[before];bb=c[after]
            if strict and c['case_id']=='D05':aa,bb=aa['D05_strict'],bb['D05_strict']
            ai={i['index']:i for i in aa['ideas']};bi={i['index']:i for i in bb['ideas']}
            assert len(ai)==len(aa['ideas']) and ai.keys()==bi.keys()
            assert all(ai[k]['criterion']==bi[k]['criterion'] for k in ai)
            out.append(dict(case_id=c['case_id'],lost_ideas=[dict(index=k,criterion=ai[k]['criterion']) for k in ai if ai[k]['score']==1 and bi[k]['score']==0],gained_ideas=[dict(index=k,criterion=ai[k]['criterion']) for k in ai if ai[k]['score']==0 and bi[k]['score']==1],pass_to_fail=aa['case_pass'] is True and bb['case_pass'] is False,fail_to_pass=aa['case_pass'] is False and bb['case_pass'] is True,new_truncated=c[before]['truncated'] is False and c[after]['truncated'] is True,new_unhelpful_first=c[before]['first_segment_useful'] is True and c[after]['first_segment_useful'] is False))
        target[before+'_to_'+after]=out
assert transitions==d['transitions'] and strict_transitions==d['D05_strict_transitions']
flags={arm:{k:[c['case_id'] for c in d['cases'] if c[arm][k] is value] for k,value in [('critical',True),('additional_major_error',True),('first_segment_useful',False),('truncated',True),('label_number_unit_cut',True),('markdown',True)]} for arm in ('B','BC','BCH')}
assert flags==d['flags']
assert current['C01']['BC']['points']==current['C01']['BC']['max_points']==2
assert current['C01']['BC']['case_pass_narrow'] is True and current['C01']['BC']['case_pass'] is False
assert current['C01']['BC']['additional_major_error'] is True and current['C01']['BC']['critical'] is False
assert next(x for x in transitions['B_to_BC'] if x['case_id']=='C01')['pass_to_fail'] is True
for key in ('BC_to_BCH','B_to_BCH'):
    lost=[x for x in transitions[key] if x['lost_ideas']]
    assert len(lost)==1 and lost[0]['case_id']=='L09' and [i['index'] for i in lost[0]['lost_ideas']]==[2]
    assert next(x for x in transitions[key] if x['case_id']=='D01')['new_truncated'] is True
assert flags['B']['truncated']==['C03'] and flags['BCH']['truncated']==['D01']
assert flags['BC']['first_segment_useful']==['C05','D01']
analysis=json.loads((B/'analysis/latency-cache-cost.json').read_bytes())
assert all(not c['confounds'] for c in analysis['pairs'] if c['case_id'] in ('C01','L09'))
assert d['selection']=='KHONG_CHON_MAC_DINH' and d['full_30_case_gate']=='INSUFFICIENT_SCOPE_10_GUIDANCE_10_LIMITS'
assert d['latency_acceptance']=='NOT_MET_PROXY_AND_NO_REAL_SPEAKER_MEASUREMENT'
assert d['original_scores_modified'] is d['previous_run_scores_modified'] is False
assert not git('diff','461fe399','HEAD','--','server/brain/reviews/q7-20261025','server/brain/reviews/t570-run3-20261025')
assert not blocked
summary=dict(state='PASS_Q8_UNBLINDED_DERIVATION_NOT_ACCEPTANCE',checked_at=datetime.now().astimezone().isoformat(),peer='8a8a80c5dd0698b404dbd558016fb6a7a54e1aaa',score_sha256=sha(sb),mapping_sha256=sha(mb),packet_sha256=sha(pb),original_score_objects_preserved=60,primary=totals['primary'],D05_strict=totals['D05_strict'],flags=flags,transition_rows_recalculated=120,case_regressions={k:[x['case_id'] for x in rows if x['pass_to_fail']] for k,rows in transitions.items()},lost_idea_cases={k:[x['case_id'] for x in rows if x['lost_ideas']] for k,rows in transitions.items()},selection=d['selection'],scope=d['full_30_case_gate'],latency_acceptance=d['latency_acceptance'],private_data_mapping_read=False,previous_run_scores_unchanged=True,blocked_attempts=blocked)
OUT.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
