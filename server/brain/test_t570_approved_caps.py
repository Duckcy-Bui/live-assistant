"""Trần lead25/10 01:11: không đọc key, không slot/ledger ngoài tmp."""
import asyncio
from decimal import Decimal
from types import SimpleNamespace
import pytest
from .t570_approval import validate_approval
from .t570_budget import ExperimentBudget
from .t570_slot import RunSlot
from .test_t570_live_ports import acquire
from .ledger import BudgetLedger


def test_approved_caps_and_excess_fail_before_io(tmp_path):
    plan={'sha256':'a'*64,'max_run_vnd':2000,'max_arm_vnd':1000}
    doc=dict(task='T5.70',approved_by='la-lead',decision='GO',day='2026-10-25',
             plan_sha256='a'*64,go_ref='fixture',max_run_vnd=2000,max_arm_vnd=1000)
    assert validate_approval(doc,plan,'2026-10-25')==doc
    ledger=SimpleNamespace(day=lambda:'2026-10-25')
    assert ExperimentBudget(ledger).run_cap==2000
    assert ExperimentBudget(ledger).arm_cap==1000
    for run,arm in [('2000.01',1000),(2000,'1000.01'),(0,1000),(2000,0)]:
        with pytest.raises(ValueError,match='invalid_experiment_cap'):
            ExperimentBudget(ledger,run_cap=run,arm_cap=arm)
        with pytest.raises(ValueError,match='GO_cap_invalid'):
            validate_approval({**doc,'max_run_vnd':run,'max_arm_vnd':arm},
                              {**plan,'max_run_vnd':run,'max_arm_vnd':arm},'2026-10-25')
    slot=RunSlot(tmp_path/'slot',day=lambda:'2026-10-23')
    with pytest.raises(ValueError,match='slot_daily_headroom'):
        acquire(slot,max_run_vnd='2000.01')
    assert not slot.path.exists()
    acquire(slot,max_run_vnd=2000)
    slot.abandon_handle()


def test_arm_cannot_borrow_other_arm_and_run_exposure_kept(tmp_path):
    asyncio.run(_arm_cap(tmp_path))


async def _arm_cap(tmp_path):
    ledger=BudgetLedger(tmp_path/'ledger.db',20000)
    budget=ExperimentBudget(ledger)
    budget.checkpoint({'day':ledger.day(),'scope':'live-assistant-key','total_vnd':0})
    a=budget.arm('A')
    assert await a.reserve('a',Decimal('999.99'))
    a.settle('a',Decimal('999.99'),'final')
    assert not await a.reserve('a-over',Decimal('.02'))
    assert ledger.cost_snapshot(['a-over'])['requests']=={}
    # Refusal is terminal; no retry or use of the other arm's money.
    assert budget.reason is not None
    assert not await budget.arm('B').reserve('b-after-stop',1)
    assert budget.totals()[0]>=Decimal('999.99')
