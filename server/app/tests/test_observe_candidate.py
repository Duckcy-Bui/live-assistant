"""T5.86 phần app (brain.md mục 8, websocket.md 4.14): Frame.observe mang candidate_ref + candidate_change_bp +
candidate_tile_max_bp; sai dạng → cả ba None, giữ metadata khác; frame_meta req_id 0 đi trước khung tự gửi. Không cổng."""
from server.app.tests.waits import WAIT_S
import asyncio

from server.app import protocol as P
from server.app.fakes import fake_factories
from server.app.session import AppSession, _obs_meta

BO_BA = {"source_epoch": 1, "baseline_id": 2, "revision": 3}
SO_DO = {"change_bp": 10, "tile_max_bp": 20, "stable_ms": 3000, "visual_idle_ms": 500, "visible": True}
REF = {"seq": 7, **BO_BA}
CAND = {"candidate_ref": REF, "candidate_change_bp": 1, "candidate_tile_max_bp": 100}


def test_obs_meta_ba_truong_moi_hop_le_va_sai_dang():
    m = _obs_meta({**BO_BA, **SO_DO, "frame_seq": 9, **CAND})
    assert (m["candidate_ref"], m["candidate_change_bp"], m["candidate_tile_max_bp"]) == (REF, 1, 100)
    assert m["change_bp"] == 10                                        # metadata cũ giữ nguyên
    rong = {"candidate_ref": None, "candidate_change_bp": None, "candidate_tile_max_bp": None}
    for sai in ({"candidate_ref": {**REF, "x": 1}}, {"candidate_ref": {k: v for k, v in REF.items() if k != "seq"}},
                {"candidate_ref": {**REF, "seq": -1}}, {"candidate_ref": {**REF, "seq": True}},
                {"candidate_change_bp": 10001}, {"candidate_tile_max_bp": True}, {"candidate_change_bp": 1.5},
                {"candidate_ref": None}):
        m = _obs_meta({**BO_BA, **SO_DO, "frame_seq": 9, **CAND, **sai})
        assert {k: m[k] for k in rong} == rong, sai
        assert m["change_bp"] == 10 and m["frame_seq"] == 9
    # thiếu hẳn ba trường (trang cũ / chưa có neo) → null
    m = _obs_meta({**BO_BA, **SO_DO, "frame_seq": 9})
    assert {k: m[k] for k in rong} == rong


class ConnGia:
    def send_json(self, m):
        pass


def _phien():
    vf, bf = fake_factories()
    s = AppSession("s_t586", vf, bf)
    s.conn = ConnGia()
    s.controls["vision"] = "on"
    return s


def _khung(seq, rid=0):
    return P.FrameIn(seq=seq, t_ms=P.now_ms(), width=16, height=9, diff_bp=0, reason=2, req_id=rid, jpeg=b"\xff\xd8x")


def test_frame_meta_req_id_0_gan_vao_khung_tu_gui_dung_seq():
    s = _phien()
    s.on_frame_meta({"type": "frame_meta", "req_id": 0, "frame_seq": 5, **BO_BA, **SO_DO, **CAND})
    s.on_frame(_khung(5))
    assert s._frame.observe["candidate_ref"] == REF and s._frame.observe["frame_seq"] == 5
    # lệch seq → None; và chỗ chờ đã bị xoá bởi FRAME_IN đó
    s.on_frame_meta({"type": "frame_meta", "req_id": 0, "frame_seq": 6, **BO_BA, **SO_DO, **CAND})
    s.on_frame(_khung(7))
    assert s._frame.observe is None
    s.on_frame(_khung(6))
    assert s._frame.observe is None                                  # meta seq 6 đã bị FRAME_IN seq 7 xoá


def test_bat_ky_frame_in_nao_cung_xoa_cho_cho_va_doi_ket_noi_cung_xoa():
    s = _phien()

    async def t():
        s.on_frame_meta({"type": "frame_meta", "req_id": 0, "frame_seq": 5, **BO_BA, **SO_DO})
        tk = asyncio.create_task(s.request_frame("observe", timeout=WAIT_S, **BO_BA))
        await asyncio.sleep(0)
        rid = max(s._pending)
        s.on_frame(_khung(5, rid))                                   # FRAME_IN trả lời request (req_id ≠ 0) cũng xoá
        await tk
        assert s._meta_tu_gui is None
        s.on_frame_meta({"type": "frame_meta", "req_id": 0, "frame_seq": 8, **BO_BA, **SO_DO})
        await s.detach(s.conn)
        assert s._meta_tu_gui is None
    asyncio.run(t())


def test_khung_bi_bo_vi_tam_dung_nhin_hoac_phien_dung_van_xoa_cho_cho():
    """QA P3 trên 7b3c966: meta seq 7 → tạm dừng nhìn → FRAME seq 7 bị bỏ nhưng chỗ chờ phải đã bị tiêu thụ."""
    s = _phien()
    s.on_frame_meta({"type": "frame_meta", "req_id": 0, "frame_seq": 7, **BO_BA, **SO_DO, **CAND})
    s.controls["vision"] = "paused"
    s.on_frame(_khung(7))
    assert s._meta_tu_gui is None and s.stats.frames_dropped_vision == 1
    s.controls["vision"] = "on"
    s.on_frame(_khung(7))
    assert s._frame.observe is None                                  # meta cũ không gắn vào khung sau
    # phiên dừng: tương tự
    s.on_frame_meta({"type": "frame_meta", "req_id": 0, "frame_seq": 8, **BO_BA, **SO_DO, **CAND})
    s.active = False
    s.on_frame(_khung(8))
    assert s._meta_tu_gui is None
    s.active = True
    s.on_frame(_khung(8))
    assert s._frame.observe is None


def test_frame_unchanged_mang_ba_truong():
    s = _phien()

    async def t():
        s.on_frame(_khung(4))
        tk = asyncio.create_task(s.request_frame("observe", timeout=WAIT_S, **BO_BA))
        await asyncio.sleep(0)
        rid = max(s._pending)
        s.on_frame_unchanged({"id": rid, "frame_seq": 4, **BO_BA, **SO_DO, "frame_seq_meta": 4, **CAND})
        return await tk
    f = asyncio.run(t())
    assert f.observe["candidate_ref"] == REF and f.observe["candidate_change_bp"] == 1


def test_qua_ws_that_ba_truong_toi_brain_va_khung_tu_gui():
    """Ca qua app thật (máy chủ 127.0.0.1 cổng tạm, FakeBrain): candidate → frame_request observe → trang lập neo vào
    khung trả lời (0/0); ba trường tới Frame.observe; khung tự gửi có frame_meta req_id 0 đúng seq mang mức đổi so neo;
    sai dạng → ba trường None, metadata khác giữ."""
    from .conftest import page, run_server
    from .test_observe import brain_of
    from .test_ws import run

    async def t(port, app):
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)                                                  # seq 0
            await p.send({"type": "observe_set", "enabled": True})
            await p.until_type("observe_config")
            s = next(iter(app.state.hub.sessions.values()))
            await p.send({"type": "observe_candidate", **BO_BA, **SO_DO, "frame_seq": 0, "t_ms": P.now_ms()})
            fr = await p.until_type("frame_request")
            neo = {"seq": 1, **BO_BA}
            await p.send({"type": "frame_meta", "req_id": fr["id"], "frame_seq": 1, **BO_BA, **SO_DO,
                          "candidate_ref": neo, "candidate_change_bp": 0, "candidate_tile_max_bp": 0})
            await p.frame(reason=5, req_id=fr["id"])                                 # seq 1 = neo
            await p.until_type("observe_reset")
            f1 = next(x["observe"] for x in brain_of(app).obs_log if x["event"] == "frame")
            assert (f1["candidate_ref"], f1["candidate_change_bp"], f1["candidate_tile_max_bp"]) == (neo, 0, 0)
            assert f1["frame_seq"] == 1 and f1["change_bp"] == 10
            # khung tự gửi (chỉ con trỏ đổi): frame_meta req_id 0 ngay trước, đúng seq → Frame.observe có mức đổi so neo
            await p.send({"type": "frame_meta", "req_id": 0, "frame_seq": 2, **BO_BA, **SO_DO,
                          "candidate_ref": neo, "candidate_change_bp": 40, "candidate_tile_max_bp": 900})
            await p.frame(reason=2)                                                  # seq 2
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            o = s.latest_frame().observe
            assert o["candidate_ref"] == neo and (o["candidate_change_bp"], o["candidate_tile_max_bp"]) == (40, 900)
            # meta req_id 0 lệch seq → khung tự gửi không có observe
            await p.send({"type": "frame_meta", "req_id": 0, "frame_seq": 9, **BO_BA, **SO_DO,
                          "candidate_ref": neo, "candidate_change_bp": 40, "candidate_tile_max_bp": 900})
            await p.frame(reason=2)                                                  # seq 3
            await p.send({"type": "ping", "t_ms": 2})
            await p.until_type("pong")
            assert s.latest_frame().seq == 3 and s.latest_frame().observe is None
            # sai dạng qua ws: ba trường None, metadata khác giữ
            b2 = {**BO_BA, "baseline_id": 5}
            await p.send({"type": "observe_candidate", **b2, **SO_DO, "frame_seq": 3, "t_ms": P.now_ms()})
            fr = await p.until_type("frame_request")
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 3, **b2, **SO_DO,
                          "candidate_ref": {"seq": True, **b2}, "candidate_change_bp": 0, "candidate_tile_max_bp": 0})
            await p.until_type("observe_reset")
            f2 = [x["observe"] for x in brain_of(app).obs_log if x["event"] == "frame"][-1]
            assert f2["baseline_id"] == 5 and f2["change_bp"] == 10
            assert (f2["candidate_ref"], f2["candidate_change_bp"], f2["candidate_tile_max_bp"]) == (None, None, None)
    with run_server(observe=True) as (port, app):
        run(t(port, app))
