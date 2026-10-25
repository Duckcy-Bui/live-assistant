"""T5.6: hợp đồng tự quan sát (websocket.md 4.14) qua /ws, với FakeBrain quan sát tối thiểu. Offline, 0đ."""
import asyncio
from .waits import wait_until

from server.app import protocol as P

from .conftest import JPEG, page, run_server
from .test_ws import run

BO_BA = {"source_epoch": 2, "baseline_id": 4, "revision": 1}
SO_DO = {"change_bp": 1200, "tile_max_bp": 3000, "stable_ms": 2100, "visual_idle_ms": 2100, "visible": True}


def brain_of(app):
    return next(iter(app.state.hub.sessions.values())).brain


def test_welcome_va_observe_set():
    async def t(port):
        async with page(port) as p:
            w = await p.hello()
            assert w["observe"]["available"] is True and w["observe"]["enabled"] is False
            assert w["observe"]["change_bp_min"] == 800 and w["observe"]["grid"] == 4
            await p.send({"type": "observe_set", "enabled": True, "by": "page"})
            c = await p.until_type("observe_config")
            assert c["enabled"] is True and c["available"] is True
            await p.send({"type": "observe_set", "enabled": "có"})
            assert (await p.until_type("notice"))["code"] == "bad_packet"
            # đổi hồ sơ thì tắt
            await p.send({"type": "profile_set", "id": "code"})
            assert (await p.until_type("observe_config"))["enabled"] is False
    with run_server(observe=True) as (port, _):
        run(t(port))


def test_cong_chinh_tat_thi_khong_bat_duoc(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            w = await p.hello()
            assert w["observe"]["available"] is False
            await p.send({"type": "observe_set", "enabled": True})
            assert (await p.until_type("observe_config"))["enabled"] is False
    run(t())


def test_candidate_xin_khung_metadata_khop_roi_reset():
    async def t(port, app):
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)                                   # seq 0
            await p.send({"type": "observe_set", "enabled": True})
            await p.until_type("observe_config")
            await p.send({"type": "observe_candidate", **BO_BA, **SO_DO, "tiles_changed": 1, "frame_seq": 0,
                          "t_ms": P.now_ms()})
            fr = await p.until_type("frame_request")
            assert fr["reason"] == "observe" and {k: fr[k] for k in BO_BA} == BO_BA
            # màn hình đã đổi: frame_meta ngay trước FRAME_IN
            await p.send({"type": "frame_meta", "req_id": fr["id"], "frame_seq": 1, **BO_BA, **SO_DO})
            await p.frame(reason=5, req_id=fr["id"])                   # seq 1
            rs = await p.until_type("observe_reset")
            assert {k: rs[k] for k in BO_BA} == BO_BA and rs["reason"] == "handled"   # metadata khớp
            log = brain_of(app).obs_log
            cand = next(x for x in log if x["event"] == "candidate")
            assert cand["t_ms"] is not None and "interaction_age_ms" not in cand
            fr_log = next(x for x in log if x["event"] == "frame")
            assert fr_log["observe"]["frame_seq"] == 1 and fr_log["observe"]["change_bp"] == 1200
    with run_server(observe=True) as (port, app):
        run(t(port, app))


def test_metadata_lech_hoac_unchanged_khong_metadata_thi_none():
    async def t(port, app):
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)                                   # seq 0
            await p.send({"type": "observe_set", "enabled": True})
            await p.until_type("observe_config")
            s = next(iter(app.state.hub.sessions.values()))
            # 1) frame_meta sai frame_seq → Frame.observe None
            await p.send({"type": "observe_candidate", **BO_BA, **SO_DO, "frame_seq": 0, "t_ms": P.now_ms()})
            fr = await p.until_type("frame_request")
            await p.send({"type": "frame_meta", "req_id": fr["id"], "frame_seq": 99, **BO_BA, **SO_DO})
            await p.frame(reason=5, req_id=fr["id"])                   # seq 1
            await p.until_type("observe_reset")
            # 2) unchanged CÓ metadata khớp → có observe
            b2 = {**BO_BA, "baseline_id": 5}
            await p.send({"type": "observe_candidate", **b2, **SO_DO, "frame_seq": 1, "t_ms": P.now_ms()})
            fr = await p.until_type("frame_request")
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 1, **b2, **SO_DO})
            await p.until_type("observe_reset")
            # 3) unchanged KHÔNG metadata → None, không dùng lại metadata cũ của khung cache
            b3 = {**BO_BA, "baseline_id": 6}
            await p.send({"type": "observe_candidate", **b3, **SO_DO, "frame_seq": 1, "t_ms": P.now_ms()})
            fr = await p.until_type("frame_request")
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 1})
            await p.until_type("observe_reset")
            # 4) metadata bộ ba khác request → None
            b4 = {**BO_BA, "baseline_id": 7}
            await p.send({"type": "observe_candidate", **b4, **SO_DO, "frame_seq": 1, "t_ms": P.now_ms()})
            fr = await p.until_type("frame_request")
            await p.send({"type": "frame_unchanged", "id": fr["id"], "frame_seq": 1, **{**b4, "revision": 9}, **SO_DO})
            await p.until_type("observe_reset")
            frames = [x["observe"] for x in brain_of(app).obs_log if x["event"] == "frame"]
            assert frames[0] is None
            assert frames[1] is not None and frames[1]["baseline_id"] == 5
            assert frames[2] is None and s.latest_frame().observe is None
            assert frames[3] is None
    with run_server(observe=True) as (port, app):
        run(t(port, app))


def test_invalidate_huy_ca_dang_cho_khung():
    async def t(port, app):
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)
            await p.send({"type": "observe_set", "enabled": True})
            await p.until_type("observe_config")
            await p.send({"type": "observe_candidate", **BO_BA, **SO_DO, "frame_seq": 0, "t_ms": P.now_ms()})
            await p.until_type("frame_request")
            await p.send({"type": "observe_invalidate", **{**BO_BA, "revision": 2}, "reason": "changed",
                          "t_ms": P.now_ms()})
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
            await wait_until(lambda: any(x["event"] == "cancelled" for x in brain_of(app).obs_log),
                             why="observe chưa xác nhận hủy")
            log = brain_of(app).obs_log
            assert any(x["event"] == "invalidate" and x["revision"] == 2 for x in log)
            assert any(x["event"] == "cancelled" for x in log)
            assert "observe_reset" not in p.types()
            # thiếu bộ ba → bad_packet
            await p.send({"type": "observe_candidate", "change_bp": 900})
            assert (await p.until_type("notice"))["code"] == "bad_packet"
    with run_server(observe=True) as (port, app):
        run(t(port, app))


def test_ket_noi_lai_thi_enabled_ve_false():
    async def t(port, app):
        async with page(port) as p1:
            w = await p1.hello()
            await p1.send({"type": "observe_set", "enabled": True})
            assert (await p1.until_type("observe_config"))["enabled"] is True
        await wait_until(lambda: all(s.conn is None for s in app.state.hub.sessions.values()), why="chưa detach")
        async with page(port) as p2:
            w2 = await p2.hello(resume={"session_id": w["session_id"]})
            assert w2["resumed"] is True and w2["observe"]["enabled"] is False
    with run_server(observe=True) as (port, app):
        run(t(port, app))
