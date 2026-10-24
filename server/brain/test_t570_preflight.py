"""69 payload offline: dùng prompt runtime, chỉ dữ liệu fixture, không I/O ngoài."""
import asyncio
from dataclasses import replace
from decimal import Decimal
import json
from pathlib import Path
import random
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from .config import load_config
from .session import BrainSession
from .t570_plan import build_plan, canonical, digest
from .t570_preflight import build_preflight, history_interval, payload, schedule, PREVIOUS_QUESTION
from .usage_estimation import request_input_bound

ROOT=Path(__file__).resolve().parents[2]
RAW=(ROOT/'server/brain/t540-results/20261025-001115/pricing.raw.json').read_bytes()


@pytest.fixture(scope='module')
def inputs():
    cfg=load_config(ROOT/'config/config.toml');plan,cats=build_plan(ROOT)
    return cfg,plan,cats


@pytest.fixture(scope='module')
def result(inputs):
    cfg,plan,cats=inputs
    # asyncio loop tự dùng socketpair; tạo loop trước khi chặn socket.
    loop=asyncio.new_event_loop()
    try:
        with patch('socket.socket',side_effect=AssertionError('network')), \
             patch('server.brain.runtime.RuntimeFactory',side_effect=AssertionError('runtime factory')), \
             patch('server.brain.ledger.BudgetLedger',side_effect=AssertionError('ledger')):
            return loop.run_until_complete(build_preflight(cfg,plan,cats,RAW))
    finally:loop.close()


def test_schedule_counts_money_scope_and_no_fake_history(result):
    rows=result['rows']
    assert len(rows)==69
    assert {a:sum(r['arm']==a for r in rows) for a in ('A','B')}=={'A':35,'B':34}
    assert {k:sum(r['kind']==k for r in rows) for k in ('warmup','prelude','scored')}==dict(warmup=1,prelude=8,scored=60)
    assert [r['ordinal'] for r in rows]==list(range(1,70))
    assert result['fixed_post_count'] is False
    assert result['max_run_vnd']==2000 and result['max_arm_vnd']==1000
    assert result['hedge_enabled'] is False and result['attempts_per_draft_max']==1
    assert result['sha256']==digest(canonical({k:v for k,v in result.items() if k!='sha256'}))
    assert sum(r['history_actual_sha256'] is None for r in rows)==8
    assert all(r['max_tokens']==240 for r in rows)


def test_runtime_paused_off_frame_hint_and_independent_decimal(result,inputs):
    cfg,_,_=inputs
    for row in result['rows']:
        assert Decimal(row['primary_reserve_max_vnd'])>=Decimal(row['primary_reserve_min_vnd'])
        # Snapshot ghim H5.5/Max: in1/write1.25/read.25/out5, ratio KHÔNG nhân thêm.
        independent=(Decimal(row['input_bound_min'])*Decimal('1.25')+240*5)/1000000*3250
        assert Decimal(row['primary_reserve_min_vnd'])==independent
        assert Decimal(row['primary_plus_hedge_min_vnd'])==independent*2
        if row['kind']=='scored' and row['case_id'] in ('L01','L02','L03'):
            assert row['image'] is None and row['image_sha256'] is None
            assert 'Không có ảnh hiện tại.' in row['prompt']
        if row['kind']=='scored' and row['case_id'] in ('C05','G05'):
            assert row['prompt'].startswith('Ảnh hiện tại khác ảnh lượt trước\n')
    assert next(r for r in result['rows'] if r['case_id']=='L02' and r['kind']=='scored')['prompt'].startswith('Nhìn đang tạm dừng.')
    d02=[r for r in result['rows'] if r['case_id']=='D02' and r['kind']=='scored']
    assert d02[0]['system_sha256']!=d02[1]['system_sha256']


def test_history_utf8_bound_covers_actual_context_not_tokenizer_guess(inputs):
    cfg,_,cats=inputs;profile=cats['A'].get('chung')
    low,high=history_interval(cfg,profile,True)
    s=BrainSession.__new__(BrainSession);s.policy=cfg.session_policy
    assert low == []
    lower=request_input_bound('question',profile.system_prompt,None,low)
    upper=request_input_bound('question',profile.system_prompt,None,high)
    rng=random.Random(570)
    for n in [0,1,239,240,11976,12000,12001]+[rng.randrange(12002) for _ in range(50)]:
        s.history=[dict(profile=profile.id,role='user',text=PREVIOUS_QUESTION),
                   dict(profile=profile.id,role='assistant',text='\U0001f600'*n)]
        actual=s._context(profile)
        assert lower<=request_input_bound('question',profile.system_prompt,None,actual)<=upper
        if n>cfg.session_policy.max_context_chars:
            assert actual==[]
            assert request_input_bound('question',profile.system_prompt,None,actual)==lower


def test_price_change_changes_reserve_and_pin_and_invalid_price_fails(inputs):
    cfg,plan,cats=inputs;p=json.loads(RAW)
    group=next(g for g in p['groups'] if g['name']=='claude_code_max')
    model=next(m for m in group['models'] if m['name']==cfg.policy.light_model)
    original=asyncio.run(build_preflight(cfg,plan,cats,RAW))
    model['completion']=10
    changed=asyncio.run(build_preflight(cfg,plan,cats,json.dumps(p).encode()))
    assert changed['pricing_binding_sha256']!=original['pricing_binding_sha256']
    assert changed['sha256']!=original['sha256']
    assert Decimal(changed['rows'][0]['primary_reserve_min_vnd'])>Decimal(original['rows'][0]['primary_reserve_min_vnd'])
    model['input']=-1
    with pytest.raises(ValueError):asyncio.run(build_preflight(cfg,plan,cats,json.dumps(p).encode()))


def test_cli_prepare_pins_preflight_without_go_or_live_io(inputs):
    import tempfile
    from . import t570_cli as cli
    from .t570_entrypoint import execution_plan
    with tempfile.TemporaryDirectory(dir=ROOT) as td:
        folder=Path(td);dest=folder/'plan.json'
        args=['--prepare','--root',str(ROOT),'--pricing',str(ROOT/'server/brain/t540-results/20261025-001115/pricing.raw.json'),
              '--plan',str(dest),'--output',str(folder/'result'),'--fence',str(folder/'fence'),
              '--max-run-vnd','2000','--max-arm-vnd','1000']
        with patch('httpx.AsyncClient',side_effect=AssertionError('HTTP')), \
             patch('server.brain.t570_usage.PinnedKey',side_effect=AssertionError('key')):
            assert cli.main(args)==0
        saved=json.loads(dest.read_text())
        assert len(saved['preflight']['rows'])==69
        assert saved['execution']['pricing_binding_sha256']==saved['preflight']['pricing_binding_sha256']
        assert saved['sha256']==digest(canonical({k:v for k,v in saved.items() if k!='sha256'}))
        changed=json.loads(dest.read_text());changed['preflight']['rows'][0]['primary_reserve_min_vnd']='0'
        assert digest(canonical({k:v for k,v in changed.items() if k!='sha256'}))!=saved['sha256']
        original=dest.read_bytes()
        with pytest.raises(FileExistsError):cli.main(args)
        assert dest.read_bytes()==original
        assert not (folder/'result').exists() and not (folder/'fence').exists()
