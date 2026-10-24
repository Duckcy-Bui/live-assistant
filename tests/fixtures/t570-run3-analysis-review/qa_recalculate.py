"""QA artifact-only: độc lập phép tính; cấm mapping thật/key/network/main writes."""
import collections,csv,gzip,hashlib,io,json,math,os,statistics,sys,re,struct
from datetime import datetime
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve()
OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa');MAIN=Path('/home/duckcy/work/live-assistant');blocked=[]
def audit(ev,args):
 bad=ev.startswith('socket.') and ev not in ('socket.__new__',)
 if ev=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.fsdecode(args[0])).absolute()
  bad=bad or p.name=='blind-mapping-private.json' or p.is_relative_to(Path.home()/'.config/shopaikey')
  mode=args[1];flags=args[2] if len(args)>2 else 0
  write=isinstance(mode,str) and any(x in mode for x in 'wax+') or isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
  bad=bad or write and not p.is_relative_to(OWN)
 if ev=='subprocess.Popen':bad=True
 if bad:blocked.append(ev);raise RuntimeError('QA_forbidden_IO')
sys.addaudithook(audit)
S=ROOT/'server/brain/reviews/t570-run3-20261025';sha=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress((S/'result.json.gz').read_bytes());r=json.loads(raw);stored=json.loads((S/'analysis/latency.json').read_bytes());packetraw=(S/'analysis/blind/packet.json').read_bytes();packet=json.loads(packetraw);commit=json.loads((S/'analysis/blind/commitment.json').read_bytes());manifest=json.loads((S/'manifest.json').read_bytes())
assert sha(raw)==manifest['original_report_sha256']=='59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361'
assert len(raw)==manifest['original_report_bytes']
for n,v in manifest['files'].items():
 p=S/n;assert p.is_relative_to(S) and p.name!='blind-mapping-private.json'
 b=p.read_bytes();assert sha(b)==v['sha256'] and len(b)==v['bytes']
assert len(manifest['files'])==45
metrics=('final_to_first_text_ms','request_to_first_text_ms','text_to_segment_ms','final_to_tts_ms','final_to_playback_proxy_ms')
rows={(x['pair'],x['arm']):x for x in r['results']};assert len(rows)==len(r['results'])==60
ends={x['attempt_id']:x for x in r['attempt_trace'] if x['type']=='attempt_end'}
payloads={x['attempt_id']:x for x in r['request_payloads']}
selections={x['attempt_id']:x for x in r['attempt_trace'] if x['type']=='attempt_selected'}
tele=[e for batch in r['telemetry'] for e in batch['events']]
computed={};joins={};confounds={};excluded=[]
for p in r['plan']['pairs']:
 pair=p['pair'];confounds[pair]=[]
 for arm in ('A','B'):
  x=rows[pair,arm]
  if x['status']!='DONE':continue
  t=x['timing'];sid=x['session_id'];turn=x['turn']
  first=[e for e in tele if e.get('session_id')==sid and e.get('turn_id')==turn and e['ev']=='segment' and not e.get('skipped_empty') and e['t_ms']==t['first_sentence_ready_ms']]
  assert len(first)==1;f=first[0];rid=f['winner_attempt_id'];end=ends[rid];pay=payloads[rid];sel=selections[rid]
  assert len([e for e in r['attempt_trace'] if e['type']=='attempt_end' and e['attempt_id']==rid])==1
  assert pay['session_id']==end['session_id']==sel['session_id']==sid
  assert end['turn']==sel['turn']==turn and end['revision']==sel['revision']==f['revision']
  assert all(v=='played' for v in x['seg_status'])
  vals=[t[k] for k in ('turn_final_ms','llm_first_text_ms','first_sentence_ready_ms','tts_first_byte_ms','playback_start_ms')]+[end['ttft_ms']]
  assert all(type(v) in (int,float) and math.isfinite(v) for v in vals)
  computed[pair,arm]=dict(zip(metrics,(t['llm_first_text_ms']-t['turn_final_ms'],end['ttft_ms'],t['first_sentence_ready_ms']-t['llm_first_text_ms'],t['tts_first_byte_ms']-t['turn_final_ms'],t['playback_start_ms']-t['turn_final_ms'])))
  joins[pair,arm]=(f,pay)
 if any(rows[pair,a]['status']!='DONE' for a in ('A','B')):excluded.append(p['case_id']);continue
 a,b=rows[pair,'A'],rows[pair,'B']
 if a['stt']!=b['stt']:confounds[pair].append('transcript_mismatch')
 for key in ('model','image_sha256','history_sha256','prompt_sha256'):
  if joins[pair,'A'][1][key]!=joins[pair,'B'][1][key]:confounds[pair].append(key+'_mismatch')
 if a.get('actual_setup')!=b.get('actual_setup'):confounds[pair].append('actual_setup_mismatch')
assert excluded==['N05','L02']
def q(v):
 v=sorted(v);return dict(n=len(v),p50=statistics.median(v) if v else None,p90=v[(9*len(v)+9)//10-1] if v else None,max=max(v) if v else None)
groups={};stats_checked=0
for cohort in ('both_DONE','matched_provenance'):
 groups[cohort]={}
 for group in ('guidance/key','guidance/silence','limits/key','all/key','all/all'):
  suite,mode=group.split('/');planned=[p for p in r['plan']['pairs'] if (suite=='all' or p['suite']==suite) and (mode=='all' or p['mode']==mode)]
  used=[p for p in planned if p['case_id'] not in excluded and (cohort=='both_DONE' or not confounds[p['pair']])]
  g=dict(planned_pairs=len(planned),used_pairs=len(used),excluded_case_ids=[p['case_id'] for p in planned if p not in used])
  for arm in ('A','B','B_minus_A'):
   g[arm]={}
   for m in metrics:
    v=[computed[p['pair'],arm][m] if arm!='B_minus_A' else computed[p['pair'],'B'][m]-computed[p['pair'],'A'][m] for p in used]
    g[arm][m]=q(v);stats_checked+=1
   if arm!='B_minus_A':
    count=sum(computed[p['pair'],arm]['final_to_tts_ms']<=3500 for p in used)
    g[arm]['within_3500_proxy']=dict(passed=count,observed_pairs=len(used),planned_pairs=len(planned),observed_rate=count/len(used) if used else None,planned_rate=count/len(planned) if planned else None)
  groups[cohort][group]=g
assert groups==stored['groups']
for p in stored['pairs']:
 if p['case_id'] in excluded:assert p['metrics'] is None and p['excluded']=='FAILED_or_UNRUN';continue
 assert p['confounds']==confounds[p['pair']]
 for a in ('A','B'):assert p['metrics'][a]==computed[p['pair'],a]
 assert p['metrics']['B_minus_A']=={m:computed[p['pair'],'B'][m]-computed[p['pair'],'A'][m] for m in metrics}
cs=list(csv.DictReader((S/'analysis/latency.csv').open()));assert len(cs)==60
for row in cs:
 for m in metrics:
  assert row[m]=='' if row['excluded'] else float(row[m])==computed[int(row['pair']),row['arm']][m]
assert commit['mapping_sha256']==packet['mapping_commitment_sha256']=='dbfd14e164d4f83a29c425bc5f2783070c29ae1b018b877b55b2bfb78e491ccd'
assert commit['packet_sha256']==sha(packetraw)=='9964a94c94c900d5b37081fd8b73c6a19eb73fe22c2cedfe173c79d2a27e7c07'
assert commit['report_sha256']==packet['report_sha256']==sha(raw) and commit['release_only_after_PO_score_SHA'] is True
assert packet['plan_sha256']==r['plan']['sha256'] and packet['scores_locked'] is False and packet['quality_gate']=='UNASSESSED'
assert packet['rubric_sha256']==sha((ROOT/'docs/spec/t5.70-quality-rubric.md').read_bytes())
assert packet['cases_sha256']==sha((ROOT/'tests/fixtures/g2/cases.json').read_bytes())
for name,v in packet['fixture_png_sources'].items():assert sha((S/'analysis/blind'/v['path']).read_bytes())==v['sha256']
forbidden={'arm','order','timing','stream_id','system_sha256','prompt_sha256','cost','vnd','at_ms','t_ms','t_mono_ns','started_at','finished_at','case_started_ms','case_finished_ms','t_send_ms'}
def checkkeys(v):
 if isinstance(v,dict):
  assert not forbidden.intersection(v)
  for child in v.values():checkkeys(child)
 elif isinstance(v,list):
  for x in v:checkkeys(x)
checkkeys(packet)
assert len(packet['cases'])==30 and [x['case_id'] for x in packet['cases']]==sorted(x['case_id'] for x in packet['cases'])
# Xác minh byte nội dung/metadata theo hash nguồn, không tạo/ghi lại mapping P/Q.
source={sha((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()):x for x in r['results']}
for item in packet['cases']:
 seen=set()
 for label in ('P','Q'):
  entry=item[label];x=source[entry['source']['row_sha256']]
  assert x['pair']==item['pair'];seen.add(x['source'] if 'source' in x else x['session_id'])
  assert entry['answer']==x.get('answer') and entry['stt']==x.get('stt') and entry['source']['session_id']==x.get('session_id') and entry['source']['turn']==x.get('turn')
  assert len(entry.get('answer') or '')==len(x.get('answer') or '')
  assert all(v is None for v in entry['grades'].values())
  for key in ('status','question','model','image','fixture_setup','actual_setup','with_frame','reason','unrun_reason','sentences_total','sentences_played','seg_status','failed_segs','unplayed_segs','interrupted'):
    assert entry[key]==x.get(key)
  contexts=[{k:pre.get(k) for k in ('question','stt','answer','image','turn','status','error','actual_setup')} for pre in r['prelude_results'] if pre.get('session_id')==x.get('session_id')]
  assert entry['history_context']==contexts
  if x['status']=='DONE':
    first,pay=joins[x['pair'],x['arm']]
    assert entry['first_segment']=={k:first.get(k) for k in ('piece','seg','raw','say')}
    segments=[e for e in tele if e.get('session_id')==x['session_id'] and e.get('turn_id')==x['turn'] and e['ev']=='segment' and e['stream_id']==first['stream_id']]
    assert entry['segments']==[{k:e.get(k) for k in ('piece','seg','raw','say','skipped_empty')} for e in segments]
  else:assert entry['segments']==[] and entry['first_segment'] is None
 assert len(seen)==2
assert not any('blind-mapping-private' in n for n in manifest['files'])
# Markdown phải đúng cùng60object, không thêm nhãn ẩn ở bản người chấm đọc.
md=(S/'analysis/blind/packet.md').read_text()
blocks=re.findall(r'```json\n(.*?)\n```',md,re.S)
assert [json.loads(b) for b in blocks]==[c[label] for c in packet['cases'] for label in ('P','Q')]
side_assignments=[];order_assignments=[]
for c in packet['cases']:
  pr=source[c['P']['source']['row_sha256']]
  side_assignments.append(pr['arm'])
  order_assignments.append(pr['arm']==next(p for p in r['plan']['pairs'] if p['pair']==c['pair'])['order'][0])
  for label in ('P','Q'):
    v=c[label]['source']
    if v['session_id'] is not None:assert re.fullmatch(r's_[0-9a-f]{16}',v['session_id'])
    for rid in v['attempt_ids']:assert re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',rid)
assert set(side_assignments)=={'A','B'} and set(order_assignments)=={True,False}
# Không lưu map suy ra; không mở private file. Metadata PNG không mang chuỗi phụ.
png_count=0
for p in (S/'analysis/blind/images').iterdir():
  b=p.read_bytes();assert b[:8]==b'\x89PNG\r\n\x1a\n';i=8
  while i<len(b):
    size=struct.unpack('>I',b[i:i+4])[0];kind=b[i+4:i+8]
    assert kind in (b'IHDR',b'IDAT',b'IEND');i+=12+size
  assert i==len(b);png_count+=1

result=dict(state='ARTIFACT_RECALCULATION_PASS_NOT_ACCEPTANCE',checked_at=datetime.now().astimezone().isoformat(timespec='seconds'),source='2532f11f6f6ba4259c9d251ab61885a7c5dccf1c',raw_sha256=sha(raw),manifest_files_verified=len(manifest['files']),statistics_cells_verified=stats_checked,excluded=excluded,confounded=[p['case_id'] for p in r['plan']['pairs'] if confounds[p['pair']]],groups=groups,packet_sha256=sha(packetraw),mapping_commitment_sha256=commit['mapping_sha256'],markdown_json_blocks_verified=len(blocks),PNG_without_extra_metadata=png_count,P_not_fixed_arm=True,P_not_fixed_runtime_order=True,actual_private_mapping_opened=False,private_mapping_digest_independently_verified=False,blind_scope='explicit metadata keys/order checked; semantic style/length cannot be guaranteed blind',blocked_attempts=blocked)
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='groups'},ensure_ascii=False))
