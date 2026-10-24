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

from .async_provider import AsyncProvider
from .bench_t478 import canonical, sha, now, exclusive_json, Journal
from .config import load_config
from .credentials import model_key_path
from .engine import BrainEngine
from .ledger import BudgetLedger
from . import t540_guards as guards
from .t540_approval import ProbeApprovalFile
from datetime import datetime
from zoneinfo import ZoneInfo
from .t570_slot import RunSlot
from .t570_usage import PinnedKey, ShopUsage, KEY_PATH
from .t570_budget import ExperimentBudget
from .t570_finalize import RunFinalizer, safe_error_code
from types import SimpleNamespace
from .profiles import load_profiles
from .runtime import resolve_model_rates
from .usage_estimation import reserve_request
from .t540_pricing import PIN_KIND, parse_pricing, selected_binding, binding_sha256, configured_group

MAIN=Path('/home/duckcy/work/live-assistant')
MODEL='claude-haiku-5-5'


def build_plan(root=MAIN, *, pricing_file, output=None, fence=None):
    paths=guards.run_paths(root,output,fence)
    pricing_raw=Path(pricing_file).read_bytes()
    pricing=parse_pricing(pricing_raw)
    root=Path(root);cfg=load_config(root/'config/config.toml')
    binding=selected_binding(pricing,model=MODEL,group=configured_group(cfg,MODEL))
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
    plan={'run_paths':paths,'task':'T5.40','model':MODEL,'max_tokens':60,'requests':3,'max_run_vnd':'60',
        'pricing_sha256':sha(pricing_raw),  # raw provenance, không phải cổng so response
        'pricing_pin_kind':PIN_KIND,'pricing_binding':binding,
        'pricing_binding_sha256':binding_sha256(binding),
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
        'settle_s':guards.SETTLE_S, 'shared_slot':guards.SHARED_SLOT,
        'day_basis':'local_window_cumulative_key', 'source_code_pins':guards.code_pins()}
    plan['plan_sha256']=sha(canonical(plan))
    return plan,images,cfg


async def execute(plan,images,cfg,*,go_ref,expected_plan,max_run_vnd,
                  output=None,fence=None,transport=None,key_reader=None,ledger=None,
                  sleep=asyncio.sleep,slot_path=None,clean_before=False,monotonic=None,approval=None):
    # Không có đường live vô tình mở từ --run hoặc import. MockTransport không I/O thật.
    if not isinstance(transport,httpx.MockTransport) and not guards.LIVE_PROBE_ENABLED:
        raise ValueError('live_probe_closed_pending_review_GO')
    fixture=isinstance(transport,httpx.MockTransport)
    if fixture and not callable(key_reader):
        raise ValueError('fixture_key_reader_required')
    if not fixture and (not isinstance(approval,ProbeApprovalFile) or key_reader is not None):
        raise ValueError('live_probe_GO_file_required')
    if not fixture and approval.main_root.resolve()!=Path(cfg.main_root).resolve():
        raise ValueError('GO_authority_root_mismatch')
    cap=Decimal(str(max_run_vnd))
    if (not isinstance(go_ref,str) or not go_ref.strip() or not cap.is_finite() or not 0<cap<=60
            or expected_plan!=plan.get('plan_sha256')):
        raise ValueError('GO_or_plan_or_cap_mismatch')
    day=ledger.day if ledger is not None else lambda:datetime.now(ZoneInfo('Asia/Bangkok')).date().isoformat()
    if approval is not None:
        if not isinstance(approval,ProbeApprovalFile):raise ValueError('GO_file_required')
        approval.verify(plan,day(),max_run_vnd=cap,go_ref=go_ref)
    guards.verify_plan(plan,images,cfg)
    if (plan['model']!=MODEL or plan['max_tokens']!=60 or plan['requests']!=3
            or [r['case'] for r in plan['rows']]!=['D02','D02','D03']
            or model_key_path(MODEL,cfg.brain['model_key_paths'])!=KEY_PATH):
        raise ValueError('invalid_plan')
    output,fence=guards.verify_run_paths(plan,cfg,output,fence)
    # Chặn cả artifact cũ trước mở ledger/slot/key/HTTP; O_EXCL vẫn là chốt cuối.
    if output.exists() or fence.exists():
        raise FileExistsError('run_artifact_exists')
    ledger=ledger or BudgetLedger(cfg.cost['ledger_path'],cfg.cost['daily_vnd'])
    pending,remaining=guards.ledger_admission(ledger)
    slot=RunSlot(slot_path or Path(cfg.main_root)/guards.SHARED_SLOT,day=ledger.day)
    slot.acquire(go_ref=go_ref,plan_sha256=expected_plan,port=None,task='T5.40',
        ledger_day=ledger.day(),clean_before=clean_before is True and pending==0,
        daily_remaining_vnd=remaining,max_run_vnd=cap)
    if approval is not None:
        slot.guard=lambda:approval.verify(plan,ledger.day(),max_run_vnd=cap,go_ref=go_ref)
    # Không ghi key/stamp; cùng reader cho POST và GET. Đổi ngày/file/slot chặn trước I/O mới.
    reader=key_reader if key_reader is not None else PinnedKey(slot)
    budget=ExperimentBudget(ledger,run_cap=cap,arm_cap=cap)
    budget.admission_guard=slot.require
    gate=budget.arm('A')
    report={'task':'T5.40','plan':plan,'go_ref':go_ref,'state':'preflight','started_at':now(),
            'post_count':0,'rows':[],'max_run_vnd':str(cap),'slot_released':False,
            'approval_sha256':approval.sha256 if approval is not None else None,
            'offline_fixture':fixture}
    engine=None;current=None;client=None;journal=None
    clock=monotonic or asyncio.get_running_loop().time
    async def on_request(req):
        slot.require()
        if req.method=='POST':
            if (budget.reason or current is None or current['sent'] or report['post_count']>=3
                    or req.url.path!='/v1/messages'):
                raise RuntimeError('POST_admission_stopped')
            current['sent']=True;current['sent_at']=now();report['post_count']+=1;journal.save()
    async def on_response(res):
        if res.request.method=='POST':current['http_status']=res.status_code
    try:
        exclusive_json(fence,{'task':'T5.40','go_ref':go_ref,'plan_sha256':expected_plan,'at':now()})
        journal=Journal(output,report)
        client=httpx.AsyncClient(transport=transport,trust_env=False,follow_redirects=False,timeout=15,
            event_hooks={'request':[on_request],'response':[on_response]})
        usage=ShopUsage(slot=slot,key_reader=reader,day=ledger.day,
                       credit_to_vnd=cfg.cost['credit_to_vnd'],transport=transport)
        res=await client.get(cfg.cost['pricing_url']);res.raise_for_status()
        report['pricing_sha256']=sha(res.content)
        try:
            actual_binding=selected_binding(parse_pricing(res.content),model=MODEL,
                                            group=configured_group(cfg,MODEL))
            report['pricing_binding']=actual_binding
            report['pricing_binding_sha256']=binding_sha256(actual_binding)
        except ValueError:
            report['state']='blocked_pricing_invalid';return report
        if report['pricing_binding_sha256']!=plan['pricing_binding_sha256']:
            report['state']='blocked_pricing_changed';return report
        pricing=res.json()
        # Giữ đường estimator cũ; không để parser float làm mất thay đổi giá rất nhỏ.
        if selected_binding(pricing,model=MODEL,group=configured_group(cfg,MODEL))!=actual_binding:
            report['state']='blocked_pricing_invalid';return report
        policy=replace(cfg.policy,light_model=MODEL,light_hedge_model=MODEL,
            heavy_model=MODEL,heavy_hedge_model=MODEL,hedge_enabled=False,max_output_tokens=60)
        rates,groups=resolve_model_rates(replace(cfg,policy=policy),pricing)
        report.update(rate=rates[MODEL],group=groups[MODEL],pricing_version=pricing.get('pricing_version'))
        upper=[Decimal(reserve_request(rates[MODEL],r['prompt'],plan['system'],images[r['ordinal']],(),60,
                cfg.cost['credit_to_vnd'])) for r in plan['rows']]
        report['reserve_each_vnd']=[str(x) for x in upper]
        if sum(upper)>cap:
            report['state']='blocked_reserve_over_cap';return report
        report['shop_before']=await usage();budget.checkpoint(report['shop_before'])
        previous=report['shop_before'];journal.save()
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
        for spec in plan['rows']:
            guards.verify_plan(plan,images,cfg)  # Ngoài timer TTFT, không thêm đọc code vào HTTP hook.
            slot.require()
            current={'ordinal':spec['ordinal'],'case':spec['case'],'sent':False,'http_status':None,
                     'header_ms':None,'ttft_ms':None,'answer':'','shop_before':previous,'events':[]}
            report['rows'].append(current)
            engine.trace=lambda ev:current['events'].append(ev)
            try:
                await engine.generate(spec['prompt'],system=plan['system'],image=images[spec['ordinal']],
                                      on_text=discard,budget=gate)
                current['state']='complete'
            except asyncio.CancelledError:
                current['state']='cancelled';budget.stop('cancelled')
            except Exception as exc:
                current['state']='error';current['error_type']=type(exc).__name__
            finally:
                await engine.wait_drained()  # EOF/usage trước GET; không đóng stream để kết thúc sớm.
            ends=[e for e in current['events'] if e['type']=='attempt_end']
            current['attempt']=ends[-1] if ends else None
            if ends:current['ledger']=ledger.cost_snapshot([ends[-1]['attempt_id']])['requests'].get(ends[-1]['attempt_id'])
            current['shop_after']=await usage();previous=current['shop_after'];journal.save()
            bad_result=(current['state']!='complete' or not ends or ends[-1].get('usage') is None
                    or not current.get('ledger') or current['ledger']['status'] not in ('final','estimated'))
            try:
                budget.checkpoint(previous)  # Mẫu lỗi/unknown vẫn cập nhật max_seen.
            except ValueError as exc:
                code=safe_error_code(exc)
                if bad_result and code in {'unknown','checkpoint_pending'}:
                    report['state']='stopped_after_error_or_unknown';report['error_code']=code
                    break
                raise
            if bad_result:
                report['state']='stopped_after_error_or_unknown';break
        else:report['state']='complete'
    except asyncio.CancelledError:
        budget.stop('cancelled');report['state']='cancelled'
    except Exception as exc:
        budget.stop('runner_error');report['state']='runner_error';report['error_type']=type(exc).__name__
        report['error_code']=safe_error_code(exc)
    finally:
        async def cleanup():
            # L-36: pump phải xong trước đóng HTTP. Hủy caller không hủy cleanup.
            provider_closed=False
            try:
                if engine is not None:
                    await engine.wait_drained()
                    await engine.aclose()
                if client is not None:await client.aclose()
                provider_closed=client is None or client.is_closed
                shutdown_at=clock()
                async def stop_new():pass  # Vòng POST đã kết thúc.
                async def shutdown():return {'stopped':provider_closed,'provider_closed':provider_closed}
                async def drain():
                    rows=ledger.cost_snapshot(budget.owners)['requests']
                    return dict(pending_ids=[k for k,v in rows.items() if v['status']=='reserved'],
                        reserved_count=guards.ledger_admission(ledger)[0],
                        reserved_vnd=sum(float(v['vnd']) for v in rows.values() if v['status']=='reserved'),
                        engine_pending=bool(engine and engine.pending))
                async def wait_until(offset):await sleep(max(0,shutdown_at+offset-clock()))
                if journal is not None and budget.shop_baseline is not None:
                    finalizer=RunFinalizer(budget=budget,driver=SimpleNamespace(drain=drain),
                        controller=SimpleNamespace(stop_new_turns=stop_new,shutdown=shutdown),usage=usage,
                        wait_until=wait_until,save=journal.save,key_path=KEY_PATH,
                        credit_to_vnd=cfg.cost['credit_to_vnd'],offsets=plan['settle_s'])
                    await finalizer.finish(report)
                    final=report['financial_finalization']
                    for k in ('shop_delta_vnd','ledger_vnd'):report[k]=final.get(k)
                    if final['state']!='SNAPSHOTS_COMPLETE':
                        report['state']='blocked_finalization'
                        report['finalization_error_code']=final.get('error_code',final.get('reason'))
                    elif report['state']=='complete' and not final['eligible_for_reconciliation_review']:
                        report['state']='stopped_finalization_gate'
                # Cleanup != đối soát: unknown/usage lỗi giữ trạng thái, nhưng không còn I/O
                # thì có thể trả slot. Reserved/pump còn sống hoặc slot đổi thì giữ file.
                report['cleanup']={**await drain(),'provider_closed':provider_closed}
                if journal is not None:journal.save()  # Bằng chứng bền trước unlink slot.
                slot.release_probe(cleanup=report['cleanup'])
                report['slot_released']=True
            except BaseException as exc:
                report['cleanup_error_type']=type(exc).__name__
                report['cleanup_error_code']=safe_error_code(exc)
                report['state']='blocked_cleanup'
            finally:
                slot.abandon_handle()
                report['usage_checkpoints']=budget.usage_checkpoints
                report['max_seen_delta_vnd']=str(budget.shop_delta)
                report['shop_excess_vnd']=str(budget.shop_excess_vnd)
                report['admission_exposure_vnd']=str(budget.totals()[0])
                report['ended_at']=now()
                if journal is not None:journal.save()
        finishing=asyncio.create_task(cleanup())
        while True:
            try:
                await asyncio.shield(finishing)
                break
            except asyncio.CancelledError:
                budget.stop('cancelled')
                report['cancelled_during_cleanup']=True
                # Không mở POST mới; giữ slot tới khi chính cleanup hoàn tất.
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',action='store_true');p.add_argument('--go-ref',default='')
    p.add_argument('--expected-plan',default='');p.add_argument('--max-run-vnd',default='60')
    p.add_argument('--go-file',type=Path);p.add_argument('--go-sha256')
    p.add_argument('--clean-before',action='store_true')
    p.add_argument('--output',type=Path,help='Report mới; được ghim vào plan')
    p.add_argument('--fence',type=Path,help='Fence mới dùng một lần; được ghim vào plan')
    p.add_argument('--pricing-file',type=Path,help='JSON /pricing đã duyệt; ghim SHA256 nguyên byte')
    args=p.parse_args(argv)
    if args.run and not guards.LIVE_PROBE_ENABLED:
        raise SystemExit('live_probe_closed_pending_review_GO')
    if args.run and (not args.go_file or not args.go_sha256 or not args.clean_before):
        raise SystemExit('GO_file_hash_and_clean_before_required')
    if args.pricing_file is None:
        raise SystemExit('pricing_file_required')
    if args.output is None or args.fence is None:
        raise SystemExit('output_and_fence_required')
    plan,images,cfg=build_plan(pricing_file=args.pricing_file,output=args.output,fence=args.fence)
    if not args.run:
        print(json.dumps(plan,ensure_ascii=False,indent=2));return
    result=asyncio.run(execute(plan,images,cfg,go_ref=args.go_ref,expected_plan=args.expected_plan,
                              max_run_vnd=args.max_run_vnd,clean_before=args.clean_before,output=args.output,fence=args.fence,
                              approval=ProbeApprovalFile(args.go_file,args.go_sha256,Path(cfg.main_root))))
    print(json.dumps({k:result.get(k) for k in ('state','post_count','shop_delta_vnd','ledger_vnd','error_type','error_code','finalization_error_code','slot_released','cleanup_error_type')}))

if __name__=='__main__':main()
