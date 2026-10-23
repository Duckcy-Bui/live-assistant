"""T5.76: log từng lượt ghi lượt dùng khung mới (FRAME_IN) hay khung cũ được frame_unchanged xác nhận. Không mở cổng."""
import asyncio
import json

from server.app import protocol as P
from server.app.fakes import fake_factories
from server.app.session import AppSession
from server.app.turn_log import TurnLog


class ConnGia:
    def __init__(self):
        self.gui = []

    def send_json(self, m):
        self.gui.append(m)


def _phien(tmp_path):
    vf, bf = fake_factories()
    s = AppSession("s_t576", vf, bf)
    s.conn = ConnGia()
    s.controls["vision"] = "on"
    s.turn_log = TurnLog(tmp_path / "logs")
    return s


async def _xin_khung(s, tra_loi):
    """Brain xin khung user_spoke; trang trả lời bằng tra_loi(rid)."""
    t = asyncio.create_task(s.request_frame("user_spoke", timeout=1.0))
    await asyncio.sleep(0)
    rid = [m for m in s.conn.gui if m.get("type") == "frame_request"][-1]["id"]
    tra_loi(rid)
    return await t


def _khung(seq, rid):
    return P.FrameIn(seq=seq, t_ms=P.now_ms(), width=16, height=9, diff_bp=0, reason=1, req_id=rid, jpeg=b"\xff\xd8x")


def _dong(tmp_path):
    f = next((tmp_path / "logs").glob("turns-*.jsonl"))
    return [json.loads(x) for x in f.read_text().splitlines() if json.loads(x)["type"] == "assistant_done"]


def test_khung_moi_va_khung_xac_nhan_khong_doi(tmp_path):
    s = _phien(tmp_path)

    async def t():
        # lượt 1: trang gửi khung mới
        s._mark(1, "turn_final_ms", P.now_ms())
        assert (await _xin_khung(s, lambda rid: s.on_frame(_khung(1, rid)))) is not None
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": True})
        await asyncio.sleep(0.05)
        # lượt 2: màn hình không đổi → frame_unchanged xác nhận khung cũ (seq 1)
        s._mark(2, "turn_final_ms", P.now_ms())
        assert (await _xin_khung(s, lambda rid: s.on_frame_unchanged({"id": rid, "frame_seq": 1}))) is not None
        await s.send({"type": "assistant_done", "turn": 2, "with_frame": True})
        # lượt 3: gõ chữ, không có turn_final_ms → không suy
        await s.send({"type": "assistant_done", "turn": 3, "with_frame": False})
    asyncio.run(t())
    d1, d2, d3 = _dong(tmp_path)
    assert d1["turn_timing"]["frame_fresh"] is True and d1["turn_timing"]["frame_age_ms"] < 20
    assert d2["turn_timing"]["frame_fresh"] is False and d2["turn_timing"]["frame_age_ms"] >= 40
    assert d3["turn_timing"] is None or d3["turn_timing"].get("frame_fresh") is None


def test_chi_tinh_tra_loi_user_spoke_sau_turn_final(tmp_path):
    s = _phien(tmp_path)

    async def t():
        # trả lời lúc bắt đầu nói (trước turn_final) và lần quan sát (reason khác) không được dùng cho lượt
        await _xin_khung(s, lambda rid: s.on_frame(_khung(1, rid)))
        s._mark(1, "turn_final_ms", P.now_ms() + 1)
        tk = asyncio.create_task(s.request_frame("observe", timeout=1.0))
        await asyncio.sleep(0)
        rid = [m for m in s.conn.gui if m.get("type") == "frame_request"][-1]["id"]
        s.on_frame(_khung(2, rid))
        await tk
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": True})
    asyncio.run(t())
    (d,) = _dong(tmp_path)
    assert (d["turn_timing"]["frame_fresh"], d["turn_timing"]["frame_age_ms"]) == (None, None)
