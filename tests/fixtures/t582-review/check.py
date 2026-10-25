"""QA T5.82: reconstruct pinned delta times independently, no model/audio/network."""
import csv,gzip,hashlib,io,json,math,statistics,subprocess,sys,unicodedata,re
from pathlib import Path
ROOT=Path.cwd();D=ROOT/'docs/spike/t5.82-first-chunk-20261025'
sys.path.insert(0,str(ROOT))
from server.voice.spike import t582_chunk_replay as R
from server.voice.textnorm import SentenceSplitter,for_tts

def sha(b):return hashlib.sha256(b).hexdigest()
def unique(xs):
 assert len(xs)==1, len(xs)
 return xs[0]
def distribution(v):
 v=sorted(v)
 return {'n':len(v),'p50':statistics.median(v),'p90':v[math.ceil(len(v)*.9)-1],'max':max(v)}
def replay(ds,end,threshold,any_comma):
 sp=SentenceSplitter(threshold,first_max_chars=60,any_comma=any_comma)
 for d in ds:
  for raw in sp.feed(d['text']):
   say=for_tts(raw)
   if say:return raw,say,d['t_ms']
 for raw in sp.flush():
  say=for_tts(raw)
  if say:return raw,say,end
 raise AssertionError('no speech')

saved=json.loads(gzip.decompress((D/'replay.json.gz').read_bytes()))
assert sha(gzip.decompress((D/'replay.json.gz').read_bytes()))=='b5da38e4d375649f812d4a56e079f1838839a582222834663b422f56e0ecf27a'
for f,h in json.loads((D/'SHA256.json').read_text()).items():assert sha((D/f).read_bytes())==h,f
assert R.build()==saved,'byte-derived JSON rebuild mismatch'
rows=saved['rows'];assert len(rows)==472
index={(r['source'],r['provider_arm'],r['case_id'],r['splitter_arm']):r for r in rows}
assert len(index)==472
baselines=0;excluded=[];maxerror=0;changed=set();source_heads={}
for source,(ref,path,h) in R.SOURCES.items():
 raw=gzip.decompress(subprocess.check_output(['git','show',ref+':'+path]));assert sha(raw)==h
 report=json.loads(raw);plan=report['plan'];source_heads[source]=plan['measurement_revision']
 for row in report['results']:
  if row['status']!='DONE':
   excluded.append((source,row['case_id'],row['arm'],row['status']));continue
  baselines+=1;t=row['timing'];sid=row['session_id'];turn=row['turn']
  events=[e for b in report['telemetry'] for e in b['events'] if e.get('session_id')==sid and e.get('turn_id')==turn]
  first=unique([e for e in events if e['ev']=='segment' and not e.get('skipped_empty') and e['t_ms']==t['first_sentence_ready_ms']])
  rid=first['winner_attempt_id'];stream=first['stream_id']
  payload=unique([p for p in report['request_payloads'] if p['attempt_id']==rid]);assert payload['session_id']==sid
  selected=unique([e for e in report['attempt_trace'] if e['type']=='attempt_selected' and e['attempt_id']==rid]);assert selected['turn']==turn and selected['revision']==first['revision']
  unique([e for e in report['attempt_trace'] if e['type']=='attempt_end' and e['attempt_id']==rid])
  ev=[e for e in events if e.get('stream_id')==stream]
  ds=sorted([e for e in ev if e['ev']=='delta'],key=lambda e:e['offset']);pos=0
  for d in ds:assert d['offset']==pos;pos+=len(d['text'])
  assert all(a['t_ms']<=b['t_ms'] for a,b in zip(ds,ds[1:]))
  end=unique([e['t_ms'] for e in ev if e['ev']=='end']);assert end>=ds[-1]['t_ms']
  base=replay(ds,end,25,plan['first_clause_any_comma']);assert base[:2]==(first['raw'],first['say'])
  error=abs(base[2]-first['t_ms']);maxerror=max(maxerror,error);assert error<1
  for arm,threshold in [('comma25',25),('comma20',20),('comma15',15)]:
   raw,say,ready=replay(ds,end,threshold,plan['first_clause_any_comma']);r=index[source,row['arm'],row['case_id'],arm]
   gain=base[2]-ready
   assert r['say']==say and r['raw_sha256']==sha(raw.encode())
   assert r['session_id']==sid and r['turn']==turn and r['winner_attempt_id']==rid and r['stream_id']==stream
   assert r['saved_ms']==gain and r['changed_prefix']==(say!=base[1])
   assert r['baseline_ready_error_ms']==error
   assert r['observed_text_to_segment_ms']==t['first_sentence_ready_ms']-t['llm_first_text_ms']
   assert r['estimated_text_to_segment_ms']==r['observed_text_to_segment_ms']-gain
   assert r['observed_final_to_tts_ms']==t['tts_first_byte_ms']-t['turn_final_ms']
   assert r['estimated_final_to_tts_ms']==r['observed_final_to_tts_ms']-gain
   if r['changed_prefix']:changed.add((source,row['arm'],row['case_id']))
  phrase=index[source,row['arm'],row['case_id'],'phrase'];assert phrase['saved_ms']==0 and phrase['say']==base[1]
assert baselines==118 and sorted(excluded)==[('run3','L02','B','UNRUN'),('run3','N05','A','FAILED')]
assert saved['baseline_max_error_ms']==maxerror
# Every distribution/paired gain and CSV value, not just aggregate medians.
groups={}
for name,group in saved['summary'].items():
 source,provider,mode=name.split('/');groups[name]={}
 for arm,g in group.items():
  rs=[r for r in rows if (r['source'],r['provider_arm'],r['mode'],r['splitter_arm'])==(source,provider,mode,arm)]
  for out,field in [('observed_text_to_segment_ms','observed_text_to_segment_ms'),('estimated_text_to_segment_ms','estimated_text_to_segment_ms'),('paired_saved_ms','saved_ms'),('first_chars','chars'),('first_words','words'),('estimated_final_to_tts_ms','estimated_final_to_tts_ms')]:assert g[out]==distribution([r[field] for r in rs]),(name,arm,out)
  assert g['n']==len(rs) and g['faster_cases']==sum(r['saved_ms']>1 for r in rs)
  assert g['changed_prefixes']==sum(r['changed_prefix'] for r in rs)
  assert g['estimated_le3500']==sum(r['estimated_final_to_tts_ms']<=3500 for r in rs)
  groups[name][arm]={'n':len(rs),'p50':g['estimated_text_to_segment_ms']['p50'],'paired_saved_p50':g['paired_saved_ms']['p50'],'le3500':g['estimated_le3500']}
  assert g['paired_saved_ms']['p50']==0
csvrows=list(csv.DictReader(io.StringIO((D/'per-case.csv').read_text())))
assert len(csvrows)==len(rows)
for cr,r in zip(csvrows,rows):assert cr=={k:str(v) for k,v in r.items()}
corpus=json.loads((D/'quality-corpus.json').read_text());assert corpus==saved['quality_corpus']
selected={r['segment_id'] for r in rows if (r['source'],r['provider_arm'],r['case_id']) in changed}
assert len(changed)==12 and len(selected)==len(corpus)==23
assert selected=={r['id'] for r in corpus}
assert len({r['id'] for r in corpus})==23
byid={r['id']:r for r in corpus}
for r in corpus:assert sha(r['text'].encode())==r['sha256'] and r['sha256'].startswith(r['id'])
quality=json.loads((D/'quality.json').read_text());synth=json.loads((D/'synth.json').read_text());assert quality['complete'] and synth['complete']
assert quality['stt_prompt'] is None and quality['warmup_decodes']==synth['warmup_synths']==0
q=quality['rows'];s=synth['rows'];assert len(q)==len(s)==23
assert [r['id'] for r in q]==[r['id'] for r in s]==[r['id'] for r in corpus]
assert [r['id'] for r in s if r['cold_first']]==[corpus[0]['id']]
si={r['id']:r for r in s}
for r in q:
 ref=byid[r['id']]['text'];n=len(re.sub(r'[^\w\s]|_',' ',unicodedata.normalize('NFC',ref).lower()).split())
 assert r['n']==n and r['errors']==r['s']+r['d']+r['i'] and r['wer']==r['errors']/n
 assert r['chars']==len(ref) and r['words']==len(ref.split())
 assert not r['rejected'] and r['audio_ms']==si[r['id']]['audio_ms']
 assert set(r)=={'id','n','s','d','i','errors','wer','rejected','rule','chars','words','audio_ms','stt_ms'}
 assert si[r['id']]['pcm_samples']/24000*1000==r['audio_ms'] and si[r['id']]['sample_rate']==24000
aggregates={}
for label,predicate in [('all',lambda r:True),('short_le24',lambda r:r['chars']<=24),('long_gt24',lambda r:r['chars']>24)]:
 rs=[r for r in q if predicate(r)];n=sum(r['n'] for r in rs);errors=sum(r['errors'] for r in rs)
 a={'samples':len(rs),'n':n,'errors':errors,'wer':errors/n,'rejected':sum(bool(r['rejected']) for r in rs)}
 assert a==quality[label];aggregates[label]=a
assert [(aggregates[k]['n'],aggregates[k]['errors']) for k in ['all','short_le24','long_gt24']]==[(195,17),(53,4),(142,13)]
for phase in ['synth','stt']:
 done=json.loads((D/(phase+'-done.json')).read_text());assert done['complete'] and done['replay_sha256']==sha(gzip.decompress((D/'replay.json.gz').read_bytes()))
assert json.loads((D/'synth-done.json').read_text())['finished']<json.loads((D/'stt-done.json').read_text())['finished']
post=json.loads((D/'post-clean.json').read_text());assert post['compute_processes']==post['ports_8770_8771_18770']==[]
print('QA_T582_CHECK='+json.dumps({'baseline_cases':baselines,'rows':len(rows),'source_heads':source_heads,'baseline_max_error_ms':maxerror,'exclusions':excluded,'changed_cases':len(changed),'selected_segments':len(corpus),'faster_gt1ms':{a:sum(r['saved_ms']>1 for r in rows if r['splitter_arm']==a) for a in R.ARMS},'groups':groups,'quality':aggregates,'limits':'aggregate ASR counts only; no audio/redecode/physical latency; artifacts are historical evidence'},ensure_ascii=False))
