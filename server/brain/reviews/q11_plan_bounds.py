"""Q11 dự toán offline bằng giá Q8 bất biến; không CLI/GO/provider/key/ledger."""
import asyncio
from decimal import Decimal
import json
from pathlib import Path
import random
import sys
from server.brain.bench_t478 import jpeg
from server.brain.config import load_config
from server.brain.runtime import resolve_model_rates
from server.brain.t570_plan import digest,canonical
from server.brain.t570_preflight import payload,history_interval,PREVIOUS_QUESTION
from server.brain.t570_pricing import price_fields
from server.brain.t581_candidate import candidate_catalogs,candidate_policy,PO_COMMIT
from server.brain.usage_estimation import request_input_bound,reserve_request

ROOT=Path(__file__).resolve().parents[3]


def layout(root):
    spec=json.loads((root/'server/brain/t5.70-plan.json').read_text())
    pairs=[dict(p) for p in spec['pairs'] if p['mode']=='key']
    assert len(pairs)==20 and 'C04' not in {p['case_id'] for p in pairs}
    extra=dict(next(p for p in spec['pairs'] if p['case_id']=='C04'),mode='key')
    pairs.append(extra)
    orders=[['BCH','B2'] if n%2==0 else ['B2','BCH'] for n in range(21)]
    random.Random(58111).shuffle(orders)
    for n,(p,order) in enumerate(zip(pairs,orders)):
        p.update(pair=n,order=order,comparison='extra_C04' if p['case_id']=='C04' else 'common_Q8_20')
    rows=[dict(arm=a,case_id='D02',kind='warmup',scored=False,comparison=None) for a in ('BCH','B2')]
    for p in pairs:
        for arm in p['order']:
            if p['prelude']:rows.append(dict(arm=arm,case_id=p['case_id'],kind='prelude',scored=False,comparison=None))
            rows.append(dict(arm=arm,case_id=p['case_id'],kind='scored',scored=True,comparison=p['comparison']))
    assert len(rows)==50
    return pairs,rows


async def build(root=ROOT):
    cfg=load_config(root/'config/config.toml');cats=candidate_catalogs(root)
    pricing_path='server/brain/reviews/q8-20261025/pricing.raw.json'
    raw=(root/pricing_path).read_bytes()
    if digest(raw)!='eea1e6c92e34352f1aff229f5178158b294ce969f3f75fa5ac5c9ae7224820c3':
        raise ValueError('q8_historical_price_changed')
    pricing=json.loads(raw);rates,groups=resolve_model_rates(cfg,pricing,names={cfg.policy.light_model})
    rate=rates[cfg.policy.light_model]
    data=json.loads((root/'tests/fixtures/g2/cases.json').read_text())
    cases={c['id']:c for key in ('guidance','observation_limits') for c in data[key]}
    pairs,schedule=layout(root);rows=[]
    for arm,cap in (('BCH',240),('B2',240),('B2',320)):
        config=candidate_policy(cfg,arm,cap)
        for n,item in enumerate(schedule,1):
            if item['arm']!=arm:continue
            case=cases[item['case_id']];profile=cats[arm].get(case['profile'])
            has_history=item['kind']=='scored' and case['id'] in {'C05','L02','L03'}
            if item['kind']=='prelude':
                img=('general-01.png' if case['id']=='L02' else case['image']) if case['id'].startswith('L') else case['previous_image']
                case={**case,'id':'previous-image','image':img,'question':PREVIOUS_QUESTION}
            no_frame=item['kind']=='scored' and case['id'] in {'L01','L02','L03'}
            image=None if no_frame else jpeg(root/'tests/fixtures/g2'/case['image'],'a')
            low,high=history_interval(config,profile,has_history)
            body=await payload(config,profile,case,image,previous=has_history,history=low)
            def reserve(history):return reserve_request(rate,body['prompt'],body['system'],image,history,cap,cfg.cost['credit_to_vnd'])
            rows.append(dict(item,ordinal=n,max_tokens=cap,profile=profile.id,
                prompt_sha256=digest(body['prompt'].encode()),system_sha256=digest(body['system'].encode()),
                cache_prefix_sha256=digest(profile.system_prompt.encode()),
                image_sha256=digest(image) if image else None,
                input_bound_min=request_input_bound(body['prompt'],body['system'],image,low),
                input_bound_max=request_input_bound(body['prompt'],body['system'],image,high),
                reserve_min_vnd=reserve(low),reserve_max_vnd=reserve(high),
                history_basis='unknown_prelude_context_bound' if has_history else 'empty',
                history_actual_sha256=None if has_history else digest(canonical([]))))
    totals={}
    for arm,cap in (('BCH',240),('B2',240),('B2',320)):
        subset=[r for r in rows if r['arm']==arm and r['max_tokens']==cap]
        totals[f'{arm}_{cap}']={f:str(sum((Decimal(r[f]) for r in subset),Decimal(0))) for f in ('reserve_min_vnd','reserve_max_vnd')}
    byte_report={key:dict(bch_bytes=len(p.system_prompt.encode()),b2_bytes=len(cats['B2'].get(key).system_prompt.encode()),
        b2_excess_over_2400=max(0,len(cats['B2'].get(key).system_prompt.encode())-2400),
        added_prefix_bytes=len(cats['B2'].get(key).system_prompt.encode())-len(p.system_prompt.encode())) for key,p in cats['BCH'].profiles.items()}
    for p in byte_report.values():p['added_reserve_per_request_vnd']=str(Decimal(p['added_prefix_bytes'])*Decimal(str(max(rate['input'],rate['cacheRead'],rate['cacheWrite'])))*Decimal(str(cfg.cost['credit_to_vnd']))/1_000_000)
    source_paths=('server/brain/t581_candidate.py','server/brain/t581-b2.json','server/brain/reviews/q11_plan_bounds.py',
        'server/brain/t570_preflight.py','server/brain/session.py','server/brain/usage_estimation.py','server/brain/costs.py',
        'tests/fixtures/g2/cases.json','server/brain/t5.70-plan.json','config/config.toml')
    return dict(state='DESIGN_ONLY_NOT_EXECUTABLE_NOT_GO',base_revision='8993ec13',po_commit=PO_COMMIT,
        source_sha256={p:digest((root/p).read_bytes()) for p in source_paths},
        profile_source_sha256={str(p.relative_to(root)):digest(p.read_bytes()) for p in sorted((root/'profiles').glob('*')) if p.is_file()},
        condition_options={f'{arm}_{cap}':dict(prompt=arm,cache_system_prompt=True,stt_hint_ms=250,shared_lock=False,max_output_tokens=cap,hedge_enabled=False) for arm,cap in (('BCH',240),('B2',240),('B2',320))},
        pricing_file=pricing_path,**price_fields(cfg,raw,pricing),rate=rate,credit_to_vnd=cfg.cost['credit_to_vnd'],
        prefix_bytes=byte_report,pairs=pairs,schedule=schedule,rows=rows,totals=totals,
        control_max_tokens=240,candidate_options=[240,320],selected_candidate_max_tokens=None,
        cap_per_arm_proposed_vnd='1250',cap_run_proposed_vnd='2500',
        payloads=50,scored_per_arm=21,common_scored_per_arm=20,separate_C04_per_arm=1,
        history_policy='product_unchanged',hedge_enabled=False,cache_system_prompt=True,stt_hint_ms=250,
        limitations=['Price is historical, not current','History bound not actual prelude or measured usage',
          'Payload count not guaranteed POST count','Cap and B2 token option require lead decision',
          'No Q11 live runner binding implemented','No default product change; B2 exceeds loader byte limit'])


def main():
    from server.brain.reviews.l63_plan_bounds import audit,BLOCKED
    sys.addaudithook(audit)
    result=asyncio.run(build());result['audit_blocked_attempts']=BLOCKED
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
