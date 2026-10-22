"""QA độc lập: Engine/AsyncProvider/Ledger runtime thật, HTTP hoàn toàn giả.

Các ca này kiểm ledger/provider; test_app_brain.py kiểm thêm điều phối phiên.
"""
import asyncio
import json

import httpx
import pytest

from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger, TurnBudgetGate
from server.brain.providers import ProviderError

pytestmark = pytest.mark.integration
MODEL = "claude-haiku-4-5-20251001"
RATES = {MODEL: {"quotaType": 0, "input": 1, "completion": 5,
                 "cacheRead": .1, "cacheWrite": 1.25, "reserve_vnd": 8}}


def ledger(tmp_path, cap=100):
    return BudgetLedger(tmp_path / "fixture.sqlite3", cap_vnd=cap, day=lambda: "2026-10-22")


def test_llm_and_tts_compete_for_same_20d_turn_cap(tmp_path):
    async def scenario():
        book = ledger(tmp_path)
        first, second = TurnBudgetGate(book, "turn-1"), TurnBudgetGate(book, "turn-1")
        accepted = await asyncio.gather(first.reserve("llm", 12), second.reserve("tts", 12))
        assert sum(accepted) == 1
        request = "llm" if accepted[0] else "tts"
        first.mark_unknown(request)
        assert not await second.reserve("next-revision", 9)
        assert book.snapshot()["unknown_vnd"] == 12
        # Một lượt khác có bucket khác nhưng vẫn chung trần ngày.
        assert await TurnBudgetGate(book, "turn-2").reserve("other-turn", 9)
    asyncio.run(scenario())


def test_promote_keeps_prep_cost_and_global_cap(tmp_path):
    async def scenario():
        book = ledger(tmp_path, cap=25)
        gate = TurnBudgetGate(book, "turn-1")
        assert await gate.reserve("llm-prep", 12)
        gate.settle("llm-prep", 4, "estimated")
        assert await gate.reserve("tts-prep", 8)
        gate.settle("tts-prep", 3, "estimated")
        gate.promote()
        # Sau promote không xóa phí prep; request final vẫn chịu trần team25đ.
        assert not await gate.reserve("final-too-expensive", 19)
        assert await gate.reserve("final", 10)
        gate.settle("final", 5, "estimated")
        gate.settle("llm-prep", 4, "estimated")
        gate.settle("tts-prep", 3, "estimated")
        assert book.snapshot()["total_vnd"] == 12
    asyncio.run(scenario())


def test_discarded_tts_unknown_is_not_refunded_by_next_revision(tmp_path):
    async def scenario():
        book = ledger(tmp_path)
        old = TurnBudgetGate(book, "turn-1")
        assert await old.reserve("discarded-tts", 13)
        old.mark_unknown("discarded-tts")
        new = TurnBudgetGate(book, "turn-1")
        assert not await new.reserve("revision-2-tts", 8)
        assert book.snapshot()["total_vnd"] == book.snapshot()["unknown_vnd"] == 13
        # Restart process/same ledger không biến tiền bị hủy thành miễn phí.
        reopened = BudgetLedger(book.path, day=lambda: "2026-10-22")
        assert reopened.snapshot()["unknown_vnd"] == 13
    asyncio.run(scenario())


class BytesStream(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks, self.closed = chunks, False

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk

    async def aclose(self):
        self.closed = True


def sse(data):
    return ("data: " + json.dumps(data) + "\n\n").encode()


def test_partial_usage_without_message_stop_remains_unknown(tmp_path):
    async def scenario():
        body = BytesStream([sse({"type": "message_start", "message": {"usage": {"input_tokens": 100, "output_tokens": 10}}})])
        async def handler(request):
            return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=body)
        book = ledger(tmp_path)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            engine = BrainEngine(AsyncProvider(client=client, key_reader=lambda: "fixture-key"), book, RATES,
                                 Policy(hedge_enabled=False))
            async def on_text(text):
                raise AssertionError("Không có text trong fixture")
            with pytest.raises(ProviderError, match="truncated_stream"):
                await engine.generate("fixture", on_text=on_text)
        assert body.closed and book.snapshot()["unknown_vnd"] == 8
        assert book.snapshot()["total_vnd"] == 8
    asyncio.run(scenario())


def test_http401_engine_does_not_hedge_or_echo_response(tmp_path):
    async def scenario():
        calls, trace = [], []
        async def handler(request):
            calls.append(request)
            return httpx.Response(401, text="fake-private-error")
        book = ledger(tmp_path)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            engine = BrainEngine(AsyncProvider(client=client, key_reader=lambda: "fixture-key"), book, RATES,
                                 Policy(hedge_enabled=True, light_hedge_after_s=.01), trace=trace.append)
            async def on_text(text):
                raise AssertionError("Không được phát text từ lỗi")
            with pytest.raises(ProviderError, match="^http_401$"):
                await engine.generate("fixture", on_text=on_text)
        assert len(calls) == 1
        assert "fake-private-error" not in str(trace) and "fixture-key" not in str(trace)
        assert book.snapshot()["unknown_vnd"] == 8
    asyncio.run(scenario())


def test_cancelled_llm_and_tts_both_keep_turn_reservations(tmp_path):
    async def scenario():
        started = asyncio.Event()
        class Hanging(BytesStream):
            async def __aiter__(self):
                started.set()
                await asyncio.Event().wait()
                yield b""  # async generator, nhánh này không chạy.
        body = Hanging([])
        async def handler(request):
            return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=body)
        book, trace = ledger(tmp_path), []
        gate = TurnBudgetGate(book, "turn-1")
        assert await gate.reserve("tts-in-flight", 6)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            engine = BrainEngine(AsyncProvider(client=client, key_reader=lambda: "fixture-key"), book, RATES, trace=trace.append)
            async def on_text(text):
                raise AssertionError("Không có text")
            task = asyncio.create_task(engine.generate("fixture", on_text=on_text, budget=gate))
            await asyncio.wait_for(started.wait(), 1)
            with pytest.raises(ProviderError, match="engine_not_ready"):
                await engine.generate("second-utterance", on_text=on_text, budget=gate)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            gate.mark_unknown("tts-in-flight")
        assert body.closed
        assert book.snapshot()["unknown_vnd"] == 14
        assert not await gate.reserve("new-revision", 7)
        assert len([x for x in trace if x["type"] == "attempt_start"]) == 1
    asyncio.run(scenario())
