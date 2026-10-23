"""T5.56: sự kiện sức khoẻ health-<ngày>.jsonl và script tổng hợp. App thật với FakeBrain/FakeVoice qua TestClient
(ASGI trong tiến trình, không mở cổng), lệnh giữ máy thức giả, không GPU/API."""
import json
import stat
import sys

from starlette.testclient import TestClient

from server.app import health_report
from server.app.fakes import fake_factories
from server.app.health_log import EVENTS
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


def test_tong_hop_khoi_dong_lai_khong_sach_va_phien_bi_cat():
    ev = lambda e, at, pid, **k: {"v": 1, "event": e, "at_ms": at, "pid": pid, **k}
    ds = [ev("server_start", 0, 1, commit="aaa"), ev("ws_connect", 10, 1, session_id="s1"),
          ev("session_start", 1000, 1, session_id="s1", by="button"), ev("ws_disconnect", 61000, 1, session_id="s1"),
          # tiến trình 1 chết không ghi server_stop; systemd/launcher bật lại
          ev("server_start", 70000, 2, commit="bbb"), ev("ws_connect", 71000, 2, session_id="s2"),
          ev("session_start", 72000, 2, session_id="s2", by="hello"),
          ev("session_stop", 3672000, 2, session_id="s2", by="button", active_s=3600.0),
          ev("app_error", 3700000, 2, where="health_poll", error="OSError")]
    r = health_report.summarize(ds)
    assert (r["server_starts"], r["server_stops"], r["unclean_restarts"], r["still_running"]) == (2, 0, 1, 1)
    assert r["commits"] == ["aaa", "bbb"]
    assert r["session_list"] == [{"session_id": "s1", "active_s": 60.0, "end": "cut"},
                                 {"session_id": "s2", "active_s": 3600.0, "end": "button"}]
    assert r["session_active_s"] == 3660.0 and r["errors"] == {"health_poll:OSError": 1}


def test_doc_log_bo_dong_hong_va_dong_cuoi_chua_du(tmp_path):
    f = tmp_path / "health-2026-10-23.jsonl"
    f.write_bytes(b'{"v":1,"event":"server_start","at_ms":1,"pid":1}\nkhong phai json\n{"v":2,"event":"x","at_ms":1}\n'
                  b'{"v":1,"event":"server_stop","at_ms":2,"pid":1}\n{"v":1,"event":"ws_conn')
    r = health_report.report_day(tmp_path, "2026-10-23")
    assert (r["events"], r["bad_lines"], r["server_starts"], r["server_stops"]) == (2, 3, 1, 1)
    assert health_report.main(["--dir", str(tmp_path), "--day", "2026-10-23", "--json"]) == 0
