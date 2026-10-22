"""Probe T4.60 duy nhất theo GO lead 03:01; không dùng để benchmark/lặp tự động."""
import argparse
import asyncio
from dataclasses import replace
from datetime import datetime
from decimal import Decimal
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess

import httpx
from PIL import Image

from server.brain.async_provider import AsyncProvider
from server.brain.config import load_config
from server.brain.engine import BrainEngine
from server.brain.ledger import BudgetLedger, TurnBudgetGate
from server.brain.profiles import load_profiles
from server.brain.providers import ProviderError
from server.brain.runtime import resolve_model_rates
from server.brain.usage_estimation import reserve_request
from server.voice.spike.shop_usage import snapshot

MAIN = Path('/home/duckcy/work/live-assistant')
OUT = Path(__file__).with_name('t4.60-probe-20261023.json')
MODEL = 'claude-haiku-5-5'
PROMPT = 'Viết lại câu đầu cho dễ hiểu, giữ nguyên các con số.'


def now():
    return datetime.now().astimezone().isoformat()


async def run():
    # Exclusive persistent fence: kể cả crash/timeout không được chạy lại POST.
    with OUT.open('x', encoding='utf-8') as out:
        json.dump({'started_at': now(), 'state': 'started_no_retry'}, out)
    report = {'started_at': now(), 'state': 'preflight', 'model': MODEL,
              'main_commit': subprocess.check_output(['git', '-C', str(MAIN), 'rev-parse', 'HEAD'], text=True).strip(),
              'http_status': None, 'header_ms': None, 'ttft_ms': None,
              'post_count': 0, 'answer': '', 'events': []}
    def save():
        OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    try:
        config_path = MAIN / 'config/config.toml'
        config = load_config(config_path)
        profile = load_profiles(MAIN / 'profiles').get('viet-tai-lieu')
        source = MAIN / 'tests/fixtures/g2/docs-02.png'
        with Image.open(source) as im:
            buf = BytesIO(); im.convert('RGB').save(buf, format='JPEG', quality=90)
            image = buf.getvalue(); dimensions = im.size
        report.update(profile=profile.id, prompt=PROMPT, system_prompt=profile.system_prompt,
                      system_sha256=hashlib.sha256(profile.system_prompt.encode()).hexdigest(),
                      fixture='tests/fixtures/g2/docs-02.png', fixture_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                      jpeg_quality=90, jpeg_sha256=hashlib.sha256(image).hexdigest(), dimensions=dimensions,
                      max_tokens=60, cap_vnd=20, credit_to_vnd=config.cost['credit_to_vnd'])
        async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=15) as pricing_client:
            response = await pricing_client.get(config.cost['pricing_url'])
            response.raise_for_status(); pricing = response.json()
        policy = replace(config.policy, light_model=MODEL, heavy_model=MODEL,
                         light_hedge_model=MODEL, heavy_hedge_model=MODEL,
                         hedge_enabled=False, max_output_tokens=60)
        rates, groups = resolve_model_rates(replace(config, policy=policy), pricing)
        upper = reserve_request(rates[MODEL], PROMPT, profile.system_prompt, image, (), 60,
                                config.cost['credit_to_vnd'])
        report.update(pricing_version=pricing.get('pricing_version'), group=groups[MODEL],
                      rate=rates[MODEL], upper_vnd=upper)
        if Decimal(upper) > 20:
            report['state'] = 'blocked_reserve_over_20'; return
        ledger = BudgetLedger(config.cost['ledger_path'], config.cost['daily_vnd'])
        gate = TurnBudgetGate(ledger, 'T4.60-probe-20261023', cap_vnd=20)
        report['shop_before'] = snapshot(config=config_path, ledger_path=ledger.path)
        save()
        async def request_hook(request):
            if request.method != 'POST' or report['post_count'] != 0:
                raise RuntimeError('probe_one_post_only')
            report['post_count'] += 1; report['sent_at'] = now(); save()
        async def response_hook(response):
            report['http_status'] = response.status_code
        class CaptureProvider(AsyncProvider):
            async def stream_with_deadlines(self, *args, **kwargs):
                async for event in super().stream(*args, **kwargs):
                    if event.kind == 'headers': report['header_ms'] = event.elapsed_s * 1000
                    if event.kind == 'text':
                        if report['ttft_ms'] is None: report['ttft_ms'] = event.elapsed_s * 1000
                        report['answer'] += event.text
                    yield event
        async with httpx.AsyncClient(trust_env=False, follow_redirects=False,
                event_hooks={'request': [request_hook], 'response': [response_hook]}) as client:
            provider = CaptureProvider(client=client)
            def trace(event):
                report['events'].append(event); save()
            engine = BrainEngine(provider, ledger, rates, policy, trace=trace,
                                 credit_to_vnd=config.cost['credit_to_vnd'], reserve_estimator=reserve_request)
            async def discard_output(text): pass
            try:
                await engine.generate(PROMPT, system=profile.system_prompt, image=image,
                                      on_text=discard_output, budget=gate)
                report['state'] = 'complete'
            except ProviderError as exc:
                report['state'] = str(exc)
            finally:
                # Không huỷ HTTP khi caller timeout; chờ drain/settle theo L-36.
                await engine.wait_drained()
                await engine.aclose()
                report['ended_at'] = now(); save()
        # Một GET sau khi stream đã hết và ledger đã settle, không poll/retry.
        report['shop_after'] = snapshot(config=config_path, ledger_path=ledger.path)
        end = next(e for e in reversed(report['events']) if e['type'] == 'attempt_end')
        report['attempt'] = end
        report['ledger_request'] = ledger.snapshot()['requests'][end['attempt_id']]
        delta = ((Decimal(str(report['shop_after']['total_usage_cents'])) -
                  Decimal(str(report['shop_before']['total_usage_cents']))) / 100 *
                 Decimal(str(config.cost['credit_to_vnd'])))
        actual = Decimal(str(report['ledger_request']['vnd']))
        report.update(shop_delta_vnd=str(delta), ledger_delta_vnd=str(actual),
                      ledger_minus_shop_vnd=str(actual-delta),
                      difference_pct=str((actual-delta)/delta*100) if delta else None)
    except Exception as exc:
        # Không ghi exception repr/message có khả năng mang request/header.
        report['runner_error_type'] = type(exc).__name__
    finally:
        save()
    print(json.dumps({k: report.get(k) for k in ('state', 'post_count', 'http_status', 'header_ms',
          'ttft_ms', 'shop_delta_vnd', 'ledger_delta_vnd', 'runner_error_type')}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--go-t460-lead-0301', action='store_true', required=True)
    parser.parse_args()
    asyncio.run(run())
