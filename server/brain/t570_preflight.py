"""Bảng 69 lượt fixture offline; không gọi provider, key, ledger hoặc voice.

History trả lời prelude chưa biết: báo khoảng theo giới hạn context, không tạo
một câu trả lời giả rồi gọi nó là payload thật. Admission thật vẫn tính mỗi request.
"""
import argparse
import asyncio
from decimal import Decimal
import json
from pathlib import Path
from types import SimpleNamespace

from .bench_t478 import exclusive_json, jpeg
from .config import load_config
from .runtime import resolve_model_rates
from .session import BrainSession
from .t570_plan import build_plan, canonical, digest
from .t570_pricing import price_fields
from .usage_estimation import request_input_bound, reserve_request
from .t570_study import validate_study, conditions, warmups

PREVIOUS_QUESTION = 'Màn hình này đang hiện gì?'


class _Captured(BaseException):
    pass


async def payload(config, profile, case, image, *, previous=False, history=()):
    """Chạy đúng đoạn ghép prompt của BrainSession, dừng trước mọi provider.

    Không dựng RuntimeFactory/MemoryStore/BrainEngine; không có task nền hoặc I/O.
    Chỉ khung và lifecycle cuối là fixture; _run/_frame_status/_frame_hint giữ thật.
    """
    captured = {}
    async def generate(prompt, **kwargs):
        captured.update(prompt=prompt, **{k:kwargs[k] for k in ('system','image','history')})
        raise _Captured()
    async def refresh(d):
        d.image=image
        d.frame_unavailable=image is None
        d.vision_state='paused' if case['id']=='L02' else 'off' if image is None else 'on'
        d.frame_key=(profile.id,0,2)
    async def finish(d):pass
    session=BrainSession.__new__(BrainSession)
    session.policy=config.session_policy
    session.engine=SimpleNamespace(generate=generate)
    session._refresh_frame=refresh;session._finish=finish
    draft=SimpleNamespace(local_reply=None,text=case['question'],profile=profile,error=None,
        previous_frame_key=(profile.id,0,1) if previous else None,
        heavy=False,gate=None,engine_policy=config.policy)
    try:await session._run(draft,history)
    except _Captured:pass
    if not captured:raise ValueError('preflight_payload_not_captured')
    return captured


def schedule(plan, cases):
    result=[]
    def add(pair, arm, kind, case):
        result.append(dict(ordinal=len(result)+1,arm=arm,pair=pair['pair'],
                           kind=kind,case_id=pair['case_id'],mode='key' if kind=='prelude' else pair['mode'],
                           case=case))
    study=validate_study(plan)
    for warmup in warmups(plan):
        add(warmup,warmup['arm'],'warmup',cases[warmup['case_id']])
    for pair in plan['pairs']:
        target=cases[pair['case_id']]
        for arm in pair['order']:
            if pair['prelude']:
                image=('general-01.png' if target['id']=='L02' else target['image']) if pair['suite']=='limits' else target['previous_image']
                add(pair,arm,'prelude',{**target,'id':'previous-image','image':image,'question':PREVIOUS_QUESTION})
            add(pair,arm,'scored',target)
    expected={'q7':[2,2],'q8':[24,24,24],'q11':[25,25],None:[35,34]}[study]
    if [sum(r['arm']==a for r in result) for a in conditions(plan)]!=expected:
        raise ValueError('preflight_schedule_changed')
    return result


def history_interval(config, profile, has_prelude):
    if not has_prelude:return [],[]
    # _context filtre réellement rôle/profil et limite chars. 4 octets/codepoint
    # est un plafond UTF-8; pas une hypothèse de réponse réelle/tokenizer.
    session=BrainSession.__new__(BrainSession);session.policy=config.session_policy
    def select(answer):
        session.history=[dict(profile=profile.id,role='user',text=PREVIOUS_QUESTION),
                         dict(profile=profile.id,role='assistant',text=answer)]
        return session._context(profile)
    # _context drops the entire pair if the assistant answer exceeds its cap.
    # Empty retained history is therefore the global lower bound.
    minimum=[]
    n=config.session_policy.max_context_chars-len(PREVIOUS_QUESTION)
    maximum=select('\U0001f600'*max(0,n))
    return minimum,maximum


async def build_preflight(config, plan, catalogs, pricing_raw):
    from .t570_startup import HARNESS_LLM_OVERRIDE, harness_config
    if canonical(plan.get('harness_llm_override')) != canonical(HARNESS_LLM_OVERRIDE):
        raise ValueError('harness_llm_override_not_pinned')
    config=harness_config(config)
    pricing=json.loads(pricing_raw)
    prices=price_fields(config,pricing_raw,pricing)
    models={config.policy.light_model,config.policy.light_hedge_model}
    if len(models)!=1:raise ValueError('preflight_models_differ')
    rates,groups=resolve_model_rates(config,pricing,names=models)
    model=config.policy.light_model;rate=rates[model]
    data=json.loads((config.root/'tests/fixtures/g2/cases.json').read_text())
    cases={c['id']:c for key in ('guidance','observation_limits') for c in data[key]}
    rows=[]
    for scheduled in schedule(plan,cases):
        case=scheduled['case'];arm=scheduled['arm'];profile=catalogs[arm].get(case['profile'])
        max_tokens=conditions(plan)[arm].get('max_output_tokens',config.policy.max_output_tokens)
        has_prelude=scheduled['kind']=='scored' and case['id'] in {'C05','G05','L02','L03'}
        no_frame=scheduled['kind']=='scored' and case['id'] in {'L01','L02','L03'}
        image=None if no_frame else jpeg(config.root/'tests/fixtures/g2'/case['image'],'a')
        low,high=history_interval(config,profile,has_prelude)
        p=await payload(config,profile,case,image,previous=has_prelude,history=low)
        def bound(h):return request_input_bound(p['prompt'],p['system'],image,h)
        def reserve(h):return Decimal(reserve_request(rate,p['prompt'],p['system'],image,h,
                                        max_tokens,config.cost['credit_to_vnd']))
        lo,hi=reserve(low),reserve(high)
        rows.append({k:v for k,v in scheduled.items() if k!='case'} | dict(
            profile=profile.id,model=model,group=groups[model],max_tokens=max_tokens,
            prompt=p['prompt'],system_sha256=digest(p['system'].encode()),
            image=None if image is None else case['image'],image_sha256=None if image is None else digest(image),
            history_basis='prelude_answer_unknown_context_utf8_bound' if has_prelude else 'empty_new_session',
            history_actual_sha256=None if has_prelude else digest(canonical([])),
            history_max_chars=config.session_policy.max_context_chars if has_prelude else 0,
            input_bound_min=bound(low),input_bound_max=bound(high),
            primary_reserve_min_vnd=str(lo),primary_reserve_max_vnd=str(hi),
            primary_plus_hedge_min_vnd=str(lo*2),primary_plus_hedge_max_vnd=str(hi*2),
            speculative_cap_vnd=str(config.session_policy.speculative_cap_vnd),
            hedge_fits_empty_speculative_bucket_min=lo*2<=Decimal(str(config.session_policy.speculative_cap_vnd)),
            hedge_fits_empty_speculative_bucket_max=hi*2<=Decimal(str(config.session_policy.speculative_cap_vnd))))
    totals={arm:{field:str(sum((Decimal(r[field]) for r in rows if r['arm']==arm),Decimal(0)))
        for field in ('primary_reserve_min_vnd','primary_reserve_max_vnd',
                      'primary_plus_hedge_min_vnd','primary_plus_hedge_max_vnd')} for arm in conditions(plan)}
    report=dict(task='T5.70',state='OFFLINE_BOUND_NOT_GO',measurement_revision=plan['measurement_revision'],
        source_plan_sha256=plan['sha256'],
        source_sha256={name:digest((Path(__file__).parent/name).read_bytes())
                       for name in ('t570_preflight.py','session.py','usage_estimation.py','costs.py')},
        **prices,rows=rows,totals_by_arm=totals,
        max_run_vnd=plan['max_run_vnd'],max_arm_vnd=plan['max_arm_vnd'],
        fixed_post_count=False,hedge_enabled=False,attempts_per_draft_max=1,
        hedge_columns_basis='counterfactual_only_not_executed',max_drafts=config.session_policy.max_drafts,
        assumptions=['STT equals pinned fixture question; runtime transcripts can differ',
            (f'{len(rows)} payloads; not guaranteed POST count' if 'study' in plan else
             '69 turns including 8 preludes and 1 warmup, not 69 guaranteed POSTs'),
            'History bounds are not measured usage or actual answer',
            'Speculation/revisions can exhaust budget; hedge OFF both arms; no promise all turns fit',
            'Reserve uses max(input,cacheRead,cacheWrite), no assumed cache hit',
            'Monotonic exposure, arm and daily admission remain authoritative'])
    report['sha256']=digest(canonical(report))
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description='Offline T570 preflight, no network/key/ledger')
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument('--pricing-file',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args(argv)
    config=load_config(args.root/'config/config.toml');plan,cats=build_plan(config.root)
    report=asyncio.run(build_preflight(config,plan,cats,args.pricing_file.read_bytes()))
    exclusive_json(args.output,report)
    print(json.dumps({'state':report['state'],'sha256':report['sha256'],'rows':len(report['rows'])}))


if __name__=='__main__':main()
