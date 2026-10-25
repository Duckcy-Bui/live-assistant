"""Đóng gói nguyên stdout/JSONL/JUnit; không retry hoặc thay kết quả lỗi."""
from collections import Counter
import gzip,hashlib,json
from pathlib import Path
OWN=Path(__file__).resolve().parents[3]
RAW=OWN/'.scratch/voice-flake-fa52b68';OUT=OWN/'bench/results/voice-flake-fa52b68'
OUT.mkdir(parents=True,exist_ok=True)
jobs=json.loads((RAW/'summary.json').read_text());failures=[];results=[]
for job in jobs:
    stem=f'r{job["round"]}-{job["suite"]}'
    events=[json.loads(x) for x in (RAW/(stem+'.jsonl')).read_text().splitlines()]
    for event in events:
        if event['outcome']=='failed':
            failures.append({'round':job['round'],'suite':job['suite'],'nodeid':event['nodeid'],
                             'when':event['when'],'seconds':event['seconds'],'traceback':event.get('longrepr'),
                             'subtest':event.get('subtest')})
    log=(RAW/(stem+'.txt')).read_text().splitlines()
    results.append(job|{'pytest_summary':[s for s in log if ' passed' in s or 'failed,' in s or s.startswith('FAILED ') or s.startswith('QA_AUDIT=')],
        'call_outcomes':dict(Counter(e['outcome'] for e in events if e['when']=='call' and e['subtest'] is None))})
value={'revision':'fa52b689dd29609355415bb17f9ba92208857d90',
       'voice_tree':'03484a8ddce20fe6308d1643778c5457f4a81156',
       'results':results,'failures':failures,'voice_failures':sum(f['suite']=='voice' for f in failures),
       'interrupted_round4_subfailures_not_counted_as_flake':sum(json.loads(x)['outcome']=='failed' for x in (RAW/'r4-brain.jsonl').read_text().splitlines()),
       'method':'Planned five rounds; lead stopped during round4 for priority Q11. Three complete rounds, brain+voice on owned core0; CUDA_VISIBLE_DEVICES empty; not gpu; -rf',
       'stop_record':json.loads((RAW/'lead-stop.json').read_text()),
       'runtime_or_original_anonymous_failure_identity_proven':False}
(OUT/'summary.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
manifest={}
for p in sorted(RAW.glob('*')):
    if p.suffix not in ('.txt','.json','.jsonl','.xml'):continue
    raw=p.read_bytes();dest=OUT/(p.name+'.gz');dest.write_bytes(gzip.compress(raw,mtime=0))
    manifest[dest.name]={'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'raw_sha256':hashlib.sha256(raw).hexdigest()}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'jobs':len(results),'voice_failures':value['voice_failures'],
                  'failures':[ {k:f[k] for k in ('round','suite','nodeid','seconds')} for f in failures]},ensure_ascii=False,indent=2))
