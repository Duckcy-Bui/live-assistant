"""L-63: chỉ dựng phụ lục kế hoạch offline, không phải plan/GO mà CLI nhận.

Chạy từ worktree: python -m server.brain.reviews.l63_plan_bounds > /tmp/l63.json
Nguồn giá là artifact run3 bất biến; không làm mới giá hoặc đọc ledger/key.
"""
import asyncio
from decimal import Decimal, ROUND_CEILING
import itertools
import json
import os
from pathlib import Path
import random
import sys


ROOT = Path(__file__).resolve().parents[3]
MAIN = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
BLOCKED = []


def audit(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        path = Path(os.path.abspath(os.fsdecode(args[0])))
        for forbidden in (Path.home()/'.config/shopaikey', MAIN/'data', ROOT/'data'):
            if path == forbidden or path.is_relative_to(forbidden):
                BLOCKED.append('private_file')
                raise RuntimeError('offline_private_forbidden')
    if event in {'socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto', 'socket.sendmsg'}:
        BLOCKED.append(event)
        raise RuntimeError('offline_socket_forbidden')


def main():
    sys.addaudithook(audit)
    from server.brain.config import load_config
    from server.brain.t570_plan import build_plan, canonical, digest
    from server.brain.t570_preflight import build_preflight

    relative = 'server/brain/reviews/t570-run3-20261025/pricing.raw.json'
    raw = (ROOT/relative).read_bytes()
    if digest(raw) != 'f6857e6198c32c1816d66bc17b68cd637c61fe029e23c040c69317aebde555e3':
        raise ValueError('historical_pricing_changed')
    plan, cats = build_plan(ROOT)
    preflight = asyncio.run(build_preflight(load_config(ROOT/'config/config.toml'), plan, cats, raw))
    q7_rows = [r for r in preflight['rows'] if r['case_id']=='L02']
    enter = [p for p in plan['pairs'] if p['mode']=='key']
    ids = {p['case_id'] for p in enter}
    q8_rows = [dict(r) for r in preflight['rows'] if r['arm']=='B' and r['case_id'] in ids]
    warmup = dict(next(r for r in preflight['rows'] if r['arm']=='B' and r['case_id']=='D02' and r['kind']=='scored'))
    warmup.update(kind='warmup', mode='key', pair=-1)
    q8_rows.insert(0, warmup)
    for rows in (q7_rows, q8_rows):
        for n,r in enumerate(rows, 1):
            r['ordinal']=n
    fields = ('primary_reserve_min_vnd','primary_reserve_max_vnd')
    def sums(rows):
        return {f:str(sum((Decimal(r[f]) for r in rows),Decimal(0))) for f in fields}
    q7_sums = {a:sums([r for r in q7_rows if r['arm']==a]) for a in ('A','B')}
    exact_cap = sum((Decimal(v[fields[1]]) for v in q7_sums.values()),Decimal(0))*2
    conditions = [dict(id='B',cache_system_prompt=False,stt_hint_ms=0),
                  dict(id='BC',cache_system_prompt=True,stt_hint_ms=0),
                  dict(id='BCH',cache_system_prompt=True,stt_hint_ms=250)]
    orders = list(itertools.permutations([c['id'] for c in conditions]))
    balanced = [list(orders[n%6]) for n in range(20)]
    random.Random(6308).shuffle(balanced)
    q8_schedule = [dict(case_id='D02',kind='warmup',condition=c['id'],scored=False) for c in conditions]
    triples = []
    for p,order in zip(enter,balanced):
        triples.append(dict(case_id=p['case_id'],profile=p['profile'],mode='key',order=order,prelude=p['prelude']))
        for condition in order:
            if p['prelude']:
                q8_schedule.append(dict(case_id=p['case_id'],kind='prelude',condition=condition,scored=False))
            q8_schedule.append(dict(case_id=p['case_id'],kind='scored',condition=condition,scored=True))
    assert len(q7_rows)==4 and len(q8_rows)==24 and len(q8_schedule)==72
    assert len(enter)==20 and len(ids)==20
    assert sum(p['prelude'] for p in enter)==3
    assert all(sum(r['condition']==c['id'] for r in q8_schedule)==24 for c in conditions)
    result=dict(state='DESIGN_ONLY_NOT_EXECUTABLE_NOT_GO',basis_revision='2fec5871137012f1ca1971ebe9b74627d0d473b6',
        pricing_file=relative,pricing_sha256=digest(raw),pricing_binding=preflight['pricing_binding'],
        pricing_binding_sha256=preflight['pricing_binding_sha256'],
        source_sha256={p:digest((ROOT/p).read_bytes()) for p in (
            'server/brain/t570_preflight.py','server/brain/t570_plan.py','server/brain/session.py',
            'server/brain/usage_estimation.py','server/brain/costs.py','config/config.toml',
            'tests/fixtures/g2/cases.json','server/brain/t5.70-plan.json')},
        q7=dict(rows=q7_rows,totals_by_arm=q7_sums,twice_upper_vnd=str(exact_cap),
                proposed_run_cap_vnd=str(exact_cap.to_integral_value(rounding=ROUND_CEILING)),
                proposed_arm_cap_vnd=str(max(Decimal(v[fields[1]])*2 for v in q7_sums.values()).to_integral_value(rounding=ROUND_CEILING)),
                paid_warmup_count=0,planned_payload_count=4),
        q8=dict(conditions=conditions,per_condition_rows_using_B_catalog=q8_rows,
                totals_per_condition=sums(q8_rows),cap_per_condition_vnd='1000',cap_total_vnd='3000',
                order_seed=6308,triples=triples,schedule=q8_schedule,planned_payload_count=72,
                historical_cost_estimate_vnd=['450','650']),
        limitations=['History interval is not actual history or usage; cap may stop early',
            'Input/cache rates use historical snapshot; executable plan needs fresh approved price pin',
            'Q8 cache/voice condition binding is NOT implemented or validated by this calculation',
            'Each payload may create revisions; payload count does not authorize POST count',
            'No paid warmup for Q7; local readiness only, requires schedule change reviewed by QA'],
        audit_blocked_attempts=BLOCKED)
    result['document_sha256']=digest(canonical(result))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
