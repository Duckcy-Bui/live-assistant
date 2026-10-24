"""Ghim giá một model/nhóm, không ghim thứ tự danh sách của /pricing.

Raw SHA vẫn lưu làm provenance. Chỉ tập con được lead duyệt 24/10 23:30
quyết định giá được nhận; không làm tròn giá hoặc tự chọn nhóm khác.
"""
from decimal import Decimal, InvalidOperation
import json

from .bench_t478 import canonical, sha

PIN_KIND = 'selected_rates_v1'
PRICE_FIELDS = ('input', 'completion', 'cacheRead', 'cacheWrite', 'price')
# Giới hạn biểu diễn, không làm tròn giá; kiểm trước format(..., 'f').
MAX_NUMBER_CHARS = 256


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('pricing_duplicate_key')
        result[key] = value
    return result


def parse_pricing(raw):
    body = json.loads(raw, object_pairs_hook=_unique, parse_float=Decimal)
    if not isinstance(body, dict):
        raise ValueError('pricing_snapshot_not_object')
    return body


def _number(value, *, positive=False):
    if type(value) not in (int, float, Decimal):
        raise ValueError('pricing_number_invalid')
    if type(value) is int and value.bit_length() > MAX_NUMBER_CHARS * 4:
        raise ValueError('pricing_number_invalid')
    number = value if type(value) is Decimal else Decimal(str(value))
    if not number.is_finite() or number < 0 or (positive and number <= 0):
        raise ValueError('pricing_number_invalid')
    parts = number.as_tuple()
    digits, exponent = len(parts.digits), parts.exponent
    width = digits + exponent if exponent >= 0 else max(digits + 1, 2 - exponent)
    if (abs(exponent) > MAX_NUMBER_CHARS or digits > MAX_NUMBER_CHARS or
            width > MAX_NUMBER_CHARS):
        raise ValueError('pricing_number_invalid')
    if number == 0:
        return '0'
    text = format(number, 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


def selected_binding(pricing, *, model, group):
    try:
        version = pricing['pricing_version']
        if not isinstance(version, str) or not version.strip():
            raise ValueError('pricing_version_required')
        groups = pricing['groups']
        if not isinstance(groups, list):
            raise ValueError('pricing_groups_invalid')
        matches = [g for g in groups if g['name'] == group]
        if len(matches) != 1:
            raise ValueError('pricing_group_missing_or_duplicate')
        selected = matches[0]
        models = selected['models']
        if not isinstance(models, list):
            raise ValueError('pricing_models_invalid')
        matches = [m for m in models if m['name'] == model]
        if len(matches) != 1:
            raise ValueError('pricing_model_missing_or_duplicate')
        rate = matches[0]
        if type(rate['quotaType']) is not int or rate['quotaType'] != 0:
            raise ValueError('pricing_token_quota_required')
        return {
            'schema': 1, 'pricing_version': version,
            'group': {'name': group, 'ratio': _number(selected['ratio'], positive=True)},
            'model': {'name': model, **{k: _number(rate[k]) for k in PRICE_FIELDS}, 'quotaType': 0},
        }
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise ValueError('pricing_binding_invalid') from None


def binding_sha256(binding):
    return sha(canonical(binding))


def validate_binding(binding, *, model, group):
    """Chặn plan cũ/shape lạ, giá không chuẩn hoá, hoặc pin sang model/nhóm khác."""
    try:
        if (set(binding) != {'schema', 'pricing_version', 'group', 'model'} or
                type(binding['schema']) is not int or binding['schema'] != 1 or
                set(binding['group']) != {'name', 'ratio'} or
                set(binding['model']) != {'name', 'quotaType', *PRICE_FIELDS} or
                binding['group']['name'] != group or binding['model']['name'] != model):
            raise ValueError('pricing_binding_invalid')
        rate = dict(binding['model'])
        for key in PRICE_FIELDS:
            if type(rate[key]) is not str:
                raise ValueError('pricing_binding_invalid')
            rate[key] = Decimal(rate[key])
        if type(binding['group']['ratio']) is not str:
            raise ValueError('pricing_binding_invalid')
        rebuilt = selected_binding({'pricing_version': binding['pricing_version'], 'groups': [
            {'name': group, 'ratio': Decimal(binding['group']['ratio']), 'models': [rate]}]},
            model=model, group=group)
        if rebuilt != binding:
            raise ValueError('pricing_binding_not_canonical')
    except (KeyError, TypeError, InvalidOperation):
        raise ValueError('pricing_binding_invalid') from None


def configured_group(cfg, model):
    return cfg.cost.get('model_groups', {}).get(model, cfg.cost.get('claude_group', 'claude_code'))
