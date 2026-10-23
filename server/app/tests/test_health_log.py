"""T5.56: sự kiện sức khoẻ health-<ngày>.jsonl và script tổng hợp. App thật với FakeBrain/FakeVoice qua TestClient
(ASGI trong tiến trình, không mở cổng), lệnh giữ máy thức giả, không GPU/API."""
import json
import stat
import sys
from datetime import datetime

from starlette.testclient import TestClient

from server.app import health_report
from server.app.fakes import fake_factories
from server.app.health_log import EVENTS, boot_id
from server.app.ws import AppConfig, create_app

GIA = [sys.executable, "-c", "import time; time.sleep(600)"]
PORT = 8799          # chỉ để dựng Origin hợp lệ; TestClient không mở cổng


def _app(tmp_path):
    cfg = AppConfig(port=PORT, health_log_dir=tmp_path / "logs", inhibit_cmd=GIA, inhibit_mode="suspend",
                    inhibit_cmd_for=lambda _m: list(GIA), hello_timeout_s=2.0, idle_timeout_s=10.0)
    vf, bf = fake_factories(speed=20.0, think_s=0.01)
    return create_app(cfg, vf, bf)


def _cho(ws, kieu, **match):
    for _ in range(200):
        m = ws.receive_json()
        if m.get("type") == kieu and all(m.get(k) == v for k, v in match.items()):
            return m
    raise AssertionError(f"không thấy {kieu}")


def _hello(ws, **kw):
    ws.send_json({"type": "hello", "proto": 1, "client": "test", "session": "stopped",
                  "controls": {"vision": "off", "listen": "on"}, **kw})
    return _cho(ws, "welcome")


def _su_kien(tmp_path):
    f = next((tmp_path / "logs").glob("health-*.jsonl"))
    return f, [json.loads(x) for x in f.read_text().splitlines()]


def test_mot_ngay_dung_that_ghi_du_su_kien_va_tong_hop(tmp_path):
    app = _app(tmp_path)
    h = {"origin": f"http://127.0.0.1:{PORT}"}
    with TestClient(app) as c:
        with c.websocket_connect("/ws", headers=h) as ws:
            sid = _hello(ws)["session_id"]
            ws.send_json({"type": "session_start", "by": "button", "controls": {"vision": "off", "listen": "on"}})
            _cho(ws, "session_start")
            for cau in ("giả lập gần trần", "giả lập hết tiền", "giả lập hết tiền"):     # budget_100 chỉ ghi một lần
                ws.send_json({"type": "text_in", "text": cau})
                _cho(ws, "state", state="budget_paused") if cau.endswith("tiền") else _cho(ws, "notice", code="budget_80")
            # lỗi không bắt được ở tầng app: chỉ ghi loại lỗi
            s = app.state.hub.sessions[sid]
            s.on_frame_meta = lambda _m: (_ for _ in ()).throw(KeyError("nội dung không được ghi"))
            ws.send_json({"type": "frame_meta", "id": 1})
            _cho(ws, "notice", code="server_error")
            ws.send_json({"type": "session_stop", "by": "button"})
            _cho(ws, "session_stop")
        # nối lại phiên cũ (đã dừng), rồi một trang xin nối lại phiên không còn
        with c.websocket_connect("/ws", headers=h) as ws:
            assert _hello(ws, resume={"session_id": sid})["resumed"] is True
        with c.websocket_connect("/ws", headers=h) as ws:
            assert _hello(ws, resume={"session_id": "s_khong_con"})["resumed"] is False
    f, ds = _su_kien(tmp_path)
    assert stat.S_IMODE(f.stat().st_mode) == 0o600
    ten = [d["event"] for d in ds]
    assert set(ten) <= set(EVENTS)
    assert ten[0] == "server_start" and ten[-1] == "server_stop"
    assert ten.count("budget_100") == 1 and ten.count("budget_80") == 1
    for ev in ("ws_connect", "session_start", "inhibit_on", "app_error", "session_stop", "inhibit_off", "ws_disconnect",
               "ws_reconnect"):
        assert ev in ten, ev
    by = {d["event"]: d for d in ds}
    assert by["server_start"]["pid"] > 0 and "commit" in by["server_start"]
    assert by["session_start"]["session_id"] == sid and by["session_start"]["by"] == "button"
    assert isinstance(by["session_stop"]["active_s"], float) and by["session_stop"]["by"] == "button"
    assert by["app_error"] == {**by["app_error"], "where": "message", "error": "KeyError"}
    assert "nội dung" not in f.read_text()                       # không ghi nội dung lỗi
    assert by["inhibit_on"]["mode"] == "suspend"
    het_han = [d for d in ds if d["event"] == "ws_connect" and d.get("reason") == "resume_expired"]
    assert len(het_han) == 1
    assert all(d["reason"] == "client" for d in ds if d["event"] == "ws_disconnect")

    r = health_report.report_day(tmp_path / "logs", f.stem.removeprefix("health-"))
    assert (r["server_starts"], r["server_stops"], r["unclean_restarts"], r["still_running"]) == (1, 1, 0, 0)
    assert (r["ws_connects"], r["ws_reconnects"], r["sessions"], r["bad_lines"]) == (2, 1, 1, 0)
    assert r["errors"] == {"message:KeyError": 1} and r["disconnect_reasons"]["client"] == 3
    assert [b["event"] for b in r["budget"]] == ["budget_80", "budget_100"]
    assert "khởi động lại không sạch 0" in health_report.text(r)


# ---------- T5.61: tổng hợp bằng fixture (không cổng) ----------

def _ms(ngay_gio: str) -> float:
    """Giờ địa phương 'YYYY-MM-DD HH:MM:SS' → epoch ms (cùng quy ước với tên file theo ngày giờ máy)."""
    return datetime.strptime(ngay_gio, "%Y-%m-%d %H:%M:%S").timestamp() * 1000


def _ev(e, gio, run, **k):
    return {"v": 1, "event": e, "at_ms": _ms(gio), "pid": k.pop("pid", 100), "run_id": run, **k}


def _ghi(folder, ds):
    """Ghi fixture vào đúng file theo ngày của at_ms, như HealthLog."""
    for d in ds:
        f = folder / f"health-{datetime.fromtimestamp(d['at_ms'] / 1000):%Y-%m-%d}.jsonl"
        with f.open("a") as h:
            h.write(json.dumps(d) + "\n")


def _nhip(run, tu, den, buoc_s=60, **k):
    t, ra = _ms(tu), []
    while t <= _ms(den):
        ra.append({"v": 1, "event": "heartbeat", "at_ms": t, "pid": 100, "run_id": run, **k})
        t += buoc_s * 1000
    return ra


def test_tien_trinh_chet_va_may_khoi_dong_lai_phan_biet_bang_boot_id(tmp_path):
    ds = [_ev("server_start", "2026-10-24 08:00:00", "r1", boot_id="b1", heartbeat_s=60, commit="aaa"),
          *_nhip("r1", "2026-10-24 08:01:00", "2026-10-24 09:00:00"),
          # r1 chết không ghi server_stop; launcher bật lại cùng lần khởi động máy → crash
          _ev("server_start", "2026-10-24 09:00:40", "r2", boot_id="b1", heartbeat_s=60, commit="aaa"),
          *_nhip("r2", "2026-10-24 09:01:40", "2026-10-24 10:00:40"),
          # máy mất điện; khởi động lại máy → boot_id mới → reboot
          _ev("server_start", "2026-10-24 10:30:00", "r3", boot_id="b2", heartbeat_s=60, commit="bbb"),
          _ev("server_stop", "2026-10-24 11:00:00", "r3", uptime_s=1800.0)]
    _ghi(tmp_path, ds)
    r = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 12:00:00"))
    assert (r["server_starts"], r["server_stops"], r["unclean_restarts"], r["crashes"], r["reboots"]) == (3, 1, 2, 1, 1)
    u1, u2 = r["unclean_list"]
    assert (u1["kind"], u1["last_seen_at"], u1["gap_s"], u1["uncertainty_s"]) == ("crash", _ms("2026-10-24 09:00:00"), 40.0, 60.0)
    assert (u2["kind"], u2["gap_s"]) == ("reboot", 29 * 60 + 20.0)
    assert [x["end"] for x in r["runs"]] == ["crash", "reboot", "stop"]
    assert r["server_up_s"] == 3600 + 3600 + 1800 and r["still_running"] == 0 and r["commits"] == ["aaa", "bbb"]
    assert "tiến trình chết 1, máy khởi động lại 1" in health_report.text(r)


def test_con_chay_chi_khi_nhip_gan_day(tmp_path):
    ds = [_ev("server_start", "2026-10-24 08:00:00", "r1", boot_id="b1", heartbeat_s=60),
          *_nhip("r1", "2026-10-24 08:01:00", "2026-10-24 09:00:00")]
    _ghi(tmp_path, ds)
    song = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 09:01:30"))
    assert (song["still_running"], song["stale_runs"], song["runs"][0]["end"]) == (1, 0, "running")
    assert song["server_up_s"] == 3690.0                      # tới thời điểm báo cáo
    chet = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 09:05:00"))
    assert (chet["still_running"], chet["stale_runs"], chet["runs"][0]["end"]) == (0, 1, "stale")
    assert chet["server_up_s"] == 3600.0                      # chỉ tới nhịp cuối, không cộng phần không chắc


def test_phien_qua_nua_dem_tach_theo_ngay_khong_cong_trung(tmp_path):
    ds = [_ev("server_start", "2026-10-24 22:00:00", "r1", boot_id="b1", heartbeat_s=60),
          _ev("session_start", "2026-10-24 23:00:00", "r1", session_id="s1", by="button"),
          *_nhip("r1", "2026-10-24 23:01:00", "2026-10-25 00:59:00"),
          _ev("session_stop", "2026-10-25 01:00:00", "r1", session_id="s1", by="button", active_s=7200.0),
          _ev("server_stop", "2026-10-25 02:00:00", "r1", uptime_s=14400.0)]
    _ghi(tmp_path, ds)
    n1, n2 = health_report.report(tmp_path, ["2026-10-24", "2026-10-25"], now_ms=_ms("2026-10-25 12:00:00"))
    assert (n1["session_active_s"], n2["session_active_s"]) == (3600.0, 3600.0)
    assert n1["session_active_s"] + n2["session_active_s"] == 7200.0          # tổng hai ngày đúng bằng active_s
    assert n1["session_list"] == [{"session_id": "s1", "active_s": 3600.0, "end": "continues", "crosses_midnight": True}]
    assert n2["session_list"] == [{"session_id": "s1", "active_s": 3600.0, "end": "button", "crosses_midnight": True}]
    assert (n1["server_up_s"], n2["server_up_s"]) == (7200.0, 7200.0)
    assert (n1["runs"][0]["end"], n2["runs"][0]["end"]) == ("continues", "stop")
    assert (n1["server_starts"], n2["server_starts"], n2["server_stops"]) == (1, 0, 1)


def test_hut_nhip_khi_may_ngu_va_log_cu_khong_run_id(tmp_path):
    ds = [_ev("server_start", "2026-10-24 08:00:00", "r1", boot_id="b1", heartbeat_s=60),
          *_nhip("r1", "2026-10-24 08:01:00", "2026-10-24 08:10:00"),
          *_nhip("r1", "2026-10-24 09:10:00", "2026-10-24 09:20:00"),      # máy ngủ 1 giờ: tiến trình vẫn sống
          _ev("server_stop", "2026-10-24 09:21:00", "r1")]
    _ghi(tmp_path, ds)
    r = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 12:00:00"))
    assert (r["heartbeat_gaps"], r["heartbeat_gap_s"], r["unclean_restarts"]) == (1, 3600.0, 0)
    # log bản d557703 (không run_id/boot_id/heartbeat): khoá theo pid, kiểu dừng không sạch là "unclean"
    cu = [{"v": 1, "event": "server_start", "at_ms": _ms("2026-10-23 08:00:00"), "pid": 1},
          {"v": 1, "event": "server_start", "at_ms": _ms("2026-10-23 09:00:00"), "pid": 2}]
    _ghi(tmp_path, cu)
    r = health_report.report_day(tmp_path, "2026-10-23", now_ms=_ms("2026-10-24 12:00:00"))
    assert (r["unclean_restarts"], r["unclean_list"][0]["kind"], r["runs"][0]["run"]) == (1, "unclean", "pid:1")


def test_boot_id_va_nhip_cua_hub(tmp_path):
    f = tmp_path / "boot_id"
    f.write_text("abc-123\n")
    assert boot_id(f) == "abc-123" and boot_id(tmp_path / "khong-co") is None
    app = _app(tmp_path)
    hub = app.state.hub
    t0 = hub.started_mono
    assert hub.heartbeat(t0 + 30) is False                   # chưa đủ 60 s
    assert hub.heartbeat(t0 + 61) is True
    assert hub.heartbeat(t0 + 90) is False
    d = _su_kien(tmp_path)[1][-1]
    assert (d["event"], d["uptime_s"], d["sessions_active"], d["ws_connected"]) == ("heartbeat", 61.0, 0, False)
    assert d["run_id"] == hub.health_log.run_id


def test_doc_log_bo_dong_hong_va_dong_cuoi_chua_du(tmp_path):
    f = tmp_path / "health-2026-10-23.jsonl"
    f.write_bytes(b'{"v":1,"event":"server_start","at_ms":1,"pid":1}\nkhong phai json\n{"v":2,"event":"x","at_ms":1}\n'
                  b'{"v":1,"event":"server_stop","at_ms":2,"pid":1}\n{"v":1,"event":"ws_conn')
    ev, bad = health_report.read_events(f)
    assert (len(ev), bad) == (2, 3)
    assert health_report.main(["--dir", str(tmp_path), "--day", "2026-10-23", "--json"]) == 0


# ---------- review la-qa (H01–H04) trên bản T5.56 ----------

def test_h01_phien_2359_den_0001_tach_60_60(tmp_path):
    _ghi(tmp_path, [_ev("server_start", "2026-10-24 23:50:00", "r1", boot_id="b1", port=8770),
                    _ev("session_start", "2026-10-24 23:59:00", "r1", session_id="s1", by="button"),
                    _ev("session_stop", "2026-10-25 00:01:00", "r1", session_id="s1", by="button", active_s=120.0),
                    _ev("server_stop", "2026-10-25 00:05:00", "r1")])
    n1, n2 = health_report.report(tmp_path, ["2026-10-24", "2026-10-25"], now_ms=_ms("2026-10-25 12:00:00"))
    assert (n1["session_active_s"], n2["session_active_s"]) == (60.0, 60.0)


def test_h02_khoi_dong_lai_qua_dem_cung_cong_van_la_khong_sach(tmp_path):
    _ghi(tmp_path, [{"v": 1, "event": "server_start", "at_ms": _ms("2026-10-24 23:58:00"), "pid": 1, "port": 8770},
                    {"v": 1, "event": "server_start", "at_ms": _ms("2026-10-25 00:00:10"), "pid": 2, "port": 8770},
                    {"v": 1, "event": "server_stop", "at_ms": _ms("2026-10-25 01:00:00"), "pid": 2}])
    n1, n2 = health_report.report(tmp_path, ["2026-10-24", "2026-10-25"], now_ms=_ms("2026-10-25 12:00:00"))
    assert (n1["unclean_restarts"], n2["unclean_restarts"]) == (0, 1)
    assert n2["unclean_list"][0]["gap_s"] == 130.0


def test_h03_hai_may_chu_cong_khac_cung_dung_sach_khong_tinh_crash(tmp_path):
    _ghi(tmp_path, [_ev("server_start", "2026-10-24 08:00:00", "that", boot_id="b1", port=8770, pid=1),
                    _ev("session_start", "2026-10-24 08:05:00", "that", session_id="s1", by="button", pid=1),
                    *_nhip("that", "2026-10-24 08:01:00", "2026-10-24 09:00:00", pid=1),
                    _ev("server_start", "2026-10-24 08:30:00", "thu", boot_id="b1", port=8775, pid=2),
                    _ev("server_stop", "2026-10-24 08:31:00", "thu", pid=2),
                    _ev("session_stop", "2026-10-24 09:05:00", "that", session_id="s1", by="button", pid=1),
                    _ev("server_stop", "2026-10-24 09:10:00", "that", pid=1)])
    r = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 12:00:00"))
    assert (r["unclean_restarts"], r["sessions"], r["session_active_s"]) == (0, 1, 3600.0)
    assert sorted(x["end"] for x in r["runs"]) == ["stop", "stop"]


def test_h04_metadata_la_khong_lam_hong_bao_cao(tmp_path):
    f = tmp_path / "health-2026-10-24.jsonl"
    at = _ms("2026-10-24 08:00:00")
    dong = [{"v": 1, "event": "server_start", "at_ms": at, "pid": [], "run_id": ["x"], "boot_id": 5, "heartbeat_s": "60"},
            {"v": True, "event": "server_start", "at_ms": at},                  # v bool: bỏ
            {"v": 1, "event": "heartbeat", "at_ms": True},                      # at_ms bool: bỏ
            {"v": 1, "event": "session_start", "at_ms": at + 1000, "pid": {}, "session_id": 7},
            {"v": 1, "event": "session_stop", "at_ms": at + 2000, "session_id": ["s"], "active_s": -1}]
    f.write_text("".join(json.dumps(d) + "\n" for d in dong) + '{"v": 1, "event": "x", "at_ms": 1e309}\n')
    r = health_report.report_day(tmp_path, "2026-10-24", now_ms=at + 10_000)
    # định danh sai kiểu (pid/run_id/session_id) → bỏ cả dòng; cả 6 dòng đều hỏng
    assert (r["bad_lines"], r["server_starts"], r["sessions"]) == (6, 0, 0)
    assert health_report.text(r)


def test_summarize_tong_hop_toan_khoang_khong_chia_ngay():
    """API tương thích (lead 13:01): cộng cả khoảng log, không cắt theo ngày; now_ms=None không kết luận còn sống."""
    ds = [_ev("server_start", "2026-10-24 23:00:00", "r1", boot_id="b1", heartbeat_s=60),
          _ev("session_start", "2026-10-24 23:59:00", "r1", session_id="s1", by="button"),
          _ev("session_stop", "2026-10-25 00:01:00", "r1", session_id="s1", by="button", active_s=120.0),
          _ev("session_start", "2026-10-25 00:10:00", "r1", session_id="s2", by="button"),
          _ev("heartbeat", "2026-10-25 00:11:00", "r1")]
    r = health_report.summarize(ds)
    assert r["session_list"] == [{"session_id": "s1", "active_s": 120.0, "end": "button"},
                                 {"session_id": "s2", "active_s": 60.0, "end": "cut"}]
    assert (r["sessions"], r["session_active_s"], r["still_running"], r["open_runs"], r["unclean_restarts"]) == (2, 180.0, 0, 1, 0)
    # có now_ms: nhịp gần đây thì coi là đang chạy và phiên tính tới now
    r = health_report.summarize(ds, now_ms=_ms("2026-10-25 00:12:00"))
    assert (r["still_running"], r["open_runs"], r["session_list"][1]["end"], r["session_list"][1]["active_s"]) == (1, 0, "running", 120.0)


def test_ngay_khong_co_log_bao_ro_khong_ket_luan(tmp_path):
    r = health_report.report_day(tmp_path, "2026-10-23", now_ms=_ms("2026-10-23 12:00:00"))
    assert r["no_data"] is True and r["unclean_restarts"] == 0
    assert "chưa có log sức khoẻ" in health_report.text(r) and "không có nghĩa là không có lỗi" in health_report.text(r)
    # lần chạy kéo dài qua cả ngày mà ngày đó không có dòng nào (vd chỉ có nhịp ở ngày khác) vẫn không phải no_data
    _ghi(tmp_path, [_ev("server_start", "2026-10-22 23:00:00", "r1", boot_id="b1", heartbeat_s=60),
                    _ev("server_stop", "2026-10-24 01:00:00", "r1")])
    r = health_report.report_day(tmp_path, "2026-10-23", now_ms=_ms("2026-10-24 12:00:00"))
    assert (r["no_data"], r["server_up_s"], r["heartbeat_gaps"]) == (False, 86400.0, 1)
