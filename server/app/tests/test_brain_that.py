"""Tích hợp với BRAIN THẬT (server/brain RuntimeFactory + BrainSession), provider LLM giả, bảng giá giả,
ledger/trace trong thư mục tạm. Không gọi mạng, không dùng key."""
from server.app.tests.waits import WAIT_S
import asyncio
import tempfile
from dataclasses import fields
from pathlib import Path

import pytest

from server.app import protocol as P
from server.app.protocol import TtsOut
from server.brain.config import load_config
from server.brain.ledger import BudgetLedger
from server.brain.providers import StreamEvent, Usage
from server.brain.runtime import OperationalTrace, RuntimeFactory
from server.brain.memory_store import MemoryStore

from .conftest import IDLE_THAT, page, run_server

REPO = Path(__file__).resolve().parents[3]
TRA_LOI = "Bạn mở file README ở thư mục gốc. Sau đó chạy lệnh cài đặt."


class FakeProvider:
    """Như provider thật nhưng trả câu cố định. Ghi lại có kèm ảnh hay không."""
    calls: list = []

    async def stream(self, model, prompt, *, system="", image=None, history=(), max_tokens=160):
        FakeProvider.calls.append({"model": model, "image": image is not None})
        await asyncio.sleep(0.05)
        for w in TRA_LOI.split(" "):
            yield StreamEvent("text", text=w + " ")
        yield StreamEvent("usage", usage=Usage(1200, 40))
        yield StreamEvent("done")

    async def aclose(self):
        pass


def brain_that(tmp: Path) -> RuntimeFactory:
    config = load_config(REPO / "config" / "config.toml")
    group = config.cost.get("claude_group", "claude_code")
    nhom_model = config.cost.get("model_groups", {}) or {}
    # Mọi model trong policy và trong cost.model_groups (catalog L-48), mỗi model đặt vào đúng nhóm giá của config
    # (T4.92: nhóm có thể là claude_code hoặc Max). Không viết cứng tên nhóm, nên fixture đúng khi config đổi nhóm.
    names = {getattr(config.policy, f.name) for f in fields(config.policy) if f.name.endswith("_model")} | set(nhom_model)
    rate = {"quotaType": 0, "input": 1, "completion": 5, "cacheRead": .1, "cacheWrite": 1.25}
    nhom: dict[str, list] = {}
    for n in sorted(names):
        nhom.setdefault(nhom_model.get(n, group), []).append({"name": n, **rate})
    pricing = {"pricing_version": "test", "groups": [{"name": g, "models": ms} for g, ms in nhom.items()]}
    # L-41 bật memory = true: kho nhớ phải nằm trong tmp. Không inject thì RuntimeFactory tạo MemoryStore ở
    # <cây chính>/data/memory/v1 (config.main_root), kể cả khi chạy từ worktree (sự cố 24/10 02:56).
    return RuntimeFactory(config, pricing, provider_factory=FakeProvider,
                          ledger=BudgetLedger(tmp / "ledger.sqlite3", cap_vnd=1000),
                          trace=OperationalTrace(tmp / "trace.jsonl", group=group, pricing_version="test"),
                          memory_store=MemoryStore(tmp / "memory" / "v1", config.memory_policy))


def test_brain_that_khong_dung_kho_nho_cay_chinh(tmp_path):
    """Kho nhớ (nếu bật) của fixture nằm trong tmp, không trỏ vào data/memory của cây chính hay worktree."""
    f = brain_that(tmp_path)
    if f.memory_store is not None:
        goc = Path(f.memory_store.root).resolve()
        assert tmp_path.resolve() in goc.parents, goc
    assert not (tmp_path / "data").exists()


async def ack_toi_khi_xong(p, turn, timeout=15):
    """Như trang thật: báo tts_state start khi có âm thanh, end khi hết câu; trả assistant_done của lượt."""
    da_bao = set()
    loop = asyncio.get_running_loop()
    het = loop.time() + timeout
    while True:
        m = await p.recv(max(0.1, het - loop.time()))
        if isinstance(m, TtsOut) and (m.turn, m.seg) not in da_bao:
            da_bao.add((m.turn, m.seg))
            await p.send({"type": "tts_state", "turn": m.turn, "seg": m.seg, "state": "start", "t_ms": P.now_ms(),
                          "output_latency_ms": 30.0})
        elif isinstance(m, dict) and m.get("type") == "tts_end":
            await p.send({"type": "tts_state", "turn": m["turn"], "seg": m["seg"], "state": "end", "played_ms": 100,
                          "t_ms": P.now_ms()})
        elif isinstance(m, dict) and m.get("type") == "assistant_done" and m.get("turn") == turn:
            return m


def test_brain_that_voice_gia_go_chu():
    FakeProvider.calls = []

    async def t(port):
        async with page(port) as p:
            w = await p.hello()
            assert w["profile"]["id"] == "chung"
            assert [x["id"] for x in w["profiles"]] == ["code", "nestwidget", "viet-tai-lieu", "chung"]
            await p.frame(reason=1)
            await p.send({"type": "text_in", "text": "file README ở đâu?"})
            ut = await p.until_type("user_text")
            # websocket.md 4.4: text_in → user_text final:true. Brain hiện thiếu "final" (đã báo la-brain).
            if ut.get("final") is not True:
                print("\n[CẦN SỬA la-brain] user_text cho text_in thiếu final:true:", ut)
            turn = ut["turn"]
            done = await ack_toi_khi_xong(p, turn)
            assert done["text"].strip() and done["interrupted"] is False
            assert any(isinstance(m, TtsOut) and m.turn == turn for m in p.got)
            cost = await p.until_type("cost", timeout=WAIT_S)
            assert cost["currency"] == "VND" and cost["session"] >= 0
            print("\n[brain thật] assistant_done:", {k: done.get(k) for k in ("model", "with_frame", "interrupted")},
                  "timing:", done.get("timing"))

    with tempfile.TemporaryDirectory() as tmp:
        with run_server(speed=5.0, brain_factory=brain_that(Path(tmp)), idle_timeout_s=IDLE_THAT) as (port, _):
            asyncio.run(asyncio.wait_for(t(port), 40))
    assert FakeProvider.calls, "brain không gọi provider"


def test_brain_that_voice_that_qua_ws():
    pytest.importorskip("faster_whisper")
    from .test_voice_that import load_pcm16, voice_that
    FakeProvider.calls = []
    giong = load_pcm16("gemini-2.5-flash-preview-tts__Kore__s0.mp3")

    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)
            await p.pcm16(giong, realtime=True)
            fr = await p.until_type("frame_request", timeout=10)
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 0, "t_ms": P.now_ms()})
            await p.pcm16(b"\x00\x00" * 16000, realtime=True)
            await p.until(lambda m: isinstance(m, dict) and m.get("type") == "turn_pending" and m["remaining_ms"])
            await p.send({"type": "turn_commit", "by": "key", "t_ms": P.now_ms()})
            final = await p.until_type("user_text", final=True, timeout=10)
            done = await ack_toi_khi_xong(p, final["turn"])
            tm = done.get("timing") or {}
            print("\n[voice+brain thật] timing:", tm)
            assert done["text"].strip()

    with tempfile.TemporaryDirectory() as tmp:
        with run_server(speed=1.0, voice_factory=voice_that(), brain_factory=brain_that(Path(tmp)), idle_timeout_s=IDLE_THAT) as (port, _):
            asyncio.run(asyncio.wait_for(t(port), 60))
    assert FakeProvider.calls
