"""Đọc artifact fixture đã có; không provider/client/key/socket/ledger/GPU.

Dựng lại body trong RAM từ catalog + STT fixture; mọi thành phần phải khớp
hash runtime trước khi báo số byte. Số byte là dẫn xuất, không phải packet capture.
"""
import asyncio
import ast
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[3]
MAIN = Path('/home/duckcy/work/live-assistant')
RUNS = {
    'Q8': '20261025-103754-l63-q8-preflight',
    'Q11-2': '20261025-160557-l65-q11-run2-preflight',
    'Q11-3': '20261025-161749-l65-q11-run3-preflight',
    'Q11-4': '20261025-172436-l65-q11-run4-preflight',
}
BLOCKED = []
def audit(event, args):
    if event in {'socket.connect', 'socket.bind', 'socket.getaddrinfo'} or (
        event == 'open' and isinstance(args[0], (str, bytes)) and
        ('.config/shopaikey' in str(args[0]) or str(args[0]).endswith('.key'))):
        BLOCKED.append(event)
        raise AssertionError('forbidden_io')
sys.addaudithook(audit)

import httpx
from server.brain.bench_t478 import jpeg
from server.brain.config import load_config
from server.brain.providers import request_body
from server.brain.runtime import resolve_model_rates
from server.brain.t570_plan import canonical, catalogs, digest
from server.brain.t570_preflight import payload
from server.brain.t581_candidate import candidate_catalogs
from server.brain.usage_estimation import reserve_request


def pct(values, p):
    v = sorted(values); x = (len(v)-1)*p; i = int(x)
    return v[i] + (v[min(i+1,len(v)-1)]-v[i])*(x-i)


def main():
    cfg = load_config(ROOT/'config/config.toml')
    spec = json.loads((ROOT/'server/brain/t5.70-plan.json').read_text())
    base = catalogs(ROOT, spec)['B']; q11 = candidate_catalogs(ROOT)
    cases_doc = json.loads((ROOT/'tests/fixtures/g2/cases.json').read_text())
    cases = {c['id']:c for g in ('guidance','observation_limits') for c in cases_doc[g]}
    out = {'scope':'offline_derived_not_wire_capture','runs':{},'selected':[],
           'source_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
           'httpx_version':httpx.__version__,'artifacts':{},'blocked_io':BLOCKED}
    bodies = {}
    for label, stem in RUNS.items():
        d = MAIN/'data/t570'/stem
        rp = next(f for f in d.glob('result*.json') if '.json.' not in f.name)
        pp = d/'plan-final.json'
        result, plan = json.loads(rp.read_text()), json.loads(pp.read_text())
        for f in (rp,pp,d/'pricing.raw.json'):
            out['artifacts'][str(f.relative_to(MAIN))] = digest(f.read_bytes())
        rev = plan['measurement_revision']
        conf = tomllib.loads(subprocess.check_output(['git','show',rev+':config/config.toml'],cwd=ROOT,text=True))
        assert conf['brain']['model_requests']==cfg.brain['model_requests']
        assert conf['cost']['credit_to_vnd']==cfg.cost['credit_to_vnd']
        ends = {e['attempt_id']:e for e in result['attempt_trace'] if e['type']=='attempt_end'}
        starts = {e['attempt_id']:e for e in result['attempt_trace'] if e['type']=='attempt_start'}
        rows = result['warmup_results']+result['prelude_results']+result['results']
        fin = result['financial_finalization']
        out['runs'][label] = dict(head=rev,attempts=len(ends),outcomes=dict(Counter(e['outcome'] for e in ends.values())),
            result_counts={k:len(result[k]) for k in ('warmup_results','prelude_results','results')},
            headers_ms={k:pct([e['header_ms'] for e in ends.values() if e['header_ms'] is not None],p)
                        for k,p in [('p50',.5),('p90',.9)]} if any(e['header_ms'] is not None for e in ends.values()) else None,
            pricing_binding=plan['execution']['pricing_binding'],
            pricing_binding_sha256=plan['execution']['pricing_binding_sha256'],
            end_of_turn_silence_ms=conf['voice']['end_of_turn_silence_ms'],
            source_pins={p:plan['source_code_pins'].get(p) for p in (
                'server/brain/async_provider.py','server/brain/providers.py','server/brain/request_policy.py')},
            financial={k:fin.get(k) for k in ('baseline_vnd','final_delta_vnd','max_seen_delta_vnd','ledger_vnd','unknown_vnd','unknown_count')})
        # Ghìm source từng lần: serializer request_body không thay giữa Q8/Q11.
        provider_source=subprocess.check_output(['git','show',rev+':server/brain/providers.py'],cwd=ROOT,text=True)
        request_node=next(n for n in ast.parse(provider_source).body if isinstance(n,ast.FunctionDef) and n.name=='request_body')
        out['runs'][label]['request_body_ast_sha256']=digest(ast.dump(request_node).encode())
        async_source=subprocess.check_output(['git','show',rev+':server/brain/async_provider.py'],cwd=ROOT,text=True)
        prefix=async_source.split('    async def stream(',1)[1].split('                # Chỉ gửi thời lượng',1)[0]
        out['runs'][label]['provider_before_headers_source_sha256']=digest(prefix.encode())
        pricing=json.loads((d/'pricing.raw.json').read_text())
        rates,_=resolve_model_rates(cfg,pricing,names={cfg.policy.light_model})
        for req in result['request_payloads']:
            if label=='Q8' and req['case_id'] not in {'D02','L07'}:continue
            rid=req['attempt_id']; end=ends[rid]; start=starts[rid]
            matching=[r for r in rows if r['session_id']==req['session_id'] and r.get('turn')==end['turn']]
            assert len(matching)==1,(label,rid,'row')
            row=matching[0]; case={**cases[req['case_id']],'question':row['stt']}
            cat=base if label=='Q8' else q11[req['arm']]
            profile=cat.get(case['profile']); img=jpeg(ROOT/'tests/fixtures/g2'/case['image'],'a')
            p=asyncio.run(payload(cfg,profile,case,img))
            assert req['history_sha256']==digest(canonical([]))
            for key,b in [('system',p['system'].encode()),('prompt',p['prompt'].encode()),('image',img)]:
                assert digest(b)==req[key+'_sha256'],(label,rid,key)
            prefix=profile.system_prompt if req['cache_system_prompt'] else None
            assert (digest(prefix.encode()) if prefix else None)==req['cache_prefix_sha256']
            # Không client/send/Authorization: chỉ serializer JSON cùng httpx cài hiện tại.
            body=request_body('anthropic',req['model'],p['prompt'],system=p['system'],image=img,
                max_tokens=req['max_tokens'],model_requests=cfg.brain['model_requests'],system_cache_prefix=prefix)
            encoded=httpx.Request('POST','https://fixture.invalid/v1/messages',json=body).content
            bodies[(label,req['arm'],req['case_id'])]=encoded
            reserve=reserve_request(rates[req['model']],p['prompt'],p['system'],img,[],req['max_tokens'],cfg.cost['credit_to_vnd'])
            out['selected'].append(dict(run=label,attempt_id=rid,arm=req['arm'],case_id=req['case_id'],
                kind='warmup' if row in result['warmup_results'] else 'scored',
                start_local=datetime.fromtimestamp(start['at_ms']/1000).astimezone().isoformat(),
                outcome=end['outcome'],elapsed_ms=end['elapsed_ms'],header_ms=end['header_ms'],ttft_ms=end['ttft_ms'],
                usage=end['usage'],output_bytes=end['output_bytes'],effective_header_timeout_s=end['effective_header_timeout_s'],
                tcp_connected=None,tls_complete=None,body_sent=None,http_status=None if end['header_ms'] is None else 200,
                model=req['model'],max_tokens=req['max_tokens'],thinking=body.get('thinking'),
                cache_system_prompt=req['cache_system_prompt'],cache_marker={'type':'ephemeral','ttl':'5m'} if prefix else None,
                hint_ms=req['stt_hint_ms'],history_messages=0,system_bytes=len(p['system'].encode()),
                prefix_bytes=len(prefix.encode()) if prefix else 0,prompt_bytes=len(p['prompt'].encode()),jpeg_bytes=len(img),
                jpeg_dimensions=[1280,720],jpeg_quality=90,body_bytes_derived=len(encoded),body_sha256_derived=digest(encoded),
                request_component_hashes={k:v for k,v in req.items() if k in ('system_sha256','prompt_sha256','image_sha256','history_sha256','cache_prefix_sha256')},
                reserve_vnd=str(reserve)))
            if label=='Q11-4':
                tiny='Trả lời đúng một từ: OK.'
                out['probe_estimates_not_go']={'tiny_text_max16_no_system_image_history_cache':str(reserve_request(rates[req['model']],tiny,'',None,[],16,cfg.cost['credit_to_vnd'])),
                    'exact_D02_BCH_max240':str(reserve),'D02_BCH_max16_changed_control':str(reserve_request(rates[req['model']],p['prompt'],p['system'],img,[],16,cfg.cost['credit_to_vnd']))}
    ref=bodies[('Q8','BCH','D02')]
    out['identical_D02_BCH_body']={r:ref==bodies[(r,'BCH','D02')] for r in ['Q11-2','Q11-3','Q11-4']}
    assert all(out['identical_D02_BCH_body'].values())
    assert len(out['selected'])==13
    for key in ('pricing_binding_sha256','request_body_ast_sha256','provider_before_headers_source_sha256'):
        assert len({r[key] for r in out['runs'].values()})==1,key
    assert not BLOCKED
    target=ROOT/'server/brain/reviews/Q11-NO-HEADER-EVIDENCE.json'
    target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'selected':len(out['selected']),'identical':out['identical_D02_BCH_body'],'blocked_io':BLOCKED,'sha256':digest(target.read_bytes())}))

if __name__=='__main__':main()
