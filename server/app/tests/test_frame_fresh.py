"""T5.76: log từng lượt ghi lượt dùng khung mới (FRAME_IN) hay khung cũ được frame_unchanged xác nhận. Không mở cổng."""
import asyncio
import json

from server.app import protocol as P
from server.app.fakes import fake_factories
from server.app.session import AppSession
from server.app.turn_log import TurnLog
from .waits import WAIT_S, Messages


class ConnGia:
    def __init__(self):
        self.gui = Messages()

    def send_json(self, m):
        self.gui.append(m)


def _phien(tmp_path):
    vf, bf = fake_factories()
    s = AppSession("s_t576", vf, bf)
    s.conn = ConnGia()
    s.controls["vision"] = "on"
    s.turn_log = TurnLog(tmp_path / "logs")
    return s


async def _xin_khung(s, tra_loi, reason="user_spoke"):
    """Xin khung (như brain hoặc lúc speech_start); trang trả lời bằng tra_loi(rid)."""
    before = len(s.conn.gui)
    t = asyncio.create_task(s.request_frame(reason, timeout=WAIT_S))
    await s.conn.gui.until(lambda: any(m.get("type") == "frame_request" for m in s.conn.gui[before:]))
    rid = [m for m in s.conn.gui if m.get("type") == "frame_request"][-1]["id"]
    tra_loi(rid)
    return await t


def _khung(seq, rid, chup_truoc_ms=0.0):
    return P.FrameIn(seq=seq, t_ms=P.now_ms() - chup_truoc_ms, width=16, height=9, diff_bp=0, reason=1, req_id=rid,
                     jpeg=b"\xff\xd8x")


def _dong(tmp_path):
    f = next((tmp_path / "logs").glob("turns-*.jsonl"))
    return {d["turn"]: d["turn_timing"] for d in map(json.loads, f.read_text().splitlines()) if d["type"] == "assistant_done"}


def test_khung_moi_khung_cu_va_tuoi_tinh_tu_luc_chup(tmp_path, monkeypatch):
    # Tuổi khung là dữ liệu đầu vào; không để scheduler quyết định ngưỡng250/300ms.
    clock = [1_800_000_000_000.0]
    monkeypatch.setattr(P, "now_ms", lambda: clock[0])
    s = _phien(tmp_path)

    async def t():
        s.next_turn()                                             # lượt 1 (speech_start)
        await _xin_khung(s, lambda rid: s.on_frame(_khung(1, rid, chup_truoc_ms=250)))   # mã hoá + tải lên 250 ms
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": True})
        clock[0] += 50.0
        s.next_turn()                                             # lượt 2: màn hình không đổi
        await _xin_khung(s, lambda rid: s.on_frame_unchanged({"id": rid, "frame_seq": 1}))
        await s.send({"type": "assistant_done", "turn": 2, "with_frame": True})
    asyncio.run(t())
    d = _dong(tmp_path)
    assert d[1]["frame_fresh"] is True and 250 <= d[1]["frame_age_ms"] < 300     # tính từ lúc chụp, không phải lúc nhận
    assert d[2]["frame_fresh"] is False and d[2]["frame_age_ms"] >= 300


def test_im_lang_chot_bang_ban_soan_promote_van_co_khung(tmp_path):
    """Lượt chốt bằng im lặng, bản soạn được promote: không có lần xin nào sau turn_final, vẫn lấy lần xin của bản soạn."""
    s = _phien(tmp_path)

    async def t():
        s.next_turn()
        await _xin_khung(s, lambda rid: s.on_frame(_khung(1, rid)))                 # speech_start
        await _xin_khung(s, lambda rid: s.on_frame_unchanged({"id": rid, "frame_seq": 1}))   # bản soạn L-26
        s._mark(1, "turn_final_ms", P.now_ms())                                       # chốt sau, không xin thêm
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": True})
    asyncio.run(t())
    assert _dong(tmp_path)[1]["frame_fresh"] is False


def test_noi_chen_truoc_assistant_done_khong_lay_khung_luot_sau(tmp_path):
    s = _phien(tmp_path)

    async def t():
        s.next_turn()                                                                 # lượt 1
        await _xin_khung(s, lambda rid: s.on_frame(_khung(1, rid)))
        await _xin_khung(s, lambda rid: s.on_frame_unchanged({"id": rid, "frame_seq": 1}))   # bản final: không đổi
        s.next_turn()                                                                 # nói chen: speech_start lượt 2
        await _xin_khung(s, lambda rid: s.on_frame(_khung(2, rid)))                 # khung mới cho lượt 2
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": True, "interrupted": True})
        await s.send({"type": "assistant_done", "turn": 2, "with_frame": True})
    asyncio.run(t())
    d = _dong(tmp_path)
    assert (d[1]["frame_fresh"], d[2]["frame_fresh"]) == (False, True)


def test_chi_tinh_user_spoke_va_turn_ro_rang(tmp_path):
    s = _phien(tmp_path)

    async def t():
        s.next_turn()
        await _xin_khung(s, lambda rid: s.on_frame(_khung(1, rid)), reason="observe")   # quan sát: không tính
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": True})
        # brain truyền turn rõ ràng
        tk = asyncio.create_task(s.request_frame("user_spoke", timeout=WAIT_S, turn=7))
        await asyncio.sleep(0)
        rid = [m for m in s.conn.gui if m.get("type") == "frame_request"][-1]["id"]
        s.on_frame(_khung(2, rid))
        await tk
        await s.send({"type": "assistant_done", "turn": 7, "with_frame": True})
    asyncio.run(t())
    d = _dong(tmp_path)
    assert (d[1]["frame_fresh"], d[1]["frame_age_ms"]) == (None, None)
    assert d[7]["frame_fresh"] is True


def test_lan_xin_cuoi_het_gio_thi_null(tmp_path):
    """Lần xin lúc speech_start có khung, lần xin của bản final hết giờ (brain không có ảnh): không lấy khung lúc đầu."""
    s = _phien(tmp_path)

    async def t():
        s.next_turn()
        await _xin_khung(s, lambda rid: s.on_frame(_khung(1, rid)))
        assert await s.request_frame("user_spoke", timeout=0.05) is None        # trang không trả lời
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": False})
    asyncio.run(t())
    assert (_dong(tmp_path)[1]["frame_fresh"], _dong(tmp_path)[1]["frame_age_ms"]) == (None, None)
