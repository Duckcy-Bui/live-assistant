"""T5.70: dùng cổng selected_rates_v1 và run_paths đã review của T5.40.

Không đọc key/ledger/model. GET public không auth chỉ được caller đã có GO/slot gọi.
"""
import json
import os
from pathlib import Path
import re
import stat

import httpx

from .bench_t478 import exclusive_json, now
from .t540_guards import run_paths, verify_run_paths
from .t540_pricing import (PIN_KIND, parse_pricing, selected_binding, binding_sha256,
                           validate_binding, configured_group)
from .t570_plan import canonical, digest


def price_fields(config, raw, pricing):
    """Raw SHA là provenance; giá đưa vào estimator phải khớp Decimal binding, không mất chữ số."""
    if not isinstance(raw, bytes) or not raw:
        raise ValueError('pricing_raw_required')
    model = config.policy.light_model
    group = configured_group(config, model)
    binding = selected_binding(parse_pricing(raw), model=model, group=group)
    if selected_binding(pricing, model=model, group=group) != binding:
        raise ValueError('pricing_float_representation_changed')
    return dict(pricing_sha256=digest(raw), pricing_pin_kind=PIN_KIND, pricing_binding=binding,
                pricing_binding_sha256=binding_sha256(binding))


def verify_price_plan(config, plan, raw, pricing):
    execution = plan.get('execution', {})
    if (execution.get('pricing_pin_kind') != PIN_KIND or
            not isinstance(execution.get('pricing_sha256'), str) or
            re.fullmatch('[0-9a-f]{64}', execution['pricing_sha256']) is None):
        raise ValueError('pricing_raw_and_binding_required')
    validate_binding(execution.get('pricing_binding'), model=config.policy.light_model,
                     group=configured_group(config, config.policy.light_model))
    expected = price_fields(config, raw, pricing)
    if any(execution.get(k) != v for k, v in expected.items()):
        raise ValueError('pricing_snapshot_or_binding_changed')


def artifact_paths(config, plan, output=None, fence=None, *, child=False):
    output, fence = verify_run_paths(plan, config, output, fence)
    startup = output.with_name(output.name + '.startup.json')
    parent = output.with_name(output.name + '.parent.json')
    # Các file dẫn xuất cũng không được là symlink/đè lên fence hoặc lẫn nhau.
    for derived in (startup, parent):
        run_paths(config.root, derived, fence)
    if len({output, fence, startup, parent}) != 4:
        raise ValueError('run_artifacts_collide')
    protected = (output, startup) if child else (output, startup, parent, fence)
    if any(os.path.lexists(path) for path in protected):
        raise FileExistsError('run_artifact_exists')
    return output, fence


def create_fence(fence, plan, go_ref):
    exclusive_json(fence, dict(task='T5.70', plan_sha256=plan['sha256'], go_ref=go_ref,
                               pid=os.getpid(), at=now()))


def verify_parent_fence(fence, plan, slot, go_ref):
    fd = os.open(fence, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
        if (not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_uid != os.getuid() or
                stat.S_IMODE(meta.st_mode) != 0o600 or meta.st_size > 8192):
            raise ValueError('parent_fence_invalid')
        raw = os.read(fd, 8193)
        doc = json.loads(raw)
        if (not isinstance(doc, dict) or doc.get('task') != 'T5.70' or doc.get('plan_sha256') != plan['sha256'] or
                doc.get('go_ref') != go_ref or type(doc.get('pid')) is not int or
                doc['pid'] != slot.record['pid']):
            raise ValueError('parent_fence_scope_changed')
    finally:
        os.close(fd)


def verify_inherited_price(plan, evidence):
    expected = plan['execution']
    if (not isinstance(evidence, dict) or set(evidence) != {
            'state', 'pricing_sha256', 'pricing_binding_sha256'} or
            evidence.get('state') != 'MATCH' or
            evidence.get('pricing_binding_sha256') != expected['pricing_binding_sha256'] or
            not isinstance(evidence.get('pricing_sha256'), str) or
            re.fullmatch('[0-9a-f]{64}', evidence['pricing_sha256']) is None):
        raise ValueError('parent_pricing_evidence_required')


async def check_live_price(config, plan, slot, evidence, *, transport=None):
    """Đúng một GET không auth/redirect/retry, trước key/usage/provider/voice/spawn.

    Body GET được dùng cho cả raw provenance và Decimal/float binding check.
    Chỉ evidence số/giá/version đi vào journal, không body/ngoại lệ tự do.
    """
    evidence.clear(); evidence['state'] = 'CHECKING'
    async def request_guard(request):
        slot.require()
        if request.method != 'GET' or str(request.url) != config.cost['pricing_url'] or any(
                k in request.headers for k in ('authorization', 'x-api-key')):
            raise ValueError('pricing_public_get_only')
    async with httpx.AsyncClient(transport=transport, trust_env=False, follow_redirects=False,
                                 timeout=15, event_hooks={'request': [request_guard]}) as client:
        response = await client.get(config.cost['pricing_url'])
        response.raise_for_status()
        evidence['pricing_sha256'] = digest(response.content)
        try:
            binding = selected_binding(parse_pricing(response.content), model=config.policy.light_model,
                                       group=configured_group(config, config.policy.light_model))
            evidence.update(pricing_binding=binding, pricing_binding_sha256=binding_sha256(binding))
            if evidence['pricing_binding_sha256'] != plan['execution']['pricing_binding_sha256']:
                evidence['state'] = 'CHANGED'
                raise ValueError('pricing_binding_changed')
            pricing = response.json()
            if selected_binding(pricing, model=config.policy.light_model,
                                group=configured_group(config, config.policy.light_model)) != binding:
                raise ValueError('pricing_float_representation_changed')
        except ValueError:
            if evidence['state'] != 'CHANGED':
                evidence['state'] = 'INVALID'
            raise
    slot.require()
    evidence['state'] = 'MATCH'
    return pricing
