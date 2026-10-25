"""Independent numeric reconstruction of the pinned endpoint report; no audio/model."""
from pathlib import Path
import json,gzip,subprocess,hashlib,math,statistics,tomllib
ROOT=Path.cwd();D=ROOT/'docs/spike/t5.85-endpoint-20261025'
from server.voice.spike import t585_endpoint as T

def sha(b):return hashlib.sha256(b).hexdigest()
def dist(v):
 s=sorted(v);return {'n':len(s),'min':s[0],'p50':statistics.median(s),'p90':s[math.ceil(.9*len(s))-1],'max':s[-1]}
def git(ref,p):return subprocess.check_output(['git','show',ref+':'+p])
for f,h in json.loads((D/'SHA256.json').read_text()).items():assert sha((ROOT/f).read_bytes())==h
saved=json.loads((D/'evidence.json').read_text());assert T.build(ROOT)==saved
index={(r['run'],r['arm'],r['mode'],r['case_id']):r for r in saved['rows']};assert len(index)==118
sourcechecks={};excluded=[];groups={}
for run,(rev,path,h) in T.SOURCES.items():
 raw=gzip.decompress(git(rev,path));assert sha(raw)==h
 report=json.loads(raw);plan=report['plan'];config=git(plan['measurement_revision'],'config/config.toml');assert sha(config)==plan['pins']['config/config.toml']
 cfg=tomllib.loads(config.decode());v=cfg['voice'];assert (v['end_of_turn_silence_ms'],v['vad']['settle_ms'],v['vad']['early_stt_ms'])==(5000,700,450)
 assert cfg['brain']['policy']['settle_ms']==700
 sourcechecks[run]={'runtime':plan['measurement_revision'],'endpoint':5000,'settle':700,'early_stt':450}
 for row in report['results']:
  if row['status']!='DONE':excluded.append((run,row['case_id'],row['arm'],row['status']));continue
  t=row['timing'];pre=t['turn_final_ms']-t['speech_end_ms'];post=t['tts_first_byte_ms']-t['turn_final_ms'];total=t['tts_first_byte_ms']-t['speech_end_ms'];backend=t['tts_api_first_byte_ms']-t['speech_end_ms']
  r=index[run,row['arm'],row['mode'],row['case_id']]
  assert [r[k] for k in ['pre_final_ms','post_final_ms','speech_end_to_tts_ms','backend_pcm_ready_after_speech_end_ms']]==[pre,post,total,backend]
  assert r['pcm_ready_before_final']==(t['tts_api_first_byte_ms']<=t['turn_final_ms']) and abs(pre+post-total)<1e-6
  groups.setdefault('/'.join((run,row['arm'],row['mode'])),[]).append(r)
assert sorted(excluded)==[('run3','L02','B','UNRUN'),('run3','N05','A','FAILED')]
summary={}
for name,rs in sorted(groups.items()):
 g=saved['groups'][name];summary[name]={}
 for k in ['pre_final_ms','post_final_ms','speech_end_to_tts_ms','backend_pcm_ready_after_speech_end_ms']:
  got=dist([r[k] for r in rs]);assert got==g[k];summary[name][k]=got
 assert g['pcm_ready_before_final_n']==sum(r['pcm_ready_before_final'] for r in rs)
 assert g['backend_ready_by_ms']=={str(ms):sum(r['backend_pcm_ready_after_speech_end_ms']<=ms for r in rs) for ms in [500,700,1000,1500,2000,3000,5000]}
 if name.endswith('silence'):
  assert g['backend_ready_by_ms']['3000']==0
  assert g['pcm_ready_before_final_n']==({'run3/A/silence':7,'run3/B/silence':8}[name])
  summary[name]['before_final_n']=g['pcm_ready_before_final_n']
# Assertions about actual route/defaults are based on source, not low-level VadConfig alone.
from server.voice.config import VoiceConfig
from server.voice.vad import StreamingVad,VadConfig,CHUNK_MS
c=VoiceConfig();assert (c.end_of_turn_silence_ms,c.vad.settle_ms,c.vad.early_stt_ms,c.vad.stt_hint_ms)==(5000,700,450,0)
assert CHUNK_MS==32
vsrc=(ROOT/'server/voice/session.py').read_text();assert 'end_silence_ms=cfg.end_of_turn_silence_ms' in vsrc
usb=(ROOT/'server/voice/usb_stt.py').read_text();assert "'silence_ms': self.o.cfg.end_of_turn_silence_ms" in usb
assert 'self.policy.settle_ms' in (ROOT/'server/brain/session.py').read_text()
android=git('7e02e22f','android/app/src/main/java/vn/live/assistant/giong/PhienNghe.kt').decode();assert 'imGuiMs: Long = 3500' in android
cap=git('7e02e22f','android/app/src/main/java/vn/live/assistant/giong/PhienNgheCap.kt').decode();assert 'imGuiMs' not in cap
# Independent probability replay, same real VAD/model=False; all 60 endpoint/gap checkpoints.
for row in saved['scripted_gap_cases']+saved['replay_events']:
 vad=StreamingVad(VadConfig(end_silence_ms=row['endpoint_ms'],settle_ms=row['settle_ms'],stt_hint_ms=row['hint_ms']),model=False);ev=[]
 for i in range(32):vad.replay(.9)
 steps=(row['gap_ms']//32 if row['gap_ms'] is not None else math.ceil((row['endpoint_ms']+32)/32))
 for i in range(steps):
  e=vad.replay(.02)
  if e is not None and e.t_audio_ms-1024>0:ev.append({'kind':e.kind,'after_voice_ms':e.t_audio_ms-1024})
 assert ev==row['events_after_voice']
 assert row['ended_before_continuation']==(row['gap_ms'] is not None and any(e['kind']=='speech_end' for e in ev))
assert len(saved['scripted_gap_cases'])==60
phase=lambda r,k:next((e['after_voice_ms'] for e in r['events_after_voice'] if e['kind']==k),None)
a,b=saved['replay_events'][:2];assert phase(a,'speech_end')==phase(b,'speech_end')==5024 and phase(a,'speech_settle')-phase(b,'speech_settle')==192
# Device metadata is kept null, not turned into a sample from report acceptance.
device=json.loads((D/'device-evidence.json').read_text());assert device['a3']['endpoint_ms'] is device['a4']['endpoint_ms'] is None and device['a4']['latency_status']=='UNASSESSED'
assert (device['a4']['observed'],device['a4']['planned'],device['a4']['unrun'])==(3,15,12)
print('QA_T585_CHECK='+json.dumps({'rows':len(index),'excluded':excluded,'sources':sourcechecks,'groups':summary,'gaps':60,'replay_phases':5,'no_physical_audio_or_device_timing':True,'runtime_changed':False},ensure_ascii=False))
