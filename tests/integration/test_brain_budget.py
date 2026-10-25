"""QA độc lập: Engine/AsyncProvider/Ledger runtime thật, HTTP hoàn toàn giả.

Các ca này kiểm ledger/provider; test_app_brain.py kiểm thêm điều phối phiên.
"""
import asyncio
from server.app.tests.waits import WAIT_S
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


def test_cancelled_llm_drain_and_unknown_tts_share_turn_cap(tmp_path):
    async def scenario():
        started, release = asyncio.Event(), asyncio.Event()
        class Hanging(BytesStream):
            async def __aiter__(self):
                started.set()
                await release.wait()
                yield sse({'type':'message_start','message':{'usage':{'input_tokens':263}}})
                yield sse({'type':'message_delta','usage':{'output_tokens':0}})
                yield sse({'type':'message_stop'})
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
            await asyncio.wait_for(started.wait(), WAIT_S)
            with pytest.raises(ProviderError, match="engine_not_ready"):
                await engine.generate("second-utterance", on_text=on_text, budget=gate)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            gate.mark_unknown("tts-in-flight")
            # L36: cancel chỉ ngừng phát; chưa có EOF thì vẫn giữ LLM8+TTS6.
            assert not body.closed and book.snapshot()['unknown_vnd']==14
            assert not await gate.reserve('before-drain',27)
            release.set()
            await asyncio.wait_for(engine.wait_drained(),WAIT_S)
        assert body.closed
        snap = book.snapshot()
        assert snap["unknown_vnd"] == 6  # T4.25 chỉ LLM hủy có thể estimated; TTS vẫn unknown.
        assert snap["total_vnd"] == pytest.approx(6.85475)
        end = next(x for x in trace if x["type"] == "attempt_end")
        assert end.get('usage_basis') is None  # usage cuối đã về, không còn dùng bound nửa stream.
        assert end["usage"]["input_tokens"] == 263
        assert snap["requests"][end["attempt_id"]] == {"vnd": .85475, "status": "estimated"}
        assert await gate.reserve("new-revision", 27)
        assert not await gate.reserve("too-much", 7)
        assert len([x for x in trace if x["type"] == "attempt_start"]) == 1
    asyncio.run(scenario())


@pytest.mark.parametrize('events,expected,input_tokens,output_tokens', [
    ([], .85475, 263, 0),
    ([{'type': 'message_start', 'message': {'usage': {'input_tokens': 100}}}],
     .325, 100, 0),
    ([{'type': 'message_start', 'message': {'usage': {'input_tokens': 100, 'output_tokens': 1}}},
      {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'áááááá'}}],
     .39, 100, 4),
    ([{'type': 'message_start', 'message': {'usage': {'input_tokens': 100, 'output_tokens': 1,
        'cache_read_input_tokens': 20, 'cache_creation_input_tokens': 30}}},
      {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'áááááá'}},
      {'type': 'message_delta', 'usage': {'output_tokens': 7}},
      {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'abc'}}],
     .583375, 100, 8),
])
def test_drained_final_cost_persists_and_releases_only_llm_surplus_not_unknown_tts(
        tmp_path, events, expected, input_tokens, output_tokens):
    async def scenario():
        waiting, release = asyncio.Event(), asyncio.Event()
        class Paused(BytesStream):
            async def __aiter__(self):
                for event in events:
                    yield sse(event)
                waiting.set()
                await release.wait()
                if not events:
                    yield sse({'type':'message_start','message':{'usage':{'input_tokens':263}}})
                yield sse({'type':'message_delta','usage':{'output_tokens':output_tokens}})
                yield sse({'type':'message_stop'})
        body, trace = Paused([]), []
        async def handler(request):
            return httpx.Response(200, headers={'content-type': 'text/event-stream'}, stream=body)
        book = ledger(tmp_path)
        gate = TurnBudgetGate(book, 'same-turn', cap_vnd=40)
        assert await gate.reserve('tts', 6)
        gate.mark_unknown('tts')
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            engine = BrainEngine(AsyncProvider(client=client, key_reader=lambda: 'fixture-key'),
                                 book, RATES, Policy(hedge_enabled=False), trace=trace.append)
            async def text(delta): pass
            task = asyncio.create_task(engine.generate('fixture', on_text=text, budget=gate))
            await asyncio.wait_for(waiting.wait(), WAIT_S)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert not body.closed
            assert book.snapshot()['unknown_vnd']==14
            assert not await gate.reserve('before-eof',27)
            release.set()
            await asyncio.wait_for(engine.wait_drained(),WAIT_S)
        assert body.closed
        end = next(e for e in trace if e['type'] == 'attempt_end')
        assert end.get('usage_basis') is None
        assert end['usage']['input_tokens']==input_tokens
        assert end['usage']['output_tokens']==output_tokens
        assert float(end['cost']['vnd']) == pytest.approx(expected)
        assert 'áá' not in json.dumps(trace, ensure_ascii=False)
        reopened = ledger(tmp_path)
        snap = reopened.snapshot()
        assert snap['unknown_vnd'] == 6
        assert snap['total_vnd'] == pytest.approx(6 + expected)
        assert snap['requests']['tts'] == {'vnd': 6, 'status': 'unknown'}
        assert snap['requests'][end['attempt_id']]['status'] == 'estimated'
        # Mở kết nối khác không trả lại TTS hoặc phục hồi reserve LLM cũ=8đ.
        next_revision = TurnBudgetGate(reopened, 'same-turn', cap_vnd=40)
        assert await next_revision.reserve('next-llm', 27)
        assert await next_revision.reserve('next-tts', 6)
        assert not await next_revision.reserve('over-cap', 1)
        assert len(snap['requests']) == 2 and engine.busy is False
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
            await asyncio.wait_for(refused.wait(), WAIT_S)
            assert not engine.calls and not audio and not controls
            gate.promote()
            await speech.promote()
            result = await asyncio.wait_for(speech.done(), WAIT_S)
            assert result.completed and result.sentences_total == result.sentences_played == 1
            assert result.spoken_text == text
            assert len(engine.calls) == 1 and audio
            assert not [e for e in events if e['type'] == 'voice.error']
            assert book.snapshot()['total_vnd'] == pytest.approx(before_total + 10.5)
            assert book.snapshot()['unknown_vnd'] == pytest.approx(before_unknown)
        finally:
            await speech.cancel('test_cleanup')
    asyncio.run(scenario())
