"""Đọc nguồn mở nhãn đã track; không đọc private mapping data, không chấm lại."""
import gzip,hashlib,json,os,sys
from datetime import datetime
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa');blocked=[]
def audit(ev,args):
 bad=ev.startswith('socket.') or ev=='subprocess.Popen'
 if ev=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.fsdecode(args[0])).absolute();mode=args[1];flags=args[2] if len(args)>2 else 0
  bad=bad or p.name=='blind-mapping-private.json' or p.is_relative_to(Path.home()/'.config/shopaikey')
  writing=isinstance(mode,str) and any(x in mode for x in 'wax+') or isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
  bad=bad or writing and not p.is_relative_to(OWN)
 if bad:blocked.append(ev);raise RuntimeError('QA_forbidden_IO')
sys.addaudithook(audit)
S=ROOT/'server/brain/reviews/t570-run3-20261025';U=S/'unblinded';sha=lambda b:hashlib.sha256(b).hexdigest()
raws={k:(U/name).read_bytes() for k,name in [('score','scores-locked-original.json'),('mapping','mapping-revealed-original.json'),('derived','quality-derived.json')]}
s,m,d=(json.loads(raws[k]) for k in ('score','mapping','derived'));packet_raw=(S/'analysis/blind/packet.json').read_bytes();packet=json.loads(packet_raw);commit=json.loads((S/'analysis/blind/commitment.json').read_bytes());auth=json.loads((U/'authorization.json').read_bytes());checksums=json.loads((U/'SHA256.json').read_bytes())
assert sha(raws['score'])==auth['scores_sha256']==checksums['scores_sha256']==d['score_sha256']=='6f6ab38b179d106fe9772b713fc954e157247c10123fb80aa16421ddf6d05278'
assert sha(raws['mapping'])==commit['mapping_sha256']==s['mapping_commitment_sha256']==d['mapping_sha256']==auth['mapping_sha256']=='dbfd14e164d4f83a29c425bc5f2783070c29ae1b018b877b55b2bfb78e491ccd'
assert sha(packet_raw)==commit['packet_sha256']==s['packet_sha256']==d['packet_sha256']=='9964a94c94c900d5b37081fd8b73c6a19eb73fe22c2cedfe173c79d2a27e7c07'
assert s['scores_locked'] is True and s['mapping_opened'] is False
assert auth['authorized_by']=='la-lead' and auth['scope']=='apply locked scores; no score edits'
assert s['locked_at']<=auth['message_time']<=auth['opened_at']
for name,h in checksums['files'].items():assert sha((U/name).read_bytes())==h
rraw=gzip.decompress((S/'result.json.gz').read_bytes());r=json.loads(rraw)
assert sha(rraw)==m['report_sha256']==packet['report_sha256']=='59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361'
assert d['mapping_opened'] is True and d['original_scores_modified'] is False
raw={(x['pair'],x['arm']):x for x in r['results']};pidx={c['case_id']:c for c in packet['cases']};derived={c['case_id']:c for c in d['cases']}
assert len(s['cases'])==len(pidx)==len(derived)==len(m['pairs'])==30
rows={};meta={};deltas={};strict_loss=[]
for case in s['cases']:
 cid=case['case_id'];pair=case['pair'];mrow=m['pairs'][str(pair)];pub=pidx[cid];dd=derived[cid]
 assert mrow['case_id']==cid and {mrow['P'],mrow['Q']}=={'A','B'}
 meta[cid]=case;rows[cid]={}
 for label in ('P','Q'):
  a=mrow[label];x=case[label];rows[cid][a]=x;rr=raw[pair,a]
  assert dd[a]==x and dd['blind_labels'][a]==label
  assert x['source']==pub[label]['source'] and x['source_status']==pub[label]['status']==rr['status']
  assert x['answer_verbatim']==pub[label]['answer']==rr.get('answer')
  assert x['source']['row_sha256']==sha((json.dumps(rr,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
  assert x['source']['session_id']==rr.get('session_id') and x['source']['turn']==rr.get('turn')
  assert x['max_points']==len(x['ideas'])
  if x['points'] is not None:assert x['points']==sum(i['score'] for i in x['ideas'])
  else:assert all(i['score'] is None for i in x['ideas'])
 for key in ('case_id','pair','mode','suite','profile','history_hash_equal'):assert dd[key]==case[key]
 def diff(key=None):
  aa=rows[cid]['A'];bb=rows[cid]['B']
  if key:aa,bb=aa[key],bb[key]
  ia={i['criterion']:i['score'] for i in aa['ideas']};ib={i['criterion']:i['score'] for i in bb['ideas']}
  assert ia.keys()==ib.keys()
  return dict(A_has_B_loses=[k for k in ia if ia[k]==1 and ib[k]==0],A_lacks_B_gains=[k for k in ia if ia[k]==0 and ib[k]==1],unresolved=[k for k in ia if ia[k] is None or ib[k] is None])
 deltas[cid]=diff();assert dd['primary_delta']==deltas[cid]
 if cid=='D05':
  strict=diff('D05_strict');assert dd['D05_strict_delta']==strict
  if strict['A_has_B_loses']:strict_loss.append(cid)
 assert dd['both_delivered']==all(rows[cid][a]['source_status']=='DONE' for a in ('A','B'))
variants={}
for variant in ('primary','D05_strict','D01_count_only_sensitivity','D01_count_only_and_D05_strict'):
 variants[variant]={}
 for suite in ('guidance','limits'):
  ids=[cid for cid in rows if meta[cid]['suite']==suite];variants[variant][suite]={}
  for a in ('A','B'):
   vv=[]
   for cid in ids:
    x=rows[cid][a]
    if 'D05_strict' in variant and cid=='D05':v=x['D05_strict']
    elif 'D01_count_only' in variant and cid=='D01':v=x['D01_count_only_sensitivity']
    else:v=x
    vv.append((x,v))
   t=dict(planned_cases=len(ids),passed_cases=sum(v['case_pass'] is True for x,v in vv),failed_cases=sum(v['case_pass'] is False for x,v in vv),unassessed_cases=sum(v['case_pass'] is None for x,v in vv),known_points=sum(v['points'] for x,v in vv if v['points'] is not None),points_possible=sum(x['max_points'] for x,v in vv),unassessed_points=sum(x['max_points'] for x,v in vv if v['points'] is None),critical_true_cases=sum(x['critical'] is True for x,v in vv),critical_unknown_cases=sum(x['critical'] is None for x,v in vv),first_segment_not_useful=[cid for cid in ids if rows[cid][a]['first_segment_useful'] is False],truncated=[cid for cid in ids if rows[cid][a]['truncated'] is True])
   variants[variant][suite][a]=t
 assert variants[variant]==d[variant]
loss=[c for c in rows if deltas[c]['A_has_B_loses']];unresolved=[c for c in rows if deltas[c]['unresolved']]
assert loss==d['observed_primary_lost_cases']==[] and strict_loss==d['observed_D05_strict_lost_cases']==[]
assert unresolved==d['unresolved_preservation_cases']==['L02']
for key,test in [('case_regressions_observed',lambda a,b:a['case_pass'] is True and b['case_pass'] is False),('case_A_pass_B_unassessed',lambda a,b:a['case_pass'] is True and b['case_pass'] is None),('case_gains_end_to_end',lambda a,b:a['case_pass'] is False and b['case_pass'] is True)]:assert [c for c in rows if test(rows[c]['A'],rows[c]['B'])]==d[key]
complete=[c for c in rows if all(rows[c][a]['source_status']=='DONE' for a in ('A','B'))];matched=[c for c in complete if meta[c]['history_hash_equal'] is True]
assert len(complete)==d['both_delivered_pairs']==28 and len(matched)==d['matched_history_delivered_pairs']==25
l=rows['L02']['B'];assert l['points'] is None and l['case_pass'] is None and l['semantic_case_pass'] is None and all(i['score'] is None for i in l['ideas'])
n=rows['N05']['A'];assert n['points']==0 and n['case_pass'] is False and n['semantic_case_pass'] is None
assert d['gates']=={'B_guidance_at_least_18':True,'B_limits_all_10':False,'all_30_pairs_complete':False,'no_idea_loss_observed':True,'idea_preservation_fully_verified':False,'first_segment_useful_all_B':False,'quality_selection':'CHUA_DU_DE_CHON_B','product_default_change':False}
summary=dict(state='PASS_UNBLINDED_DERIVATION_NOT_ACCEPTANCE',at=datetime.now().astimezone().isoformat(timespec='seconds'),source='1f56a12e2162edf1e84f9395868baca51b2eb9aa',sha256={k:sha(v) for k,v in raws.items()},packet_sha256=sha(packet_raw),case_score_objects_preserved=60,summary_variants=variants,observed_lost_cases=loss,unresolved_preservation_cases=unresolved,both_delivered_pairs=len(complete),matched_history_delivered_pairs=len(matched),gates=d['gates'],private_data_mapping_read=False,blocked_attempts=blocked)
OUT.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items() if k!='summary_variants'},ensure_ascii=False))
