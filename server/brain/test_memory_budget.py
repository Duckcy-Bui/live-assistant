"""Quỹ nhớ SQLite thật: cửa sổ trượt, nhiều phiên, giữ chỗ và unknown."""
import asyncio
from dataclasses import replace

import pytest

from server.brain.ledger import BudgetLedger
from server.brain.memory_policy import MemoryPolicy
from server.brain.observe_policy import ObservePolicy
from server.brain.test_observe_budget import FakeClock


@pytest.fixture
def anyio_backend(): return 'asyncio'


@pytest.fixture
def env(tmp_path):
    clock=FakeClock(); policy=MemoryPolicy()
    ledger=BudgetLedger(tmp_path/'ledger',cap_vnd=20000,clock=clock,memory_policy=policy)
    return ledger,policy,clock


@pytest.mark.anyio
async def test_three_generations_shared_restart_and_exact_window(env,tmp_path):
    ledger,p,clock=env
    for i in range(3):
        assert ledger.begin_memory(str(i),p,summary=True,speak=False)
        assert await ledger.reserve_memory('r'+str(i),10,str(i),'llm',p)
        ledger.mark_unknown('r'+str(i));ledger.close_memory(str(i))
    again=BudgetLedger(tmp_path/'ledger',20000,clock=clock,memory_policy=p)
    assert not again.begin_memory('four',p,summary=True,speak=False)
    clock.advance(3599.99)
    assert not again.begin_memory('four',p,summary=True,speak=False)
    clock.advance(.01)
    assert again.begin_memory('four',p,summary=True,speak=False)
    assert again.snapshot()['total_vnd']==30  # ngày còn giữ đủ unknown


@pytest.mark.anyio
async def test_two_attempts_total_hold_and_close_keeps_inflight_reservation(env):
    ledger,p,_=env
    assert ledger.begin_memory('g',p,summary=True,speak=True)
    assert await ledger.reserve_memory('main',20,'g','llm',p)
    assert await ledger.reserve_memory('hedge',20,'g','llm',p)
    assert not await ledger.reserve_memory('third',1,'g','llm',p)
    assert await ledger.reserve_memory('tts',25,'g','tts',p)
    assert not await ledger.reserve_memory('tts2',1,'g','tts',p)
    ledger.close_memory('g')
    assert ledger.snapshot()['total_vnd']==65
    ledger.settle('main',4,'estimated');ledger.settle('hedge',3,'estimated');ledger.mark_unknown('tts')
    assert ledger.memory_snapshot(p)['memory_vnd']==32
    assert ledger.memory_snapshot(p)['held_vnd']==0


@pytest.mark.anyio
async def test_tts_groups_count_only_paid_requests(env):
    ledger,p,_=env
    for i in range(3):
        assert ledger.begin_memory('free'+str(i),p,summary=False,speak=True)
        assert await ledger.reserve_memory('f'+str(i),0,'free'+str(i),'tts',p)
        ledger.settle('f'+str(i),0,'final');ledger.close_memory('free'+str(i))
    assert ledger.memory_snapshot(p)['speeches']==0
    for i in range(3):
        assert ledger.begin_memory('paid'+str(i),p,summary=False,speak=True)
        assert await ledger.reserve_memory('p'+str(i),5,'paid'+str(i),'tts',p)
        ledger.close_memory('paid'+str(i))
    assert not ledger.begin_memory('four',p,summary=False,speak=True)
    assert ledger.begin_memory('text',p,summary=True,speak=False)


@pytest.mark.anyio
async def test_concurrent_admission_shared_global_and_memory_caps(env):
    ledger,p,_=env
    p=replace(p,memory_vnd=65)
    results=await asyncio.gather(*(asyncio.to_thread(ledger.begin_memory,str(i),p,summary=True,speak=True) for i in range(4)))
    assert sum(results)==1
    ledger.cap=70
    assert not await ledger.reserve('dialogue',6)
    assert await ledger.reserve('dialogue',5)


@pytest.mark.anyio
async def test_memory_and_observe_holds_compete_with_dialogue_hour_cap(env):
    ledger,p,_=env
    p=replace(p,hour_vnd=100)
    ledger.memory_policy=p
    assert ledger.begin_memory('memory',p,summary=True,speak=True)
    obs=replace(ObservePolicy(),llm_reserve_vnd=20,tts_reserve_vnd=20)
    assert not ledger.begin_observe('observe',obs)
    assert not await ledger.reserve('dialogue',36)
    assert await ledger.reserve('dialogue',35)


@pytest.mark.anyio
async def test_actual_overrun_blocks_further_admission_without_hiding_money(env):
    ledger,p,_=env
    assert ledger.begin_memory('g',p,summary=True,speak=False)
    assert await ledger.reserve_memory('r',40,'g','llm',p)
    ledger.settle('r',201,'estimated');ledger.close_memory('g')
    assert ledger.snapshot()['total_vnd']==201
    assert not ledger.begin_memory('new',p,summary=True,speak=False)
