"""Test tầng /ws với voice/brain giả, qua WebSocket thật (uvicorn + websockets)."""
import asyncio
from .waits import WAIT_S, wait_until
import time

import httpx
import pytest

from server.app import protocol as P
from server.app.protocol import TtsOut

from .conftest import Page, close_code, page, run_server


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 30))


def is_tts(m) -> bool:
    return isinstance(m, TtsOut)


# ---------- kết nối và bắt tay ----------

@pytest.mark.parametrize("origin", ["http://evil.example", "http://localhost:1", None])
def test_origin_sai_bi_dong_4003(server, origin):
    port, _ = server

    async def t():
        async with page(port, origin=origin) as p:
            assert await close_code(p) == P.CLOSE_BAD_ORIGIN
    run(t())


def test_khong_gui_hello_bi_dong_4000(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            assert await close_code(p) == P.CLOSE_BAD_HELLO
    run(t())


@pytest.mark.parametrize("first", [{"type": "hello", "proto": 2}, {"type": "ping"}, "không phải json"])
def test_hello_sai_bi_dong_4000(server, first):
    port, _ = server

    async def t():
        async with page(port) as p:
            await (p.ws.send(first) if isinstance(first, str) else p.send(first))
            assert await close_code(p) == P.CLOSE_BAD_HELLO
    run(t())


def test_welcome_va_ping(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            w = await p.hello()
            assert w["proto"] == 1 and w["resumed"] is False and w["session_id"].startswith("s_")
            assert w["controls"] == {"vision": "on", "listen": "on"}
            assert w["frame"]["max_edge"] == 1280 and w["profile"]["id"] == "chung"
            assert w["frame"]["jpeg_quality"] == 0.9                     # T4.39
            assert [x["id"] for x in w["profiles"]] == ["code", "nestwidget", "viet-tai-lieu", "chung"]
            assert w["session"] == "active" and w["state"] == "idle"
            await p.send({"type": "ping", "t_ms": 123})
            pong = await p.until_type("pong")
            assert pong["t_ms"] == 123 and pong["server_t_ms"] > 0
    run(t())


def test_im_lang_qua_lau_bi_dong_4008():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            t0 = time.monotonic()
            assert await close_code(p) == P.CLOSE_TIMEOUT
            assert 0.8 <= time.monotonic() - t0 < 3
    with run_server(idle_timeout_s=1.0) as (port, _):
        run(t(port))


# ---------- một lượt nói ----------

def test_luot_noi_day_du_co_frame_request(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.audio(400, True)
            await p.until_type("state", state="user_speaking")
            fr = await p.until_type("frame_request")           # L-03: tầng /ws xin khung khi bắt đầu nói
            assert fr["reason"] == "user_spoke"
            await p.frame(reason=5, req_id=fr["id"])
            await p.audio(800, False)
            # tầng /ws tạo user_text từ user.transcript_preview của voice
            partial = await p.until_type("user_text", final=False)
            turn = partial["turn"]
            final = await p.until_type("user_text", turn=turn, final=True)
            assert final["text"]
            await p.until_type("state", state="thinking")
            await p.until_type("assistant_text", turn=turn)
            start = await p.until_type("tts_start", turn=turn, seg=0)
            assert start["rate"] == 24000 and start["format"] == "s16le"
            chunk = await p.until(is_tts)
            assert (chunk.turn, chunk.seg, chunk.rate) == (turn, 0, 24000) and len(chunk.pcm) == 4800
            await p.until_type("tts_end", turn=turn, seg=0)
            done = await p.until_type("assistant_done", turn=turn, timeout=10)
            assert done["with_frame"] is True and done["interrupted"] is False
            tm = done["timing"]   # tên mốc L-14, đồng hồ máy chủ
            assert tm["llm_first_text_ms"] <= tm["tts_first_byte_ms"]
            assert 690 <= tm["turn_final_ms"] - tm["speech_end_ms"] <= 760   # im lặng 700 ms của VAD giả
            cost = await p.until_type("cost")
            assert cost["last"]["turn"] == turn
            # voice báo idle khi đọc xong, trước assistant_done của brain
            assert any(isinstance(m, dict) and m.get("type") == "state" and m["state"] == "idle" for m in p.got)
            # thứ tự: tts_start trước mọi gói TTS_OUT của câu đó, tts_end sau
            ty = p.types()
            assert ty.index("tts_start") < ty.index(f"TTS_OUT t{turn}s0") < ty.index("tts_end")
    run(t())


def test_tieng_ngan_bi_bo_dropped(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.audio(220, True)   # đủ 200 ms để bắt đầu, nhưng < 300 ms thì bị bỏ
            await p.audio(800, False)
            m = await p.until_type("user_text", final=True)
            assert m.get("dropped") is True and m["text"] == ""
    run(t())


# ---------- nói chen và dừng ----------

def test_noi_chen_dung_tts_ngay():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "text_in", "text": "giải thích lỗi"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            first = await p.until(is_tts)
            assert first.turn == turn
            # trang báo câu 0 bắt đầu phát
            await p.send({"type": "tts_state", "turn": turn, "seg": 0, "state": "start", "t_ms": P.now_ms()})
            t0 = time.monotonic()
            await p.audio(400, True)
            stop = await p.until_type("tts_stop", turn=turn)
            dt_ms = (time.monotonic() - t0) * 1000
            assert stop["reason"] == "barge_in"
            print(f"\n[đo] gửi xong 400 ms tiếng → nhận tts_stop: {dt_ms:.1f} ms (không tính 300 ms VAD cần)")
            assert dt_ms < 200
            await p.send({"type": "tts_state", "turn": turn, "seg": 0, "state": "stopped", "played_ms": 300,
                          "t_ms": P.now_ms()})
            done = await p.until_type("assistant_done", turn=turn)
            assert done["interrupted"] is True
            # lượt mới của người dùng bắt đầu ngay sau tts_stop; tầng /ws đã cấp turn kế tiếp
            assert any(isinstance(m, dict) and m.get("type") == "state" and m["state"] == "user_speaking" for m in p.got)
            s = next(iter(app.state.hub.sessions.values()))
            assert turn + 1 in s._utt_turn.values()
            # sau tts_stop không còn gói TTS_OUT nào của lượt cũ
            idx = p.got.index(stop)
            assert not any(is_tts(m) and m.turn == turn for m in p.got[idx + 1:])
    with run_server(speed=2.0) as (port, app):
        run(t(port))


def test_bam_dung_interrupt():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "text_in", "text": "kể dài dài"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            await p.until(is_tts)
            await p.send({"type": "interrupt", "reason": "button"})
            stop = await p.until_type("tts_stop", turn=turn)
            assert stop["reason"] == "user_stop"
            done = await p.until_type("assistant_done", turn=turn)
            assert done["interrupted"] is True
    with run_server(speed=2.0) as (port, _):
        run(t(port))


# ---------- tạm dừng nhìn / nghe ----------

def test_tam_dung_nhin_xoa_khung_va_khong_xin_khung(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)
            await p.send({"type": "controls", "vision": "paused"})
            c = await p.until_type("controls")
            assert c["vision"] == "paused" and c["by"] == "page"
            await p.frame(reason=2)          # khung tới lúc đang tạm dừng: bị bỏ
            await p.audio(400, True)
            await p.audio(800, False)
            turn = (await p.until_type("user_text", final=True))["turn"]
            done = await p.until_type("assistant_done", turn=turn, timeout=10)
            assert done["with_frame"] is False
            assert "frame_request" not in p.types()
            # tiếp tục nhìn: khung mới được dùng
            await p.send({"type": "controls", "vision": "on"})
            await p.until_type("controls", vision="on")
            await p.frame(reason=7)
            await p.send({"type": "text_in", "text": "giờ thấy chưa"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            done = await p.until_type("assistant_done", turn=turn, timeout=10)
            assert done["with_frame"] is True
    run(t())


def test_tam_dung_nghe_bo_am_thanh(server):
    port, app = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "controls", "listen": "paused"})
            await p.until_type("controls", listen="paused")
            await p.audio(600, True)
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            assert "state" not in p.types()
            s = next(iter(app.state.hub.sessions.values()))
            assert s.stats.audio_packets == 0 and s.stats.audio_dropped_paused == 30
    run(t())


def test_controls_sai_bao_bad_packet(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "controls", "vision": "maybe"})
            n = await p.until_type("notice")
            assert n["code"] == "bad_packet"
    run(t())


# ---------- kết nối lại và thay thế ----------

def test_ket_noi_lai_giu_phien_va_lich_su(server):
    port, app = server

    async def t():
        async with page(port) as p1:
            w1 = await p1.hello()
            await p1.frame(reason=1)
            await p1.send({"type": "text_in", "text": "câu một"})
            await p1.until_type("assistant_done", timeout=10)
        await wait_until(lambda: app.state.hub.sessions[w1["session_id"]].conn is None, why="chưa detach")
        async with page(port) as p2:
            w2 = await p2.hello(resume={"session_id": w1["session_id"], "last_turn": 1})
            assert w2["resumed"] is True and w2["session_id"] == w1["session_id"]
            h = await p2.until_type("history")
            assert [i["role"] for i in h["items"]] == ["user", "assistant"]
            await p2.until_type("cost")
            # khung cũ đã bị xoá khi mất kết nối
            await p2.send({"type": "text_in", "text": "câu hai"})
            done = await p2.until_type("assistant_done", timeout=10)
            assert done["with_frame"] is False and done["turn"] == 2
        async with page(port) as p3:
            w3 = await p3.hello(resume={"session_id": "s_khongco"})
            assert w3["resumed"] is False and w3["session_id"] != w1["session_id"]
    run(t())


def test_phien_het_han():
    async def t(port, app):
        async with page(port) as p1:
            w1 = await p1.hello()
        await wait_until(lambda: w1["session_id"] not in app.state.hub.sessions, why="chưa hết TTL")
        async with page(port) as p2:
            w2 = await p2.hello(resume={"session_id": w1["session_id"]})
            assert w2["resumed"] is False
    with run_server(session_ttl_s=0.3) as (port, app):
        run(t(port, app))


def test_ket_noi_moi_thay_ket_noi_cu_4001(server):
    port, _ = server

    async def t():
        async with page(port) as p1:
            await p1.hello()
            async with page(port) as p2:
                await p2.hello()
                assert await close_code(p1) == P.CLOSE_REPLACED
                await p2.send({"type": "ping", "t_ms": 5})
                assert (await p2.until_type("pong"))["t_ms"] == 5
    run(t())


def test_mat_ket_noi_giua_luot_huy_luot(server):
    port, app = server

    async def t():
        async with page(port) as p1:
            w = await p1.hello()
            await p1.send({"type": "text_in", "text": "đang nói thì rút dây"})
            await p1.until(is_tts)
        s = app.state.hub.sessions[w["session_id"]]
        await wait_until(lambda: s.conn is None and s.brain.history and s.brain.history[-1].get("interrupted"),
                         why="detach chưa chốt lịch sử interrupted")
        hist = s.brain.history
        assert hist[-1]["role"] == "assistant" and hist[-1]["interrupted"] is True
        assert s.conn is None and s.latest_frame() is None
    run(t())


# ---------- giới hạn ----------

def test_gioi_han_va_goi_sai(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "x", "pad": "a" * (70 * 1024)})
            assert (await p.until_type("notice"))["code"] == "too_large"
            await p.ws.send(b"\x09\x01" + b"\x00" * 30)
            assert (await p.until_type("notice"))["code"] == "bad_packet"
            await p.send({"type": "text_in", "text": "a" * 5000})
            # too_large đã báo trong 5 s qua nên bị gộp; kết nối vẫn sống
            await p.send({"type": "loai_la"})
            await p.send({"type": "ping", "t_ms": 9})
            assert (await p.until_type("pong"))["t_ms"] == 9
    run(t())


def test_profile_set(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "profile_set", "id": "viet-tai-lieu"})
            m = await p.until_type("profile")
            assert m["id"] == "viet-tai-lieu" and m["name"] == "Viết tài liệu"
            await p.send({"type": "profile_set", "id": "docs"})   # ID cũ không còn hợp lệ (L-10)
            assert (await p.until_type("notice"))["code"] == "bad_packet"
    run(t())


# ---------- phục vụ trang tĩnh ----------

def test_phuc_vu_trang_tinh(server):
    port, _ = server
    base = f"http://127.0.0.1:{port}"
    with httpx.Client() as c:
        r = c.get(base + "/")
        assert r.status_code == 200 and "Live Assistant" in r.text
        assert c.get(base + "/fixtures/terminal-error.jpg").status_code == 200
        for bad in ["/../PLAN.md", "/%2e%2e/PLAN.md", "/fixtures/..%2f..%2fPLAN.md", "/fixtures/../../PLAN.md"]:
            assert c.get(base + bad).status_code == 404, bad


# ---------- hai mức dừng (L-10) ----------

def test_interrupt_chi_huy_luot_khong_dung_phien():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "text_in", "text": "kể dài"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            await p.until(is_tts)
            await p.send({"type": "interrupt", "reason": "esc"})
            assert (await p.until_type("tts_stop", turn=turn))["reason"] == "user_stop"
            await p.until_type("assistant_done", turn=turn)
            assert "session_stop" not in p.types()
            # phiên vẫn chạy: nói tiếp được, gõ tiếp được
            await p.audio(400, True)
            await p.until_type("state", state="user_speaking")
            await p.audio(800, False)
            await p.until_type("user_text", final=True, turn=turn + 1)
    with run_server(speed=2.0) as (port, _):
        run(t(port))


def test_session_stop_dung_het_va_chan_goi_moi():
    async def t(port, app):
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)
            await p.send({"type": "text_in", "text": "kể dài"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            await p.until(is_tts)
            await p.send({"type": "session_stop", "by": "button"})
            assert (await p.until_type("tts_stop", turn=turn))["reason"] == "user_stop"
            assert (await p.until_type("session_stop"))["by"] == "button"
            await p.until_type("state", state="stopped")
            done = next(m for m in p.got if isinstance(m, dict) and m.get("type") == "assistant_done")
            assert done["interrupted"] is True
            s = next(iter(app.state.hub.sessions.values()))
            assert s.active is False and s.latest_frame() is None
            # đã dừng: bỏ âm thanh, khung, text_in; không xin khung
            n_before = len(p.got)
            await p.audio(600, True)
            await p.frame(reason=2)
            await p.send({"type": "text_in", "text": "còn nghe không"})
            assert (await p.until_type("notice"))["code"] == "session_stopped"
            await p.send({"type": "ping", "t_ms": 7})
            await p.until_type("pong")
            later = [m.get("type") for m in p.got[n_before:] if isinstance(m, dict)]
            assert later == ["notice", "pong"], later
            assert s.latest_frame() is None and s.stats.dropped_stopped >= 31
            # bắt đầu lại bằng nút
            await p.send({"type": "session_start", "by": "button", "controls": {"vision": "on", "listen": "on"},
                          "sharing": {"active": True, "width": 1920, "height": 1080, "surface": "window"}})
            assert (await p.until_type("session_start"))["by"] == "button"
            assert (await p.until_type("controls"))["vision"] == "on"
            await p.until_type("state", state="idle")
            await p.audio(400, True)
            await p.until_type("frame_request")
            await p.audio(800, False)
            await p.until_type("user_text", final=True)
    with run_server(speed=2.0) as (port, app):
        run(t(port, app))


def test_lenh_noi_dung_phien_tu_may_chu(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "text_in", "text": "Dừng phiên"})
            assert (await p.until_type("session_stop"))["by"] == "voice"
            await p.until_type("state", state="stopped")
    run(t())


def test_hello_khi_phien_dang_dung(server):
    port, app = server

    async def t():
        async with page(port) as p:
            w = await p.hello(session="stopped")
            assert w["session"] == "stopped" and w["state"] == "stopped"
            await p.audio(600, True)
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            assert "state" not in p.types()
    run(t())


# ---------- L-13 / L-14 ----------

def test_dong_ho_quy_doi_va_moc_playback(server):
    port, app = server

    async def t():
        async with page(port) as p:
            await p.hello()
            # Giả lập đồng hồ trang chậm hơn máy chủ 5000 ms.
            await p.send({"type": "ping", "t_ms": P.now_ms() - 5000, "clock": {"offset_ms": 5000.0, "rtt_ms": 2.0}})
            pong = await p.until_type("pong")
            assert pong["server_rx_ms"] <= pong["server_tx_ms"] == pong["server_t_ms"]
            await p.send({"type": "ping", "t_ms": 1, "clock": {"offset_ms": 9999.0, "rtt_ms": 50.0}})  # rtt lớn: bỏ
            await p.until_type("pong")
            s = next(iter(app.state.hub.sessions.values()))
            assert s.clock.offset_ms == 5000.0
            await p.send({"type": "text_in", "text": "đo mốc"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            await p.until(is_tts)
            t_page = P.now_ms() - 5000
            await p.send({"type": "tts_state", "turn": turn, "seg": 0, "state": "start", "t_ms": t_page,
                          "output_latency_ms": 42.5})
            done = await p.until_type("assistant_done", turn=turn, timeout=10)
            tm = done["timing"]
            assert tm["playback_start_ms"] == pytest.approx(t_page + 5000)
            assert tm["output_latency_ms"] == 42.5
            assert tm["tts_first_byte_ms"] <= tm["playback_start_ms"] + 50
    run(t())


def test_frame_unchanged_xac_nhan_lai_khung_cache(server):
    port, app = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)                      # seq 0
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            s = next(iter(app.state.hub.sessions.values()))
            f0 = s.latest_frame()
            assert f0.seq == 0 and f0.last_confirmed_mono == f0.received_mono
            # máy chủ xin khung (lúc bắt đầu nói); màn hình không đổi → frame_unchanged
            await p.audio(400, True)
            fr = await p.until_type("frame_request")
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 0, "t_ms": P.now_ms()})
            await p.send({"type": "ping", "t_ms": 2})
            await p.until_type("pong")
            assert s.latest_frame() is f0 and f0.last_confirmed_mono > f0.received_mono
            assert s.stats.frames_unchanged_ok == 1
            # sai seq hoặc id không chờ: bị từ chối, không làm mới
            mark = f0.last_confirmed_mono
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 0})
            await p.send({"type": "frame_unchanged", "id": 999, "frame_seq": 7})
            await p.send({"type": "ping", "t_ms": 3})
            await p.until_type("pong")
            assert f0.last_confirmed_mono == mark and s.stats.frames_unchanged_rejected == 2
            # tạm dừng nhìn: khung bị xoá, epoch tăng
            ep = f0.epoch
            await p.send({"type": "controls", "vision": "paused"})
            await p.until_type("controls")
            assert s.latest_frame() is None and s._epoch == ep + 1
    run(t())


def test_brain_duoc_bao_khi_controls_doi():
    seen = []

    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "controls", "vision": "paused"})
            await p.until_type("controls")
            await p.send({"type": "controls", "listen": "paused"})
            await p.until_type("controls", listen="paused")

    from server.app.fakes import FakeBrain
    orig = FakeBrain.on_client

    async def spy(self, msg):
        if msg.get("type") == "controls":
            seen.append((msg["vision"], msg["listen"], msg["by"]))
        await orig(self, msg)

    FakeBrain.on_client = spy
    try:
        with run_server() as (port, _):
            run(t(port))
    finally:
        FakeBrain.on_client = orig
    assert ("paused", "on", "page") in seen and ("paused", "paused", "page") in seen


# ---------- L-17: cửa sổ chờ và gửi ngay ----------

def test_turn_pending_resumed_va_turn_commit():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.audio(400, True)
            await p.audio(500, False)                       # ngừng 500 ms: bắt đầu đếm ngược
            w = await p.until(lambda m: isinstance(m, dict) and m.get("type") == "turn_pending" and m["remaining_ms"])
            turn = w["turn"]
            assert 4400 <= w["remaining_ms"] <= 4600 and w["deadline_ms"] > P.now_ms()
            await p.audio(300, True)                        # nói tiếp: ẩn đếm ngược, vẫn cùng lượt
            r = await p.until(lambda m: isinstance(m, dict) and m.get("type") == "turn_pending" and m["remaining_ms"] is None)
            assert r["turn"] == turn
            await p.audio(500, False)
            await p.until(lambda m: isinstance(m, dict) and m.get("type") == "turn_pending" and m["remaining_ms"])
            t0 = time.monotonic()
            await p.send({"type": "turn_commit", "by": "key", "t_ms": P.now_ms()})
            final = await p.until_type("user_text", final=True, turn=turn)
            assert final["text"] and time.monotonic() - t0 < 0.5   # không phải chờ hết 5 s
            done = await p.until_type("assistant_done", turn=turn, timeout=10)
            assert done["timing"]["turn_final_ms"] is not None
    with run_server(end_of_turn_ms=5000) as (port, _):
        run(t(port))


def test_turn_commit_khi_khong_cho_bi_bo_qua(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "turn_commit", "by": "key"})
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            assert "user_text" not in p.types() and "notice" not in p.types()
    run(t())


# ---------- T4.8: health, /ready, CSP, notice ----------

def test_ready_health_va_csp():
    trang_thai = {"v": {"ready": False, "status": "loading", "problems": []}}

    async def t(port):
        async with page(port) as p:
            w = await p.hello()
            assert w["health"]["status"] == "loading" and w["features"] == {"barge_in": True}
            assert set(w["privacy"]) == {"llm", "tts", "tts_mode"}
            trang_thai["v"] = {"ready": True, "status": "degraded", "problems": ["VRAM còn 300 MiB < 500 MiB"]}
            h = await p.until_type("health", timeout=WAIT_S)
            assert h == {"type": "health", "ready": True, "status": "degraded", "problems": ["VRAM còn 300 MiB < 500 MiB"]}

    with run_server(health=lambda: trang_thai["v"], health_poll_s=0.1) as (port, _):
        base = f"http://127.0.0.1:{port}"
        # run_server đã báo startup hoàn tất, không cần ngủ để đoán readiness.
        with httpx.Client() as c:
            r = c.get(base + "/ready")
            assert r.status_code == 503 and r.json()["status"] == "loading"
            assert c.get(base + "/health").json()["status"] == "loading"
            csp = c.get(base + "/").headers["content-security-policy"]
            assert "default-src 'none'" in csp and "script-src 'self'" in csp and f"ws://127.0.0.1:{port}" in csp
            assert "http:" not in csp.replace(f"ws://127.0.0.1:{port}", "") and "https:" not in csp
        run(t(port))
        with httpx.Client() as c:
            assert c.get(base + "/ready").status_code == 200   # degraded vẫn dùng được


def test_notice_tts_du_phong_va_tts_state_cho_brain():
    seen = []

    async def t(port, app):
        async with page(port) as p:
            await p.hello()
            s = next(iter(app.state.hub.sessions.values()))
            loop = asyncio.get_running_loop()
            # giả lập sự kiện của voice thật (speaker.py) trên event loop của máy chủ
            fut = asyncio.run_coroutine_threadsafe(s._on_voice_event(
                {"type": "voice.notice", "code": "provider_fallback", "turn_id": 3, "seg": 0, "engine": "piper"}), app.state.loop)
            await loop.run_in_executor(None, fut.result, WAIT_S)
            n = await p.until_type("notice")
            assert n["code"] == "tts_fallback_local" and "trong máy" in n["message"]
            await p.send({"type": "tts_state", "turn": 3, "seg": 0, "state": "start", "t_ms": P.now_ms()})
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")

    from server.app.fakes import FakeBrain
    orig = FakeBrain.on_client

    async def spy(self, msg):
        if msg.get("type") == "tts_state":
            seen.append(msg)
        await orig(self, msg)

    FakeBrain.on_client = spy
    try:
        with run_server() as (port, app):
            run(t(port, app))
    finally:
        FakeBrain.on_client = orig
    assert seen and seen[0]["state"] == "start" and "t_ms_page" in seen[0] and "clock_offset_ms" in seen[0]


def test_l26_brain_xin_khung_luc_soan_va_unchanged_lam_moi_xac_nhan(server):
    port, app = server

    async def t():
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)                          # seq 0
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            s = next(iter(app.state.hub.sessions.values()))
            f0 = s.latest_frame()
            mark0 = f0.last_confirmed_mono
            loop = asyncio.get_running_loop()
            fut = asyncio.run_coroutine_threadsafe(s.request_frame("draft", timeout=WAIT_S), app.state.loop)
            fr = await p.until_type("frame_request")
            assert fr["reason"] == "draft"
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 0})
            got = await loop.run_in_executor(None, fut.result, WAIT_S)
            assert got is f0 and f0.last_confirmed_mono > mark0
            # tạm dừng nhìn: không xin khung, trả None ngay
            await p.send({"type": "controls", "vision": "paused"})
            await p.until_type("controls")
            n_truoc = p.types().count("frame_request")
            fut = asyncio.run_coroutine_threadsafe(s.request_frame("final", timeout=WAIT_S), app.state.loop)
            assert await loop.run_in_executor(None, fut.result, WAIT_S) is None
            await p.send({"type": "ping", "t_ms": 2})
            await p.until_type("pong")
            assert p.types().count("frame_request") == n_truoc
    run(t())


# ---------- T5.2: tai nghe / loa ----------

def test_tai_nghe_bat_noi_chen_loa_thi_khong():
    async def t(port, app):
        async with page(port) as p:
            w = await p.hello()   # không báo tai nghe → loa
            assert w["features"]["barge_in"] is False and w["audio_device"] == {"headphones": False, "half_duplex": True}
            s = next(iter(app.state.hub.sessions.values()))
            assert s.voice.half_duplex is True
            # loa: đang nói thì không nghe, nên không nói chen được
            await p.send({"type": "text_in", "text": "kể dài"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            await p.until(is_tts)
            await p.audio(600, True)
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            assert not any(isinstance(m, dict) and m.get("type") == "tts_stop" for m in p.got)
            await p.until_type("assistant_done", turn=turn, timeout=10)
            # tai nghe: full-duplex
            await p.send({"type": "audio_device", "headphones": True, "by": "page"})
            d = await p.until_type("audio_device")
            assert d == {"type": "audio_device", "headphones": True, "half_duplex": False, "barge_in": True}
            assert s.voice.half_duplex is False
            await p.send({"type": "text_in", "text": "kể nữa"})
            turn = (await p.until_type("user_text", final=True, turn=turn + 1))["turn"]
            await p.until(lambda m: is_tts(m) and m.turn == turn)
            await p.audio(400, True)
            assert (await p.until_type("tts_stop", turn=turn))["reason"] == "barge_in"
            # sai kiểu thì bỏ qua, giữ nguyên
            await p.send({"type": "audio_device", "headphones": "có"})
            assert (await p.until_type("audio_device"))["headphones"] is True
    with run_server(speed=5.0, features={"barge_in": False}) as (port, app):
        run(t(port, app))


def test_cau_hinh_full_duplex_thi_loa_van_noi_chen(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            w = await p.hello(audio_device={"headphones": False})
            assert w["features"]["barge_in"] is True and w["audio_device"]["half_duplex"] is False
    run(t())


def test_fake_voice_finish_control():
    from server.app.fakes import FakeVoice
    from server.app.session import VoiceHooks

    async def t():
        sent = []

        async def ghi(m):
            sent.append(m)

        async def bo(_):
            pass

        v = FakeVoice(VoiceHooks(emit=bo, send_audio=bo, send_control=ghi, next_turn=lambda: 7))
        v._turn, v.state = 7, "thinking"
        assert v.finish_control(6) is False                 # lượt cũ
        assert v.finish_control(7) is True and v.state == "idle"
        await asyncio.sleep(0)
        assert sent[-1]["type"] == "state" and sent[-1]["state"] == "idle" and sent[-1]["turn"] == 7
        assert v.finish_control(7) is False                 # không còn ở thinking
        v.state = "thinking"
        sp = v.speak(7)                                     # đang có stream của lượt này
        assert v.finish_control(7) is False
        await sp.cancel("user_stop")
    asyncio.run(t())


def test_voice_cost_muon_sau_dung_phien_van_toi_brain(server):
    """T5.15: voice.cost đến sau session_stop vẫn chuyển brain (upsert tiền TTS); lời nói thì bỏ."""
    port, app = server

    async def t():
        async with page(port) as p:
            await p.hello()
            s = next(iter(app.state.hub.sessions.values()))
            nhan = []
            goc = s.brain.on_voice_event

            async def spy(ev):
                nhan.append(ev.get("type") if isinstance(ev, dict) else getattr(ev, "type", ""))
                await goc(ev)
            s.brain.on_voice_event = spy
            await p.send({"type": "session_stop", "by": "button"})
            await p.until_type("session_stop")
            await s._on_voice_event({"type": "user.speech_start", "utt_id": "u9"})
            await s._on_voice_event({"type": "voice.cost", "turn_id": 3, "tts_request_id": "tts-9", "engine": "openai",
                                     "vnd": 4.1, "status": "estimated"})
            assert nhan == ["voice.cost"], nhan
    run(t())


def test_moc_tts_first_byte_truoc_khi_giao_byte():
    """T4.87: mốc tts_first_byte lấy TRƯỚC khi giao byte cho socket, nên client không thể báo phát (playback_start)
    trước mốc này. Trước đây lấy sau `await send_bytes` → dưới tải, playback_start < tts_first_byte."""
    from server.app.session import Conn

    async def t():
        vao_socket = []
        entered = asyncio.Event()

        class WsGia:
            async def send_bytes(self, pkt):
                entered.set()
                vao_socket.append(P.now_ms())        # lúc byte tới socket: client có thể đọc từ đây
                await asyncio.sleep(0.02)            # task ghi bị chậm lại (máy bận)

            async def send_text(self, s):
                pass

        moc = []
        c = Conn(WsGia(), on_tts_sent=lambda turn, t_ms: moc.append((turn, t_ms)))
        c.send_tts(3, 0, 24000, b"\x00\x00" * 480)
        await asyncio.wait_for(entered.wait(), WAIT_S)
        c.q.put_nowait(None)
        await asyncio.wait_for(c.writer, WAIT_S)
        assert moc and moc[0][0] == 3 and moc[0][1] <= vao_socket[0]
    asyncio.run(t())
