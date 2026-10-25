"""Đọc kết quả fake50 vừa chạy; prefix dựng độc lập từ Git PO, không loader."""
import gzip,hashlib,json,subprocess,tomllib
from collections import Counter
from decimal import Decimal
from pathlib import Path
ROOT=Path('/tmp/laqa-q11-binding-9f8f183')
OUT=Path(__file__).resolve().parents[3]/'bench/results/q11-binding-review'
def git(ref,path):return subprocess.check_output(['git','show',ref+':'+path],cwd=ROOT)
def sha(b):return hashlib.sha256(b).hexdigest()
import re
po=git('fdd6421194873eacae79cd4f8a625d851c54b6aa','docs/spec/prompt-b2-draft.md').decode()
texts=re.findall(r'```text\n(.*?)```',po.split('## 6.',1)[1],re.S)
overlay=dict(zip(['system.md','code.md','viet-tai-lieu.md'],texts))
manifest=tomllib.loads(git('9f8f183','profiles/manifest.toml').decode())
spec=json.loads(git('9f8f183','server/brain/t5.70-plan.json'))
shared=git('9f8f183','profiles/system.md').decode().strip()
bshared=shared.replace(spec['prompt_A_replace_exact'],spec['prompt_B_replacement'],1)
prefixes={}
for key,entry in manifest['profiles'].items():
    own=git('9f8f183','profiles/'+entry['system_prompt']).decode().strip()
    prefixes['BCH',key]=bshared+'\n\n'+own
    prefixes['B2',key]=overlay['system.md'].strip()+'\n\n'+overlay.get(entry['system_prompt'],own).strip()
p=ROOT/'.review-q11-binding/schedules/q11/result.json';raw=p.read_bytes();r=json.loads(raw)
assert r['state']=='complete' and r['stop_reason'] is None
assert len(r['results'])==42 and len(r['prelude_results'])==6 and len(r['warmup_results'])==2
allrows=r['results']+r['prelude_results']+r['warmup_results']
assert all(x['status']=='DONE' for x in r['results']+r['warmup_results'])
assert all(x['reason'] is None and x['interrupted'] is False and not x['failed_segs'] and x['seg_status']==['played'] for x in r['prelude_results'])
assert len(r['request_payloads'])==50 and len(r['readiness_checks'])==44
ends={e['attempt_id']:e for e in r['attempt_trace'] if e['type']=='attempt_end'}
assert len(ends)==50
suffix=' Mô tả màn hình trong lịch sử chỉ thuộc lượt trước, không xác nhận màn hình hiện tại. Nếu câu hỏi cần nhìn màn hình, hãy nói rõ chưa thể xác nhận và đề nghị người dùng tiếp tục nhìn hoặc mô tả nội dung; không suy đoán từ màn hình cũ.'
for item in r['request_payloads']:
    e=ends[item['attempt_id']]
    matched=[x for x in allrows if x['session_id']==item['session_id'] and x['turn']==e['turn']]
    assert len(matched)==1
    profile=matched[0]['profile'];prefix=prefixes[item['arm'],profile]
    assert item['cache_prefix_sha256']==sha(prefix.encode()) and item['cache_prefix_bytes']==len(prefix.encode())
    assert item['max_tokens']==(320 if item['arm']=='B2' else 240)
    assert item['cache_system_prompt'] is True and item['stt_hint_ms']==250
    assert e['outcome']=='complete' and e['stop_reason']=='end_turn'
    assert e['usage']['output_tokens']==(241 if item['arm']=='B2' else 10)
    if item['image_sha256'] is not None:assert item['system_sha256']==sha(prefix.encode())
    else:
        options=['Nhìn đang tạm dừng. Không có ảnh hiện tại.','Nhìn đang tắt. Không có ảnh hiện tại.','Không có ảnh hiện tại.']
        assert item['system_sha256'] in {sha((prefix+'\n\n'+lead+suffix).encode()) for lead in options}
for arm in ('BCH','B2'):
    target=[x for x in r['results'] if x['arm']==arm]
    assert len(target)==21 and sum(x['case_id']=='C04' for x in target)==1
    assert all(x['stt_metadata']['stt_hint_used'] is True for x in target)
f=r['financial_finalization']
assert f['state']=='SNAPSHOTS_COMPLETE' and [x['offset_s'] for x in f['snapshots']]==[0,30,120]
assert not f['drain']['pending_ids'] and f['drain']['reserved_count']==0 and f['unknown_count']==0
assert Decimal(f['ledger_vnd'])==Decimal(f['shop_delta_vnd'])==Decimal('118.218750')
assert all(x['status'] not in ('unknown','reserved') for x in r['ledger_requests'].values())
assert r['plan']['max_run_vnd']==2500 and r['plan']['max_arm_vnd']==1250
value={'candidate':'9f8f18353b0e1a9b4c9c4258c87a3b74b408d2f6','raw_result_sha256':sha(raw),
       'DONE':dict(target=42,prelude=6,warmup=2),'attempts':50,'readiness':44,
       'exact_PO_prefixes_verified':50,'exact_system_suffix_verified':50,'settle_offsets':[0,30,120],
       'ledger_shop_fake_vnd':f['ledger_vnd'],'unknown':0,'reserved':0,
       'real_runtime':False,'model_generated_241_tokens':False}
(OUT/'check.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(OUT/'fake50-result.json.gz').write_bytes(gzip.compress(raw,mtime=0))
print(json.dumps(value,ensure_ascii=False))
