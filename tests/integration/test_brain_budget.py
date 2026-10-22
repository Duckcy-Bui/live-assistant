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


def test_llm_and_tts_compete_for_same_40d_turn_cap(tmp_path):
    async def scenario():
        book = ledger(tmp_path)
        first, second = TurnBudgetGate(book, "turn-1", cap_vnd=40), TurnBudgetGate(book, "turn-1", cap_vnd=40)
        accepted = await asyncio.gather(first.reserve("llm", 24), second.reserve("tts", 24))
        assert sum(accepted) == 1
        request = "llm" if accepted[0] else "tts"
        first.mark_unknown(request)
        assert not await second.reserve("next-revision", 17)
        assert book.snapshot()["unknown_vnd"] == 24
        # Một lượt khác có bucket khác nhưng vẫn chung trần ngày.
        assert await TurnBudgetGate(book, "turn-2", cap_vnd=40).reserve("other-turn", 17)
    asyncio.run(scenario())


def test_promote_keeps_prep_cost_and_global_cap(tmp_path):
    async def scenario():
        book = ledger(tmp_path, cap=25)
        gate = TurnBudgetGate(book, "turn-1", cap_vnd=40)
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
        old = TurnBudgetGate(book, "turn-1", cap_vnd=40)
        assert await old.reserve("discarded-tts", 33)
        old.mark_unknown("discarded-tts")
        new = TurnBudgetGate(book, "turn-1", cap_vnd=40)
        assert not await new.reserve("revision-2-tts", 8)
        assert book.snapshot()["total_vnd"] == book.snapshot()["unknown_vnd"] == 33
        # Restart process/same ledger không biến tiền bị hủy thành miễn phí.
        reopened = BudgetLedger(book.path, day=lambda: "2026-10-22")
        assert reopened.snapshot()["unknown_vnd"] == 33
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
        gate = TurnBudgetGate(book, "turn-1", cap_vnd=40)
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
        assert not await gate.reserve("new-revision", 27)
        assert len([x for x in trace if x["type"] == "attempt_start"]) == 1
    asyncio.run(scenario())


@pytest.mark.parametrize('prior', ['full_reserved', 'second_revision'])
def test_prefetch_tts_budget_denied_waits_for_promote_without_losing_sentence(tmp_path, prior):
    # Cổng HTTP thật không được gọi: FakeTts chỉ sinh PCM trong RAM.
    pytest.importorskip('numpy')
    from server.voice.config import TtsConfig
    from server.voice.speaker import SpeechStream
    from server.voice.tts import FakeTts

    class PricedTts(FakeTts):
        def cost_vnd(self, text, audio_ms, usage=None):
            return 10.5

    async def scenario():
        book = ledger(tmp_path)
        gate = TurnBudgetGate(book, 'turn-1', cap_vnd=40)
        if prior == 'full_reserved':
            assert await gate.reserve('llm-preparing', 32)
            gate.mark_unknown('llm-preparing')
            before_total, before_unknown = 32, 32
        else:
            # L-27: bản đầu giữ chỗ ~28đ vừa40, usage LLM xuống7.26đ.
            # Revision2 mở được LLM nhưng TTS mới sẽ vượt40, phải hoãn.
            assert await gate.reserve('llm-1', 17.7896875)
            assert await gate.reserve('tts-1', 10.5)
            assert book.snapshot()['total_vnd'] == pytest.approx(28.2896875)
            gate.settle('llm-1', 7.26375, 'estimated')
            gate.mark_unknown('tts-1')
            assert await gate.reserve('llm-2', 17.7896875)
            gate.mark_unknown('llm-2')
            before_total, before_unknown = 35.5534375, 28.2896875
        engine = PricedTts(ms_per_char=1)
        controls, audio, events = [], [], []
        refused = asyncio.Event()
        original_reserve = gate.reserve
        async def reserve(rid, upper):
            accepted = await original_reserve(rid, upper)
            if not accepted:
                refused.set()
            return accepted
        gate.reserve = reserve
        async def send_audio(packet): audio.append(packet)
        async def emit(event): events.append(event)
        async def control(msg):
            controls.append(msg)
            if msg['type'] == 'tts_end':
                speech.on_client({'type': 'tts_state', 'turn': 1, 'seg': msg['seg'], 'state': 'end',
                                  'played_ms': msg['samples'] * 1000 / 24000})
        speech = SpeechStream(1, engine, TtsConfig(engine='fake', timeout_s=1),
                              send_audio=send_audio, send_control=control, emit=emit,
                              budget=gate, prefetch=True)
        text = 'Bạn mở file README trước nhé.'
        try:
            speech.feed(text); speech.end()
            await asyncio.wait_for(refused.wait(), 1)
            assert not engine.calls and not audio and not controls
            gate.promote()
            await speech.promote()
            result = await asyncio.wait_for(speech.done(), 1)
            assert result.completed and result.sentences_total == result.sentences_played == 1
            assert result.spoken_text == text
            assert len(engine.calls) == 1 and audio
            assert not [e for e in events if e['type'] == 'voice.error']
            assert book.snapshot()['total_vnd'] == pytest.approx(before_total + 10.5)
            assert book.snapshot()['unknown_vnd'] == pytest.approx(before_unknown)
        finally:
            await speech.cancel('test_cleanup')
    asyncio.run(scenario())
