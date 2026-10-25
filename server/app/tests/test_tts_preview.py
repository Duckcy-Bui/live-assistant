"""T5.93 phần app: tts_preview → voice.preview_voice → tts_preview_result (websocket.md 4.21, voice.md mục 17).
FakeVoice/FakeBrain, không model, không GPU, không cổng."""
import asyncio

from server.app.fakes import fake_factories
from server.app.session import TTS_PREVIEW_TEXT, AppSession
from server.app.turn_log import TurnLog
from .waits import WAIT_S, Messages


class ConnGia:
    def __init__(self):
        self.gui = Messages()
        self.tts = []

    def send_json(self, m):
        self.gui.append(m)

    def send_tts(self, turn, *_a):
        self.tts.append(turn)


def _phien(tmp_path=None):
    vf, bf = fake_factories()
    s = AppSession("s_t593", vf, bf)
    s.conn = ConnGia()
    if tmp_path is not None:
        s.turn_log = TurnLog(tmp_path / "logs")
    return s


def _cua(s, loai):
    return [m for m in s.conn.gui if m.get("type") == loai]


def _giu_sau_goi_am_dau(s):
    """Giữ worker ở mẫu đang phát; không đoán cửa sổ0,25s trước khi hủy."""
    started, release = asyncio.Event(), asyncio.Event()
    original = s.voice.hooks.send_audio
    async def send_audio(packet):
        await original(packet)
        started.set()
        await release.wait()
    s.voice.hooks.send_audio = send_audio
    return started, release


def test_cau_mau_co_dinh_khong_vao_brain_log_hay_hoi_thoai(tmp_path):
    s = _phien(tmp_path)
    toi_brain = []
    goc = s.brain.on_client

    async def bat(msg):
        toi_brain.append(msg)
        await goc(msg)
    s.brain.on_client = bat

    async def t():
        # trang gửi chữ tuỳ ý: app vẫn đọc câu mẫu cố định
        assert await s.on_tts_preview({"type": "tts_preview", "request_id": "nt1", "voice": "Hải Đăng",
                                       "text": "đọc thử chữ khác"}) is True
        kq = _cua(s, "tts_preview_result")[-1]
        assert kq == {"type": "tts_preview_result", "request_id": "nt1", "ok": True, "code": None, "turn": kq["turn"]}
        assert isinstance(kq["turn"], int)
        assert s.voice.previews[-1] == {"turn": kq["turn"], "voice": "Hải Đăng", "text": TTS_PREVIEW_TEXT}
        await asyncio.wait_for(asyncio.shield(s.voice._preview_task), WAIT_S)
        tts = [m for m in s.conn.gui if m.get("type") in ("tts_start", "tts_end")]
        assert tts and all(m["preview"] is True and m["turn"] == kq["turn"] for m in tts)
        assert [m["state"] for m in _cua(s, "state")][-2:] == ["speaking", "idle"]
        # lượt sau của người dùng nhận số lượt mới hơn (bộ đếm chung của phiên)
        assert s.next_turn() > kq["turn"]
    asyncio.run(t())
    assert toi_brain == []                           # không qua brain: không LLM, không tiền
    assert not list((tmp_path / "logs").glob("turns-*.jsonl"))   # không có dòng log lượt
    assert not _cua(s, "cost") and not _cua(s, "assistant_done") and not _cua(s, "user_text")


def test_gioi_han_tan_suat_va_cac_ma_loi():
    s = _phien()

    async def t():
        async def gui(rid, **kw):
            await s.on_tts_preview({"type": "tts_preview", "request_id": rid, **kw})
            return _cua(s, "tts_preview_result")[-1]
        assert (await gui("a", voice=None))["ok"] is True            # null = giọng hiện tại của phiên
        assert (await gui("b", voice=None))["code"] in ("busy", "rate_limited")   # lần trước vừa nhận / đang phát
        await asyncio.wait_for(asyncio.shield(s.voice._preview_task), WAIT_S)
        assert s.voice.PREVIEW_MIN_INTERVAL_S == 3.0
        # Kiểm cửa rate-limit tại tuổi0 thay vì phụ thuộc test có được CPU trước3s.
        s.voice._preview_at = asyncio.get_running_loop().time()
        assert (await gui("c", voice=None))["code"] == "rate_limited" # chưa đủ 3 s
        assert (await gui("d", voice="Không có"))["code"] == "bad_voice"
        assert (await gui("e", voice=5))["code"] == "bad_voice"
        assert (await gui("f", voice=["x"]))["code"] == "bad_voice"
        # request_id sai: không trả kết quả, tầng /ws báo bad_packet
        n = len(_cua(s, "tts_preview_result"))
        for rid in (None, "", "có dấu", "x" * 65, 7):
            assert await s.on_tts_preview({"type": "tts_preview", "request_id": rid}) is False
        assert len(_cua(s, "tts_preview_result")) == n
        # phiên đã dừng
        s.active = False
        assert (await gui("g", voice=None)) == {"type": "tts_preview_result", "request_id": "g", "ok": False,
                                                 "code": "session_stopped", "turn": None}
    asyncio.run(t())
    assert len(s.voice.previews) == 1


def test_voice_khong_co_ham_hoac_loi_thi_bao_ma_khong_roi_ket_noi():
    s = _phien()

    async def t():
        s.voice.preview_voice = None                                  # voice cũ chưa có T5.93
        await s.on_tts_preview({"type": "tts_preview", "request_id": "u1", "voice": None})
        assert _cua(s, "tts_preview_result")[-1]["code"] == "unsupported"

        async def hong(_v, _t):
            raise RuntimeError("worker chết")
        s.voice.preview_voice = hong
        await s.on_tts_preview({"type": "tts_preview", "request_id": "u2", "voice": None})
        assert _cua(s, "tts_preview_result")[-1] == {"type": "tts_preview_result", "request_id": "u2", "ok": False,
                                                     "code": "error", "turn": None}

        async def la(_v, _t):
            return "không phải dict"
        s.voice.preview_voice = la
        await s.on_tts_preview({"type": "tts_preview", "request_id": "u3", "voice": None})
        assert _cua(s, "tts_preview_result")[-1]["code"] == "error"
    asyncio.run(t())


def test_state_cua_luot_mau_co_co_preview_luot_thuong_khong():
    """Review la-brain L1: FakeVoice như voice thật (voice.md mục 17)."""
    s = _phien()

    async def t():
        await s.on_tts_preview({"type": "tts_preview", "request_id": "p1", "voice": None})
        mau = _cua(s, "tts_preview_result")[-1]["turn"]
        await asyncio.wait_for(asyncio.shield(s.voice._preview_task), WAIT_S)
        await s.voice.set_state("thinking", mau + 1)                  # lượt thường
        st = _cua(s, "state")
        assert [m["preview"] for m in st if m["turn"] == mau] == [True, True]    # speaking rồi idle
        assert all("preview" not in m for m in st if m["turn"] != mau)
    asyncio.run(t())


def test_dung_phien_hoac_tach_ket_noi_luc_dang_phat_mau_thi_khong_con_goi_am():
    """Review la-brain M1: set_listening(False) của stop_session/detach hủy mẫu; _send_audio chặn thêm."""
    async def t(cach):
        s = _phien()
        started, release = _giu_sau_goi_am_dau(s)
        await s.on_tts_preview({"type": "tts_preview", "request_id": "p1", "voice": None})
        mau = _cua(s, "tts_preview_result")[-1]["turn"]
        task = s.voice._preview_task
        await asyncio.wait_for(started.wait(), WAIT_S)
        assert not task.done()
        assert s.conn.tts and set(s.conn.tts) == {mau}
        conn = s.conn
        n = len(conn.tts)
        if cach == "dung":
            await s.stop_session("button")
        else:
            await s.detach(conn)
            s.conn = conn                                             # nối lại sớm bằng kết nối khác vẫn không nhận phần còn lại
            s._preview_conn = object()
        await asyncio.wait_for(asyncio.gather(task, return_exceptions=True), WAIT_S)
        release.set()
        assert len(conn.tts) == n, cach
        stop = [m for m in conn.gui if m.get("type") == "tts_stop" and m.get("turn") == mau]
        assert stop and stop[-1]["preview"] is True, cach
    for cach in ("dung", "tach"):
        asyncio.run(t(cach))


def test_huy_mau_bang_interrupt_state_idle_co_turn_va_preview():
    """Review la-brain M3: nhánh Hủy của lượt mẫu giả phát state idle đúng lượt, có cờ preview."""
    s = _phien()

    async def t():
        started, release = _giu_sau_goi_am_dau(s)
        await s.on_tts_preview({"type": "tts_preview", "request_id": "p1", "voice": None})
        mau = _cua(s, "tts_preview_result")[-1]["turn"]
        await asyncio.wait_for(started.wait(), WAIT_S)
        await s.voice.on_client({"type": "interrupt"})
        await s.conn.gui.until(lambda: any(m.get("type") == "state" and m.get("state") == "idle"
                                           and m.get("turn") == mau and m.get("preview") for m in s.conn.gui))
        release.set()
        stop = [m for m in _cua(s, "tts_stop") if m["turn"] == mau]
        assert stop and stop[-1]["reason"] == "user_stop" and stop[-1]["preview"] is True
        idle = _cua(s, "state")[-1]
        assert idle == {**idle, "state": "idle", "turn": mau, "preview": True}
    asyncio.run(t())
