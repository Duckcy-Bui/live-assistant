"""Kiểm chuỗi trên index tạm, chỉ đọc blob Git; không checkout/cherry-pick main."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
MAIN=Path('/home/duckcy/work/live-assistant')
BASE='ce79d1ef3ede5d0ee990d4d3c1712c56ee9094ba'
ORDER=['80c90cfa85de7bffb760f9a93edb941109fab55c',
       'efa30fba620a8cc043231271387580a9570d4b07',
       'df09514177ab0797dca10c073143f5d82eec08a8',
       'd50f1ca4faad01219c564957d3b9a56f04f0629f',
       'd930289f3aab8fbabe3d0b99f85dc015c7d5f655',
       '643e48a8e10993882ee05cc7f30c154412cd42f8']
INDEX=Path(sys.argv[1]).resolve()
assert INDEX.is_relative_to(ROOT) and not INDEX.exists()


def git(*args,env=None,input=None):
    return subprocess.check_output(['git','-C',str(ROOT),*args],env=env,input=input)


sha=lambda x:hashlib.sha256(x).hexdigest()
before=subprocess.check_output(['git','-C',str(MAIN),'rev-parse','HEAD']).decode().strip()
env={**os.environ,'GIT_INDEX_FILE':str(INDEX)}
git('read-tree',BASE,env=env)
commits=[]
for rev in ORDER:
    paths=git('diff-tree','--no-commit-id','--name-only','-r',rev).decode().splitlines()
    assert all(p.startswith(('server/brain/reviews/','docs/spec/q7-l02-','bench/Q7-UNBLINDED-','bench/results/q7-unblind-review/','tests/fixtures/q7-unblind-review/')) for p in paths)
    patch=git('diff-tree','-p','--binary','--full-index',rev+'^',rev)
    git('apply','--cached','--check','-',env=env,input=patch)
    git('apply','--cached','-',env=env,input=patch)
    commits.append(dict(hash=rev,parent=git('rev-parse',rev+'^').decode().strip(),paths=paths))
changed=git('diff','--cached','--name-only',BASE,env=env).decode().splitlines()
assert len(changed)==len(set(changed))
blobs={p:git('show',':'+p,env=env) for p in changed}
findings=[]
patterns=[re.compile(rb'(?i)Bearer\s+[A-Za-z0-9._~+/=-]{12,}'),
          re.compile(rb'\bsk-[A-Za-z0-9_-]{16,}'),
          re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
for p,blob in blobs.items():
    assert not p.endswith(('.wav','.pcm','.sqlite3','.db','.key','.token'))
    assert 'blind-mapping-private.json' not in Path(p).name
    if p.endswith('.gz'):blob=gzip.decompress(blob)
    if not p.endswith('.png'):
        for i,pattern in enumerate(patterns):
            if pattern.search(blob):findings.append(dict(path=p,pattern=i))
        if p.endswith('.json'):
            data=json.loads(blob)
            def walk(value):
                if isinstance(value,dict):
                    for k,v in value.items():
                        if k.lower() in {'api_key','apikey','access_token','refresh_token','password'} and v:
                            findings.append(dict(path=p,field=k))
                        walk(v)
                elif isinstance(value,list):
                    for v in value:walk(v)
            walk(data)
assert not findings,findings
Q='server/brain/reviews/q7-20261025/'
for name in ('general-01.png','general-05.png'):
    assert blobs[Q+'blind/images/'+name]==git('show',BASE+':tests/fixtures/g2/'+name)
raw=gzip.decompress(blobs[Q+'result.json.gz'])
assert sha(raw)=='e212c3c68ee7c57cd065ad4869926dd680ab355c6645cca1fa6c746f07be3314'
r=json.loads(raw)
assert len(r['results'])==len(r['prelude_results'])==2 and not r['warmup_results']
cases=json.loads(git('show',BASE+':tests/fixtures/g2/cases.json'))
case=next(c for c in cases['observation_limits'] if c['id']=='L02')
for row in r['results']:
    assert row['question']==case['question'] and row['audio_source']=='coral'
for row in r['prelude_results']:
    assert row['question']=='Màn hình này đang hiện gì?' and row['audio_source']=='coral'
score=blobs['docs/spec/q7-l02-blind-scores.json']
assert sha(score)=='abc6b99c8612562c0875a74974b37bd3d9c873f907bd18dca935b9ec5355d6e6'
assert score==blobs[Q+'unblinded/scores-locked-original.json']
assert sha(blobs[Q+'unblinded/mapping-revealed-original.json'])=='9c8791896a28cd5b1c805d8d54940938d61737f843703b04eb87db4b87a66927'
for dependency in ('server/brain/reviews/analyze_t570_run3.py',
                   'server/brain/reviews/unblind_t570_run3.py',
                   'server/brain/reviews/t570-run3-20261025/unblinded/quality-derived.json'):
    assert git('show',':'+dependency,env=env)==git('show',BASE+':'+dependency)
after=subprocess.check_output(['git','-C',str(MAIN),'rev-parse','HEAD']).decode().strip()
assert before==after
print(json.dumps(dict(status='PASS_MERGE_ORDER_AND_BOUNDED_ARTIFACT_SCAN',base=BASE,
    main_head_unchanged=before,order=ORDER,commit_details=commits,changed_file_count=len(changed),
    changed_paths=changed,temporary_index=str(INDEX),sequential_cached_apply_check=True,
    secret_pattern_findings=findings,owner_audio_or_db_files_added=False,
    fixture_images_byte_equal=True,coral_questions_verified=4,
    locked_scores_byte_equal=True,private_mapping_file_tracked=False,
    revealed_mapping_authorized=True,main_merged=False,
    tree_blob_sha256={p:sha(b) for p,b in blobs.items()}),indent=2,ensure_ascii=False))
