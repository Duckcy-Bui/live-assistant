"""T5.40: mặc định plan offline; --run cần GO riêng, tối đa3 POST/60đ, không retry/hedge."""
import argparse
import asyncio
from dataclasses import replace
from decimal import Decimal
from io import BytesIO
import json
import math
from pathlib import Path
import subprocess

import httpx
from PIL import Image

from .async_provider import AsyncProvider, read_shop_key
from .bench_t478 import canonical, sha, now, exclusive_json, Journal
from .config import load_config
from .credentials import model_key_path
from .engine import BrainEngine
from .ledger import BudgetLedger, TurnBudgetGate
from .profiles import load_profiles
from .runtime import resolve_model_rates
from .usage_estimation import reserve_request

MAIN=Path('/home/duckcy/work/live-assistant')
MODEL='claude-haiku-5-5'
FENCE=MAIN/'server/brain/runtime-data/t5.40-cache.started.json'
OUT=Path(__file__).with_name('t5.40-cache-probe.json')


def build_plan(root=MAIN):
    root=Path(root);cfg=load_config(root/'config/config.toml')
    profile=load_profiles(root/'profiles').get('viet-tai-lieu')
    cases=json.loads((root/'tests/fixtures/g2/cases.json').read_text())['guidance']
    rows=[];images={}
    for ordinal,cid in enumerate(('D02','D02','D03'),1):
        case=next(c for c in cases if c['id']==cid)
        source=root/'tests/fixtures/g2'/case['image']
        with Image.open(source) as image:
            buf=BytesIO();image.convert('RGB').save(buf,'JPEG',quality=90)
        images[ordinal]=buf.getvalue()
        rows.append({'ordinal':ordinal,'case':cid,'prompt':case['question'],
            'image_sha256':sha(images[ordinal]),'image':case['image']})
    plan={'task':'T5.40','model':MODEL,'max_tokens':60,'requests':3,'max_run_vnd':'60',
        'system':profile.system_prompt,'system_sha256':sha(profile.system_prompt.encode()),
        'profile':profile.id,'rows':rows,'history':[],
        'prefix_measurement':{
            'utf8_bytes':len(profile.system_prompt.encode('utf-8')),
            'estimated_tokens':math.ceil(len(profile.system_prompt.encode('utf-8'))/3),
            'method':'ceil_utf8_bytes_div3_not_tokenizer',
            'actual_tokens':None,'cache_eligible_confirmed':None,
            'documented_min_tokens':512},
        'cache_control':{'type':'ephemeral','ttl':'5m'},'thinking':{'type':'disabled'},
        'main_commit':subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip(),
        'config_sha256':sha((root/'config/config.toml').read_bytes()),
        'code_sha256':{p:sha(Path(__file__).with_name(p).read_bytes()) for p in
            ('probe_t540.py','providers.py','async_provider.py','runtime.py','usage_estimation.py')},
        'settle_delay_s':2}
    plan['plan_sha256']=sha(canonical(plan))
    return plan,images,cfg


async def execute(plan,images,cfg,*,go_ref,expected_plan,max_run_vnd,
                  output=OUT,fence=FENCE,transport=None,key_reader=None,ledger=None,
                  sleep=asyncio.sleep):
    cap=Decimal(str(max_run_vnd))
    unsigned={k:v for k,v in plan.items() if k!='plan_sha256'}
    if (not go_ref.strip() or not cap.is_finite() or not 0<cap<=60
            or expected_plan!=plan.get('plan_sha256') or sha(canonical(unsigned))!=expected_plan):
        raise ValueError('GO_or_plan_or_cap_mismatch')
    if (plan['model']!=MODEL or plan['max_tokens']!=60 or plan['requests']!=3
            or [r['case'] for r in plan['rows']]!=['D02','D02','D03']):
        raise ValueError('invalid_plan')
    for r in plan['rows']:
        if sha(images[r['ordinal']])!=r['image_sha256']:raise ValueError('image_changed')
    exclusive_json(fence,{'task':'T5.40','go_ref':go_ref,'plan_sha256':expected_plan,'at':now()})
    report={'task':'T5.40','plan':plan,'go_ref':go_ref,'state':'preflight','started_at':now(),
            'post_count':0,'rows':[],'max_run_vnd':str(cap)}
    journal=Journal(output,report)
    reader=key_reader or (lambda:read_shop_key(model_key_path(MODEL,cfg.brain['model_key_paths'])))
    ledger=ledger or BudgetLedger(cfg.cost['ledger_path'],cfg.cost['daily_vnd'])
    gate=TurnBudgetGate(ledger,'T5.40:'+expected_plan,cap_vnd=cap)
    current=None
    async def on_request(req):
        if req.method=='POST':
            if current is None or current['sent'] or report['post_count']>=3 or req.url.path!='/v1/messages':
                raise RuntimeError('duplicate_POST')
            current['sent']=True;current['sent_at']=now();report['post_count']+=1;journal.save()
    async def on_response(res):
        if res.request.method=='POST':current['http_status']=res.status_code
    async with httpx.AsyncClient(transport=transport,trust_env=False,follow_redirects=False,timeout=15,
            event_hooks={'request':[on_request],'response':[on_response]}) as client:
        async def usage():
            res=await client.get('https://api.shopaikey.com/v1/dashboard/billing/usage',
                                 headers={'Authorization':'Bearer '+reader()})
            res.raise_for_status();cents=Decimal(str(res.json()['total_usage']))
            if not cents.is_finite() or cents<0:raise ValueError('usage_invalid')
            return {'at':now(),'total_usage_cents':str(cents)}
        try:
            res=await client.get(cfg.cost['pricing_url']);res.raise_for_status();pricing=res.json()
            policy=replace(cfg.policy,light_model=MODEL,light_hedge_model=MODEL,
                heavy_model=MODEL,heavy_hedge_model=MODEL,hedge_enabled=False,max_output_tokens=60)
            rates,groups=resolve_model_rates(replace(cfg,policy=policy),pricing)
            report.update(rate=rates[MODEL],group=groups[MODEL],pricing_version=pricing.get('pricing_version'))
            upper=[Decimal(reserve_request(rates[MODEL],r['prompt'],plan['system'],images[r['ordinal']],(),60,
                    cfg.cost['credit_to_vnd'])) for r in plan['rows']]
            report['reserve_each_vnd']=[str(x) for x in upper]
            if sum(upper)>cap:
                report['state']='blocked_reserve_over_cap';return report
            report['shop_before']=await usage();previous=report['shop_before'];journal.save()
            class Capture(AsyncProvider):
                async def stream_with_deadlines(self,*args,**kwargs):
                    async for event in super().stream(*args,**kwargs):
                        if event.kind=='headers':current['header_ms']=event.elapsed_s*1000
                        elif event.kind=='text':
                            if current['ttft_ms'] is None:current['ttft_ms']=event.elapsed_s*1000
                            current['answer']+=event.text
                        yield event
            provider=Capture(client=client,key_reader=reader,model_requests=cfg.brain['model_requests'],
                             system_cache_prefixes=(plan['system'],))
            engine=BrainEngine(provider,ledger,rates,policy,credit_to_vnd=cfg.cost['credit_to_vnd'],
                               reserve_estimator=reserve_request)
            async def discard(_):pass
            try:
                for spec in plan['rows']:
                    current={'ordinal':spec['ordinal'],'case':spec['case'],'sent':False,'http_status':None,
                             'header_ms':None,'ttft_ms':None,'answer':'','shop_before':previous,'events':[]}
                    report['rows'].append(current)
                    engine.trace=lambda ev:current['events'].append(ev)
                    try:
                        await engine.generate(spec['prompt'],system=plan['system'],image=images[spec['ordinal']],
                                              on_text=discard,budget=gate)
                        current['state']='complete'
                    except Exception as exc:
                        current['state']='error';current['error_type']=type(exc).__name__
                    finally:
                        await engine.wait_drained()  # L36: không huỷ stream sau deadline output
                    ends=[e for e in current['events'] if e['type']=='attempt_end']
                    current['attempt']=ends[-1] if ends else None
                    if ends:
                        current['ledger']=ledger.snapshot()['requests'].get(ends[-1]['attempt_id'])
                    current['shop_after']=await usage();previous=current['shop_after'];journal.save()
                    if (current['state']!='complete' or not ends or ends[-1].get('usage') is None
                            or not current.get('ledger') or current['ledger']['status'] not in ('final','estimated')):
                        report['state']='stopped_after_error_or_unknown';break
                else:report['state']='complete'
            finally:await engine.aclose()
            await sleep(plan['settle_delay_s'])
            report['shop_after_settle']=await usage()
            report['shop_delta_vnd']=str((Decimal(report['shop_after_settle']['total_usage_cents'])-
                Decimal(report['shop_before']['total_usage_cents']))/100*Decimal(str(cfg.cost['credit_to_vnd'])))
            report['ledger_vnd']=str(sum((Decimal(str(r['ledger']['vnd'])) for r in report['rows'] if r.get('ledger')),Decimal(0)))
        except Exception as exc:
            report['state']='runner_error';report['error_type']=type(exc).__name__
        finally:
            report['ended_at']=now();journal.save()
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',action='store_true');p.add_argument('--go-ref',default='')
    p.add_argument('--expected-plan',default='');p.add_argument('--max-run-vnd',default='60')
    args=p.parse_args();plan,images,cfg=build_plan()
    if not args.run:
        print(json.dumps(plan,ensure_ascii=False,indent=2));return
    result=asyncio.run(execute(plan,images,cfg,go_ref=args.go_ref,expected_plan=args.expected_plan,
                              max_run_vnd=args.max_run_vnd))
    print(json.dumps({k:result.get(k) for k in ('state','post_count','shop_delta_vnd','ledger_vnd','error_type')}))

if __name__=='__main__':main()
