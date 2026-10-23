"""Config sản phẩm mở cờ tổng, nhưng vẫn opt-in và dùng chung quỹ giờ; hoàn toàn fake."""
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from server.brain.config import load_config
from server.brain.ledger import BudgetLedger
from server.brain.memory_store import MemoryStore
from server.brain.runtime import RuntimeFactory
from server.brain.test_app_adapter import PRICING
from server.brain.test_observe_budget import FakeClock
from server.brain.test_runtime import FakeProvider
from server.brain.test_session import FakeContext, FakeVoice


@pytest.fixture
def anyio_backend(): return 'asyncio'


def factory(tmp_path):
    cfg = load_config(Path(__file__).resolve().parents[2] / 'config/config.toml')
    provider = FakeProvider([.001])
    store = MemoryStore(tmp_path / 'notes')
    ledger = BudgetLedger(tmp_path / 'ledger', clock=FakeClock())
    runtime = RuntimeFactory(cfg, PRICING, ledger=ledger, memory_store=store,
                             provider_factory=lambda: provider, trace=lambda e: None)
    return runtime, provider, store


@pytest.mark.anyio
async def test_master_on_still_requires_observe_per_session_and_memory_per_profile(tmp_path):
    runtime, provider, store = factory(tmp_path)
    sessions = []
    try:
        for i in range(2):
            ctx, voice = FakeContext(), FakeVoice()
            ctx.id = f'fixture-{i}'
            ctx.set_observe = AsyncMock()
            brain = runtime(ctx, voice)
            voice.brain = brain
            sessions.append(brain)
            assert brain.observer.config()['available'] is True
            assert brain.observer.config()['enabled'] is False
            assert brain.memory.info()['available'] is True
            assert all(p['enabled'] is False for p in brain.memory.info()['profiles'].values())
        first, second = sessions
        await first.on_client({'type': 'observe_set', 'enabled': True})
        assert first.observer.enabled and not second.observer.enabled
        await first.on_disconnect()
        assert not first.observer.enabled
        state = store.state('code')
        store.set_enabled('code', True, state['epoch'])
        assert second.memory.info()['profiles']['code']['enabled'] is True
        assert all(not v['enabled'] for k, v in second.memory.info()['profiles'].items() if k != 'code')
        assert provider.calls == 0
        assert all(not b.voice.streams for b in sessions)
    finally:
        for brain in sessions:
            await brain.close()


@pytest.mark.anyio
async def test_runtime_includes_observe_memory_holds_and_unknown_in_same_7000(tmp_path):
    runtime, _, _ = factory(tmp_path)
    ledger = runtime.ledger
    assert ledger.observe_policy.hour_vnd == ledger.memory_policy.hour_vnd == 7000
    assert ledger.observe_policy.observe_vnd == 400
    assert ledger.memory_policy.memory_vnd == 200
    assert await ledger.reserve('dialogue', 6955)
    assert ledger.begin_observe('view', ledger.observe_policy)  # 20 LLM +25 TTS → đúng 7000.
    assert not ledger.begin_memory('note', ledger.memory_policy, summary=True, speak=False)
    assert not await ledger.reserve('overflow', .01)
    assert await ledger.reserve_observe('view-llm', 20, 'view', 'llm', ledger.observe_policy)
    ledger.mark_unknown('view-llm')
    ledger.close_observe('view')  # Chỉ trả hold TTS chưa gửi; unknown20 vẫn giữ.
    assert await ledger.reserve('fill', 25)
    assert not await ledger.reserve('overflow2', .01)
    assert ledger.cost_snapshot([])['hour_rate'] == 7000
    assert ledger.snapshot()['unknown_vnd'] == 7000
