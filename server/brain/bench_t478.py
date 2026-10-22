"""T4.78: mặc định chỉ lập kế hoạch offline; --run cần GO riêng sau T4.56."""
import argparse
import asyncio
from dataclasses import asdict, replace
from datetime import datetime
from decimal import Decimal
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import subprocess
import unicodedata
from uuid import uuid4

import httpx
from PIL import Image, __version__ as PIL_VERSION

from .async_provider import AsyncProvider
from .config import load_config
from .costs import estimate
from .ledger import BudgetLedger, TurnBudgetGate
from .profiles import load_profiles
from .providers import ProviderError, Usage
from .runtime import resolve_model_rates
from .usage_estimation import interrupted_usage

MAIN = Path('/home/duckcy/work/live-assistant')
MODEL = 'claude-haiku-4-5-20251001'
CASES = ('C03', 'D02', 'G01', 'D01')
SIZES = {'a': (1280, 720), 'b': (1456, 819)}
CAP = Decimal('300')
FENCE = MAIN/'server/brain/runtime-data/t4.78.started.json'
RESULT = Path(__file__).with_name('t4.78-result.json')


def now(): return datetime.now().astimezone().isoformat()
def sha(data): return hashlib.sha256(data).hexdigest()
def canonical(value): return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def jpeg(source, variant):
    with Image.open(source) as loaded:
        if loaded.size != SIZES['a']: raise ValueError('fixture_dimensions_changed')
        im = loaded.convert('RGB')
        if variant == 'b': im = im.resize(SIZES['b'], Image.Resampling.LANCZOS)
        elif variant != 'a': raise ValueError('invalid_variant')
        out = BytesIO(); im.save(out, 'JPEG', quality=90)
    return out.getvalue()


def build_plan(main=MAIN):
    """Chỉ đọc config/profile/fixture; không key, ledger hoặc mạng."""
    main = Path(main)
    config = load_config(main/'config/config.toml')
    catalog = load_profiles(main/'profiles')
    case_file = main/'tests/fixtures/g2/cases.json'
    cases = json.loads(case_file.read_text())['guidance']
    selected, images = {}, {}
    for cid in CASES:
        matches = [c for c in cases if c['id'] == cid]
        if len(matches) != 1: raise ValueError('fixture_case_not_unique')
        case = matches[0]
        source = main/'tests/fixtures/g2'/case['image']
        if source.parent != main/'tests/fixtures/g2' or source.suffix != '.png':
            raise ValueError('invalid_fixture_path')
        profile = catalog.get(case['profile'])
        selected[cid] = {'case': cid, 'profile': profile.id, 'prompt': case['question'],
                         'system': profile.system_prompt, 'system_sha256': sha(profile.system_prompt.encode()),
                         'history': [], 'frame_hint': None, 'image': case['image'],
                         'fixture_sha256': sha(source.read_bytes()), 'must_include': case['must_include']}
        for variant in SIZES: images[cid, variant] = jpeg(source, variant)
    rows = []
    for repetition in range(1, 4):
        for cid in CASES:
            # AB, BA, AB: không gom toàn bộ A trước B; mỗi request là một lượt độc lập.
            for variant in ('a', 'b') if repetition % 2 else ('b', 'a'):
                rows.append({**selected[cid], 'repetition': repetition, 'variant': variant,
                             'dimensions': list(SIZES[variant]), 'jpeg_quality': 90,
                             'jpeg_sha256': sha(images[cid, variant]), 'jpeg_bytes': len(images[cid, variant]),
                             'ordinal': len(rows)+1})
    plan = {'schema_version': 1, 'task': 'T4.78', 'model': MODEL, 'cap_vnd': str(CAP),
            'requests': 24, 'max_tokens': config.policy.max_output_tokens,
            'main_commit': subprocess.check_output(['git','-C',str(main),'rev-parse','HEAD'],text=True).strip(),
            'config_sha256': sha((main/'config/config.toml').read_bytes()),
            'cases_sha256': sha(case_file.read_bytes()), 'pillow_version': PIL_VERSION,
            'runner_sha256': sha(Path(__file__).read_bytes()),
            'credit_to_vnd': config.cost['credit_to_vnd'], 'rows': rows}
    plan['plan_sha256'] = sha(canonical(plan))
    return plan, images, config


def quick_check(answer, needles):
    def norm(value): return ' '.join(unicodedata.normalize('NFC', value).casefold().split())
    normalized = norm(answer)
    hits = [{'text': needle, 'found': norm(needle) in normalized} for needle in needles]
    return {'method': 'NFC_casefold_whitespace_substring_keep_accents',
            'all_found': all(h['found'] for h in hits), 'items': hits,
            'manual_review_required': True}


def input_bound(row):
    # Cùng công thức admission runtime; kích thước bench đã pin, không mở rộng jpeg_dimensions.
    width, height = row['dimensions']
    if (width, height) not in SIZES.values(): raise ValueError('unapproved_dimensions')
    return 256 + len(row['prompt'].encode()) + len(row['system'].encode()) + max(1600, math.ceil(width*height/512)+128)


def upper_cost(row, rate, max_tokens, exchange):
    rate = dict(rate)
    rate['input'] = max(rate['input'], rate.get('cacheWrite') or 0, rate.get('cacheRead') or 0)
    return estimate(Usage(input_bound(row), max_tokens), rate,
                    adjustment=rate.get('adjustment', 1), credit_to_vnd=exchange)['vnd']


def exclusive_json(path, value):
    """Fence bền trước mọi network; không xoá hoặc tái dùng sau lỗi/crash."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(value, f, ensure_ascii=False, indent=2); f.flush(); os.fsync(f.fileno())
    parent = os.open(path.parent, os.O_DIRECTORY)
    try: os.fsync(parent)
    finally: os.close(parent)


class Journal:
    def __init__(self, path, data):
        self.path, self.data = Path(path), data
        exclusive_json(self.path, data)
    def save(self):
        # Tệp phụ duy nhất trong thư mục artifact của mình, replace nguyên tử.
        temp = self.path.with_name(self.path.name+'.'+uuid4().hex+'.tmp')
        exclusive_json(temp, self.data)
        os.replace(temp, self.path)
        fd = os.open(self.path.parent, os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)


def selected_key_reader(config):
    # Config loader kiểm allowlist; không đọc key TTS để đo LLM nếu hai key tách nhau sau này.
    path = Path(config.brain['key_path']).expanduser()
    def read():
        key = path.read_text().strip()
        if not key or '\r' in key or '\n' in key: raise ProviderError('invalid_key')
        return key
    return read


async def wait_task(task, seconds):
    await asyncio.wait_for(asyncio.shield(task), seconds)


async def execute(plan, images, config, *, go_ref, expected_plan, output=RESULT, fence=FENCE,
                  transport=None, key_reader=None, ledger=None, active_timeout_s=30, drain_timeout_s=90,
                  wait_for_completion=wait_task):
    """Chỉ gọi sau GO; transport/key/ledger/fence inject cho test offline."""
    unsigned = {k:v for k,v in plan.items() if k != 'plan_sha256'}
    if (not go_ref.strip() or expected_plan != plan['plan_sha256']
            or sha(canonical(unsigned)) != expected_plan):
        raise ValueError('GO_or_plan_mismatch')
    if plan['model'] != MODEL or len(plan['rows']) != 24 or plan['cap_vnd'] != str(CAP):
        raise ValueError('invalid_plan')
    for row in plan['rows']:
        if sha(images[row['case'],row['variant']]) != row['jpeg_sha256']:
            raise ValueError('image_changed')
    exclusive_json(fence, {'task':'T4.78', 'go_ref':go_ref, 'plan_sha256':expected_plan, 'at':now()})
    report = {'task':'T4.78','state':'started','started_at':now(),'go_ref':go_ref,'plan':plan,
              'post_count':0,'rows':[], 'shop_before':None,'shop_after':None}
    journal = Journal(output, report)
    reader = key_reader or selected_key_reader(config)
    current = None
    ledger = ledger or BudgetLedger(config.cost['ledger_path'],config.cost['daily_vnd'])
    gate = TurnBudgetGate(ledger,'T4.78:'+expected_plan,cap_vnd=CAP)
    async def request_hook(request):
        if request.method == 'POST':
            if (current is None or current['sent'] or report['post_count'] >= 24
                    or request.url.path != '/v1/messages'):
                raise RuntimeError('unexpected_or_duplicate_POST')
            current['sent']=True; current['sent_at']=now(); report['post_count']+=1; journal.save()
    async def response_hook(response):
        if response.request.method == 'POST': current['http_status']=response.status_code
    async with httpx.AsyncClient(transport=transport,trust_env=False,follow_redirects=False,timeout=15,
            event_hooks={'request':[request_hook], 'response':[response_hook]}) as client:
        async def usage_snapshot():
            response=await client.get('https://api.shopaikey.com/v1/dashboard/billing/usage',
                                      headers={'Authorization':'Bearer '+reader()})
            if response.status_code != 200: raise RuntimeError('usage_HTTP_error')
            cents=Decimal(str(response.json()['total_usage']))
            if not cents.is_finite() or cents < 0: raise ValueError('invalid_usage_total')
            return {'at':now(),'total_usage_cents':str(cents),
                    'vnd':str(cents/100*Decimal(str(config.cost['credit_to_vnd'])))}
        try:
            pricing_response=await client.get(config.cost['pricing_url'])
            pricing_response.raise_for_status(); pricing=pricing_response.json()
            policy=replace(config.policy,light_model=MODEL,heavy_model=MODEL,
                           light_hedge_model=MODEL,heavy_hedge_model=MODEL)
            rates,groups=resolve_model_rates(replace(config,policy=policy),pricing);rate=rates[MODEL]
            report.update(pricing_version=pricing.get('pricing_version'),group=groups[MODEL],rate=rate)
            report['shop_before']=await usage_snapshot();journal.save()
            provider=AsyncProvider(client=client,key_reader=reader)
            # T4.75 có thể được gộp trước GO; bảng Haiku4.5 mặc định trống.
            if hasattr(provider,'model_requests'):
                provider.model_requests=config.brain.get('model_requests',{})
            for spec in plan['rows']:
                row={**spec,'request_id':str(uuid4()),'sent':False,'http_status':None,'header_ms':None,
                     'ttft_ms':None,'answer':'','usage':None,'cost_status':'reserved','outcome':'reserving'}
                upper=upper_cost(spec,rate,plan['max_tokens'],config.cost['credit_to_vnd'])
                row['reserved_vnd']=upper
                if not await gate.reserve(row['request_id'],upper):
                    report.update(state='budget_denied',stopped_before_ordinal=spec['ordinal']);break
                current=row;report['rows'].append(row);journal.save()
                usage=None;usage_source=None;bytes_at_usage=0;complete=False;forced=False
                async def pump():
                    nonlocal usage,usage_source,bytes_at_usage,complete
                    async for event in provider.stream(MODEL,spec['prompt'],system=spec['system'],history=(),
                            image=images[spec['case'],spec['variant']],max_tokens=plan['max_tokens'],
                            header_timeout_s=config.policy.header_timeout_s,read_idle_timeout_s=config.policy.stream_idle_timeout_s):
                        if event.kind=='headers':row['header_ms']=event.elapsed_s*1000
                        elif event.kind=='text':
                            if row['ttft_ms'] is None:row['ttft_ms']=event.elapsed_s*1000
                            row['answer']+=event.text
                        elif event.kind=='usage':
                            usage,usage_source=event.usage,event.usage_source
                            bytes_at_usage=len(row['answer'].encode())
                        elif event.kind=='done':
                            complete=True;row['elapsed_ms']=event.elapsed_s*1000
                    if not complete:raise ProviderError('truncated_stream')
                task=asyncio.create_task(pump())
                try:
                    try:await wait_for_completion(task,active_timeout_s)
                    except TimeoutError:
                        row['drain_started_at']=now();journal.save()
                        try:await wait_for_completion(task,drain_timeout_s)
                        except TimeoutError:
                            forced=True;task.cancel();await asyncio.gather(task,return_exceptions=True)
                            raise ProviderError('drain_90s') from None
                    row['outcome']='complete'
                except ProviderError as exc:
                    row['outcome']=str(exc)
                    reason={'stream_idle_timeout':'idle_30s','drain_90s':'drain_90s'}.get(row['outcome'])
                    if reason:
                        row['warning']={'level':'WARNING','reason':reason,'model':MODEL,'request_id':row['request_id']}
                except Exception as exc:row['outcome']='runner_'+type(exc).__name__
                finally:
                    if complete and usage is not None and not forced:
                        usage,basis=interrupted_usage(usage,usage_source,len(row['answer'].encode()),bytes_at_usage,input_bound(spec))
                        cost=estimate(usage,rate,adjustment=rate.get('adjustment',1),credit_to_vnd=config.cost['credit_to_vnd'])
                        row['usage_basis']=basis
                        if cost is not None:
                            gate.settle(row['request_id'],cost['vnd'],'estimated')
                        else:gate.mark_unknown(row['request_id'])
                    else:gate.mark_unknown(row['request_id'])
                    row['usage']=asdict(usage) if usage else None
                    account=ledger.snapshot()['requests'][row['request_id']]
                    row.update(vnd=account['vnd'],cost_status=account['status'],ended_at=now(),
                               quick_check=quick_check(row['answer'],spec['must_include']))
                    journal.save()
                if row['outcome']!='complete' or row['cost_status']=='unknown':
                    report['state']='stopped_after_error';break
            else:report['state']='complete'
        except Exception as exc:
            report.update(state='runner_error',error_type=type(exc).__name__)
        finally:
            if report['shop_before'] is not None:
                try:report['shop_after']=await usage_snapshot()
                except Exception as exc:report['shop_after_error_type']=type(exc).__name__
            ids=[r['request_id'] for r in report['rows']]
            accounts=ledger.cost_snapshot(ids)['requests']
            total=sum((Decimal(r['vnd']) for r in accounts.values()),Decimal(0))
            report.update(ledger_vnd=str(total),unknown_vnd=str(sum((Decimal(r['vnd']) for r in accounts.values()
                          if r['status'] in {'unknown','reserved'}),Decimal(0))),ended_at=now())
            report['summary'] = [{
                'case':cid, 'variant':variant,
                'attempts':len(rows := [r for r in report['rows'] if r['case']==cid and r['variant']==variant]),
                'completed':sum(r['outcome']=='complete' for r in rows),
                'must_include_all_found':sum(r.get('quick_check',{}).get('all_found',False) for r in rows),
                'manual_review_required':True
            } for cid in CASES for variant in SIZES]
            if report['shop_after']:
                delta=Decimal(report['shop_after']['vnd'])-Decimal(report['shop_before']['vnd'])
                report.update(shop_delta_vnd=str(delta),ledger_minus_shop_vnd=str(total-delta),
                              difference_pct=str((total-delta)/delta*100) if delta else None)
            journal.save()
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true',help='Chỉ sau GO riêng của lead; mặc định không mạng')
    parser.add_argument('--go-ref',default='')
    parser.add_argument('--expected-plan',default='')
    args=parser.parse_args(argv)
    plan,images,config=build_plan()
    if not args.run:
        print(json.dumps(plan,ensure_ascii=False,indent=2));return 0
    if not args.go_ref or not args.expected_plan:
        parser.error('--run cần --go-ref và --expected-plan; không suy ra GO từ việc soạn script')
    result=asyncio.run(execute(plan,images,config,go_ref=args.go_ref,expected_plan=args.expected_plan))
    print(json.dumps({k:result.get(k) for k in ('state','post_count','ledger_vnd','shop_delta_vnd')},ensure_ascii=False))
    return 0 if result['state']=='complete' else 1


if __name__=='__main__':raise SystemExit(main())
