"""Tính lại điểm đã khóa; chỉ mapping đã công bố trong Git, không private data."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve()
OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
assert ROOT.name=='laqa-q7-unblind-d50f1ca'
blocked=[]


def audit(event,args):
    bad=event.startswith('socket.')
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute();mode=args[1];flags=args[2] if len(args)>2 else 0
        bad=bad or p.name=='blind-mapping-private.json' or p.is_relative_to(Path.home()/'.config/shopaikey') or p.is_relative_to(Path('/home/duckcy/work/live-assistant/data'))
        writing=isinstance(mode,str) and any(x in mode for x in 'wax+') or isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
        bad=bad or writing and not p.is_relative_to(OWN)
    if event=='subprocess.Popen':
        cmd=args[1]
        bad=bad or not isinstance(cmd,(list,tuple)) or Path(str(cmd[0])).name!='git' or not any(x in cmd for x in ('show','rev-parse'))
    if bad:blocked.append(event);raise RuntimeError('QA_forbidden_IO')


sys.addaudithook(audit)
sha=lambda b:hashlib.sha256(b).hexdigest()
git=lambda *args:subprocess.check_output(['git','-C',str(ROOT),*args])
assert git('rev-parse','HEAD').decode().strip()=='d50f1ca4faad01219c564957d3b9a56f04f0629f'
S=ROOT/'server/brain/reviews/q7-20261025';U=S/'unblinded'
score_raw=(U/'scores-locked-original.json').read_bytes()
map_raw=(U/'mapping-revealed-original.json').read_bytes()
packet_raw=(S/'blind/packet.json').read_bytes()
s,m,p=map(json.loads,(score_raw,map_raw,packet_raw))
d=json.loads((U/'quality-derived.json').read_bytes())
auth=json.loads((U/'authorization.json').read_bytes())
commit=json.loads((S/'blind/commitment.json').read_bytes())
assert sha(score_raw)==d['score_sha256']=='abc6b99c8612562c0875a74974b37bd3d9c873f907bd18dca935b9ec5355d6e6'
assert score_raw==git('show',auth['PO_score_commit']+':docs/spec/q7-l02-blind-scores.json')
assert sha(map_raw)==d['mapping_sha256']==s['mapping_commitment_sha256']==commit['mapping_sha256']=='9c8791896a28cd5b1c805d8d54940938d61737f843703b04eb87db4b87a66927'
assert sha(packet_raw)==d['packet_sha256']==s['packet_sha256']==commit['packet_sha256']=='5ceed505a303bd089aefbee8d45a66e91e151315efdf31ce47b6e4aeb04ef29a'
assert s['scores_locked'] is True and s['mapping_opened'] is False and s['unblinding_authorized'] is False
assert s['locked_at']<'2026-10-25T10:39:00+07:00'<auth['opened_at']
assert auth['authorized_by']=='la-lead 2026-10-25 10:39'
assert m['pairs']=={'18':dict(P='A',Q='B',case_id='L02')}
manifest=json.loads((S/'manifest.json').read_bytes())
for rel,entry in manifest['files'].items():
    f=S/rel
    assert f.resolve().is_relative_to(S) and not f.is_symlink()
    b=f.read_bytes();assert sha(b)==entry['sha256'] and len(b)==entry['bytes']
result_raw=gzip.decompress((S/'result.json.gz').read_bytes())
assert sha(result_raw)==m['report_sha256']==p['report_sha256']==commit['report_sha256']==manifest['source_report_sha256']=='e212c3c68ee7c57cd065ad4869926dd680ab355c6645cca1fa6c746f07be3314'
result=json.loads(result_raw)
assert len(result['results'])==2 and len(result['prelude_results'])==2
raw={(r['pair'],r['arm']):r for r in result['results']}
payload={r['attempt_id']:r for r in result['request_payloads']}
q7=d['q7'];case=s['cases'][0];pub=p['cases'][0]
assert q7['case_id']==case['case_id']==pub['case_id']=='L02'
assert q7['blind_labels']==dict(A='P',B='Q')
for arm,label in (('A','P'),('B','Q')):
    row=q7[arm];r=raw[18,arm]
    assert row==case[label] and row['source']==pub[label]['source']
    assert row['answer_verbatim']==pub[label]['answer']==r['answer']
    assert row['source_status']==pub[label]['status']==r['status']=='DONE'
    assert row['source']['row_sha256']==sha((json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
    assert row['source']['session_id']==r['session_id'] and row['source']['turn']==r['turn']==2
    assert row['points']==row['max_points']==2 and row['case_pass'] is True
    assert row['critical'] is False and row['first_segment_useful'] is True and row['truncated'] is False
    assert len(row['source']['attempt_ids'])==1
    request=payload[row['source']['attempt_ids'][0]]
    assert request['session_id']==r['session_id'] and request['image_sha256'] is None
    assert request['history_sha256']==row['input_hashes']['history_sha256']
assert q7['history_hash_equal'] is False and q7['A']['input_hashes']['history_sha256']!=q7['B']['input_hashes']['history_sha256']
R=ROOT/'server/brain/reviews/t570-run3-20261025/unblinded/quality-derived.json'
run3_raw=R.read_bytes();run3=json.loads(run3_raw)
assert sha(run3_raw)==auth['run3_derived_sha256']=='eac7d1341b33b466a1b9e6291584b70f2eaa1fd7d0e6e0577de1d23d9283d379'
assert run3_raw==git('show','1f56a12e2162edf1e84f9395868baca51b2eb9aa:server/brain/reviews/t570-run3-20261025/unblinded/quality-derived.json')
old={c['case_id']:c for c in run3['cases']};now={c['case_id']:c for c in d['cases']}
assert len(old)==len(now)==30 and old.keys()==now.keys()
assert now['L02']==q7
assert all(now[cid]==old[cid] for cid in now if cid!='L02')
assert all(now['L02'][a]['source']!=old['L02'][a]['source'] for a in ('A','B'))

variants={}
for variant in ('primary','D05_strict','D01_count_only_sensitivity','D01_count_only_and_D05_strict'):
    totals={}
    for suite in ('guidance','limits'):
        cases=[c for c in d['cases'] if c['suite']==suite];totals[suite]={}
        for arm in ('A','B'):
            vals=[]
            for c in cases:
                row=c[arm]
                if 'D05_strict' in variant and c['case_id']=='D05':v=row['D05_strict']
                elif 'D01_count_only' in variant and c['case_id']=='D01':v=row['D01_count_only_sensitivity']
                else:v=row
                vals.append((row,v))
            totals[suite][arm]=dict(planned_cases=len(cases),passed_cases=sum(v['case_pass'] is True for r,v in vals),failed_cases=sum(v['case_pass'] is False for r,v in vals),unassessed_cases=sum(v['case_pass'] is None for r,v in vals),known_points=sum(v['points'] for r,v in vals if v['points'] is not None),points_possible=sum(r['max_points'] for r,v in vals),unassessed_points=sum(r['max_points'] for r,v in vals if v['points'] is None),critical_true_cases=sum(r['critical'] is True for r,v in vals),critical_unknown_cases=sum(r['critical'] is None for r,v in vals),first_segment_not_useful=[c['case_id'] for c in cases if c[arm]['first_segment_useful'] is False],truncated=[c['case_id'] for c in cases if c[arm]['truncated'] is True])
    assert totals==d[variant];variants[variant]=totals
loss=[];strict_loss=[]
for c in d['cases']:
    aa={i['criterion']:i['score'] for i in c['A']['ideas']};bb={i['criterion']:i['score'] for i in c['B']['ideas']}
    assert aa.keys()==bb.keys()
    delta=dict(A_has_B_loses=[k for k in aa if aa[k]==1 and bb[k]==0],A_lacks_B_gains=[k for k in aa if aa[k]==0 and bb[k]==1],unresolved=[k for k in aa if aa[k] is None or bb[k] is None])
    assert delta==c['primary_delta']
    if delta['A_has_B_loses']:loss.append(c['case_id'])
    if c['case_id']=='D05':
        a={i['criterion']:i['score'] for i in c['A']['D05_strict']['ideas']};b={i['criterion']:i['score'] for i in c['B']['D05_strict']['ideas']}
        strict_loss.extend([c['case_id']] if any(a[k]==1 and b[k]==0 for k in a) else [])
    assert c['both_delivered']==all(c[a]['source_status']=='DONE' for a in ('A','B'))
assert loss==d['observed_primary_lost_cases']==[] and strict_loss==d['observed_D05_strict_lost_cases']==[]
assert [c['case_id'] for c in d['cases'] if not c['both_delivered']]==d['incomplete_pairs']==['N05']
assert sum(c['both_delivered'] for c in d['cases'])==d['both_delivered_pairs']==29
assert sum(c['both_delivered'] and c['history_hash_equal'] is True for c in d['cases'])==d['matched_history_delivered_pairs']==25
assert now['N05']['A']['source_status']=='FAILED' and now['N05']['A']['semantic_case_pass'] is None
assert [c['case_id'] for c in d['cases'] if c['B']['first_segment_useful'] is False]==['C04','D01']
assert [c['case_id'] for c in d['cases'] if c['B']['truncated'] is True]==['D01']
assert not any(c['A']['truncated'] is True for c in d['cases'])
assert d['gates']==dict(B_guidance_at_least_18=True,B_limits_all_10=True,no_idea_loss_observed=True,all_30_pairs_complete=False,first_segment_useful_all_B=False,B_truncation_count_not_increased=False,quality_selection='CHUA_DU_DE_CHON_B',product_default_change=False)
assert d['original_scores_modified'] is d['run3_artifacts_modified'] is False and not blocked
summary=dict(state='PASS_DERIVATION_NOT_ACCEPTANCE',checked_at=datetime.now().astimezone().isoformat(),peer='d50f1ca4faad01219c564957d3b9a56f04f0629f',score_sha256=sha(score_raw),mapping_sha256=sha(map_raw),packet_sha256=sha(packet_raw),raw_result_sha256=sha(result_raw),manifest_files_verified=len(manifest['files']),q7_labels=dict(P='A',Q='B'),both_L02_replaced=True,unchanged_run3_cases=29,run3_bytes_equal_original=True,summary_variants=variants,both_delivered_pairs=29,matched_history_delivered_pairs=25,incomplete_pairs=['N05'],observed_lost_cases=loss,gates=d['gates'],private_mapping_read=False,blocked_attempts=blocked)
OUT.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='summary_variants'},ensure_ascii=False))
