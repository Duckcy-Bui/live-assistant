"""T5.79: chỉ đọc artifact; không import runtime, mở ledger hay sửa số tiền."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path


def amount(value):
    value = Decimal(str(value))
    if not value.is_finite() or value < 0:
        raise ValueError('Tiền phải hữu hạn và không âm')
    return value


def no_header_evidence(event):
    """Thiếu trường cũ khác với trường đã ghi rõ null. Không suy từ output=0."""
    required = {'type', 'outcome', 'header_ms', 'ttft_ms', 'usage', 'cost', 'output_bytes'}
    if not required <= event.keys():
        return False
    return (event['type'] == 'attempt_end' and event['outcome'] == 'header_timeout'
            and all(event[k] is None for k in ('header_ms', 'ttft_ms', 'usage', 'cost'))
            and type(event['output_bytes']) is int and event['output_bytes'] == 0)


def classify_unknown(event, status):
    if status != 'unknown':
        return None
    return 'unknown_no_header' if no_header_evidence(event) else 'unknown_other'


def financial_summary(shop, ledger, unknown):
    shop, ledger, unknown = map(amount, (shop, ledger, unknown))
    if unknown > ledger:
        raise ValueError('Unknown lớn hơn tổng ledger')
    known = ledger - unknown
    pct = ((ledger - shop) / shop * 100) if shop else None
    return {
        'shop_vnd': str(shop), 'ledger_vnd': str(ledger), 'unknown_vnd': str(unknown),
        'known_vnd': str(known), 'shop_minus_known_vnd': str(shop - known),
        'difference_pct_full_ledger': str(pct) if pct is not None else None,
        'within_10pct_full_ledger': abs(pct) <= 10 if pct is not None else None,
        # Nhãn và tổng snapshot không phải bằng chứng để giải phóng reservation.
        'proposed_automatic_adjustment_vnd': '0', 'per_request_shop_cost': None,
    }


def input_only_bound(reserved, max_output, output_rate, admission_input_rate, *, input_rate,
                     cache_write_rate=None, exchange=3250):
    """Kịch bản offline: đảo công thức reserve đã ghim, KHÔNG phải tokenizer/usage.

    Không có cacheWrite thì để null, không tự bịa giá hoặc gán bằng giá input.
    """
    if type(max_output) is not int or max_output < 0:
        raise ValueError('max_output không hợp lệ')
    reserved, output_rate, admission_input_rate, input_rate, exchange = map(
        amount, (reserved, output_rate, admission_input_rate, input_rate, exchange))
    if admission_input_rate == 0 or exchange == 0:
        raise ValueError('Không đảo được giá bằng 0')
    output_upper = max_output * output_rate * exchange / 1_000_000
    remaining = reserved - output_upper
    if remaining < 0:
        raise ValueError('Reservation không khớp giả thiết giá/trần output')
    count = remaining * 1_000_000 / (admission_input_rate * exchange)
    if count != count.to_integral_value():
        raise ValueError('Không khớp số token nguyên; cần kiểm lại giá/adjustment')
    return {'basis': 'request_input_bound_reconstructed_not_actual_tokens',
            'input_bound': int(count), 'output_tokens_assumed': 0,
            'removed_output_reserve_vnd': str(output_upper),
            'input_at_admission_rate_vnd': str(remaining),
            'input_at_plain_rate_vnd': str(count * input_rate * exchange / 1_000_000),
            'input_at_cache_write_rate_vnd': (str(count * amount(cache_write_rate) * exchange / 1_000_000)
                                             if cache_write_rate is not None else None),
            'budget_exposure_vnd': str(reserved)}


def trace_summary(events):
    ends = [e for e in events if e.get('type') == 'attempt_end']
    ids = [e['attempt_id'] for e in ends]
    if len(set(ids)) != len(ids):
        raise ValueError('attempt_end trùng id; không cộng hai lần')
    keys = ('attempt_id', 'model', 'source', 'outcome', 'header_ms', 'ttft_ms',
            'usage', 'cost', 'output_bytes', 'elapsed_ms', 'discard_reason')
    rows = []
    for e in ends:
        if e.get('outcome') != 'header_timeout':
            continue
        rows.append({**{k: e[k] for k in keys if k in e},
                     'explicit_no_header_evidence': no_header_evidence(e)})
    return {'attempt_ends': len(ends), 'outcomes': dict(Counter(e['outcome'] for e in ends)),
            'header_timeouts': rows}


def audit(root, owner_dir=None):
    root = Path(root)
    pins = {}

    def read(path):
        raw = path.read_bytes()
        try:
            name = str(path.relative_to(root))
        except ValueError:
            name = str(path)
        pins[name] = hashlib.sha256(raw).hexdigest()
        return raw.decode('utf-8')

    result = {'schema': 1, 'read_only': True, 'production_changes': False, 'runs': {}}
    for path in sorted((root / 'bench/results').glob('*trace.jsonl')):
        summary = trace_summary([json.loads(line) for line in read(path).splitlines() if line.strip()])
        stem = path.name.removesuffix('-llm-trace.jsonl').removesuffix('-trace.jsonl')
        base = path.parent / stem
        for suffix in ('-usage-final-diff.json', '-usage-diff.json'):
            p = Path(str(base) + suffix)
            if p.exists():
                d = json.loads(read(p))
                if all(k in d for k in ('shop_delta_vnd', 'ledger_delta_vnd', 'ledger_unknown_delta_vnd')):
                    summary['financial'] = financial_summary(d['shop_delta_vnd'], d['ledger_delta_vnd'],
                                                             d['ledger_unknown_delta_vnd'])
                    summary['interval'] = {k: d.get(k) for k in ('from', 'to')}
                break
        snapshots = []
        for suffix in ('before', 'after', 'after-shutdown', 'after-settle'):
            p = Path(str(base) + '-usage-' + suffix + '.json')
            if p.exists():
                d = json.loads(read(p))
                snapshots.append({'kind': suffix, 'at': d['at'], 'shop_vnd': d['vnd']})
        summary['snapshots'] = snapshots
        result['runs'][stem] = summary
    # F có snapshot theo ca: chỉ xuất metadata tiền, không chép câu hỏi/lời đáp.
    path = root / 'bench/results/t4.89-F-guidance-20261023.json'
    if path.exists():
        raw = json.loads(read(path))
        result['F_case_snapshots'] = []
        for row in raw['results'] + raw['prelude_results']:
            if row.get('shop_delta_case_vnd') is None:
                continue
            result['F_case_snapshots'].append({
                'id': row['id'], 'mode': row['mode'],
                'shop_delta_case_vnd': row['shop_delta_case_vnd'],
                'from': row['shop_usage_before']['at'], 'to': row['shop_usage_after']['at'],
                'per_request_shop_cost': None,
            })
    path = root / 'server/brain/t4.96-recost-h-20261023.json'
    if path.exists():
        raw = json.loads(read(path))
        result['H_previous_price_correction'] = {k: {
            'projected_ledger_vnd': v['projected_ledger_vnd'],
            'shop_delta_vnd': v['shop_delta_vnd'],
            'projected_difference_pct': v['projected_difference_pct'],
        } for k, v in raw['runs'].items()}
    if owner_dir is not None:
        owner_dir = Path(owner_dir)
        rows = json.loads(read(owner_dir / 'qa-unknown-requests.json'))
        classified = []
        for row in rows['requests']:
            ends = [e for e in row['trace_events'] if e.get('type') == 'attempt_end']
            if len(ends) != 1 or ends[0]['attempt_id'] != row['id']:
                raise ValueError('Không nối duy nhất được ledger và trace')
            classified.append({'request_id': row['id'], 'turn': row['turn'],
                               'amount_vnd': row['amount'], 'reserved_vnd': row['reserved'],
                               'status': row['status'], 'reason': classify_unknown(ends[0], row['status'])})
        total = sum((amount(r['amount_vnd']) for r in classified), Decimal(0))
        if len({r['request_id'] for r in classified}) != len(classified) or total != amount(rows['unknown_vnd_exact']):
            raise ValueError('Danh sách unknown không khớp tổng hoặc trùng id')
        shots = [json.loads(read(owner_dir / name)) for name in
                 ('usage-before.json', 'usage-after.json', 'usage-after-2.json')]
        before, _, after = shots
        if before['ledger']['day'] != after['ledger']['day']:
            raise ValueError('Không lấy delta qua ngày')
        financial = financial_summary(amount(after['vnd']) - amount(before['vnd']),
            amount(after['ledger']['total_vnd']) - amount(before['ledger']['total_vnd']),
            amount(after['ledger']['unknown_vnd']) - amount(before['ledger']['unknown_vnd']))
        # Snapshot làm tròn 4 số; giữ riêng số chính xác từ từng row QA.
        result['owner_G2'] = {'requests': classified, 'unknown_exact_vnd': str(total),
            'financial_from_rounded_snapshots': financial,
            'snapshots': [{'at': d['at'], 'shop_vnd': d['vnd']} for d in shots]}
        for row in classified:
            row['input_only_scenario'] = input_only_bound(row['reserved_vnd'], 240, 5, '1.25',
                                                          input_rate=1, cache_write_rate='1.25')
    # Snapshot SELECT cố định, không mở DB trong công cụ này.
    path = root / 'server/brain/t5.79-reservations.json'
    if path.exists():
        raw = json.loads(read(path))
        scenarios = []
        for row in raw['rows']:
            is_f = row['id'] not in ('4b87259a-e28d-4a25-bd17-a1a5849e7f1f',
                                    'ed53cf56-bc3f-4f80-bbfb-49cc1ab107dd')
            scenarios.append({'request_id': row['id'], **input_only_bound(row['reserved'], 160,
                15 if is_f else 5, 3 if is_f else '1.25', input_rate=3 if is_f else 1,
                cache_write_rate=None if is_f else '1.25')})
        result['historical_input_only_scenarios'] = scenarios
    # Ghim nguồn giá/config được dẫn trong plan; không lấy giá mới qua mạng.
    for name in ('server/brain/t4.89-claude-sonnet-4-6-probe-20261023.json',
                 'server/brain/usage_estimation.py'):
        path = root / name
        if path.exists(): read(path)
    result['source_sha256'] = pins
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--owner-dir', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.root, args.owner_dir), ensure_ascii=False, indent=2))
