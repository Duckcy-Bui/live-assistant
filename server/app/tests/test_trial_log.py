"""T5.65: nhật ký dùng thử (trial-<ngày>.jsonl) — chủ dự án tự bấm trên trang. Hàm thuần + app qua TestClient (ASGI
trong tiến trình, không mở cổng), FakeBrain/FakeVoice, không GPU/API."""
import json
import stat
from datetime import datetime

from starlette.testclient import TestClient

from server.app import health_report
from server.app.fakes import fake_factories
from server.app.trial_log import (NOTE_MAX, RESCUE_KINDS, clean_note, day_summary, page_state, record_from_msg,
                                  use_intervals)
from server.app.ws import AppConfig, create_app

PORT = 8798


def _ms(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timestamp() * 1000


def _e(ev, gio, **k):
    return {"v": 1, "event": ev, "at_ms": _ms(gio), "session_id": "s1", **k}


def _ghi(folder, ds):
    for d in ds:
        f = folder / f"trial-{datetime.fromtimestamp(d['at_ms'] / 1000):%Y-%m-%d}.jsonl"
        with f.open("a") as h:
            h.write(json.dumps(d, ensure_ascii=False) + "\n")


def test_ghi_chu_va_kiem_tin():
    assert clean_note("  sự\tcố \n mạng\x00 ") == "sự cố mạng"
    assert clean_note("x" * 1000) == "x" * NOTE_MAX and clean_note("   ") is None and clean_note(5) is None
    assert record_from_msg({"kind": "rescue", "rescue": "reboot", "note": "mất điện"}) == (
        {"event": "rescue", "rescue": "reboot", "note": "mất điện"}, None)
    assert record_from_msg({"kind": "rescue", "rescue": "doan"})[1] == "Chọn cách đã cứu app trước khi ghi."
    assert record_from_msg({"kind": "xoa"})[1] == "Chưa ghi được thao tác này. Tải lại trang rồi thử lại."
    assert record_from_msg({"kind": "incident", "note": " "})[1] == "Nhập vài chữ mô tả sự cố."
    assert record_from_msg({"kind": "use_start", "note": "bỏ qua"}) == ({"event": "use_start"}, None)
    assert record_from_msg({"kind": "xoa_log"})[0] is None
    assert set(RESCUE_KINDS) == {"ctrl_c", "reload_page", "reopen_firefox", "restart_service", "reboot", "other"}


def test_khoang_dung_that_khong_trung_cat_theo_ngay_va_nhom_cuu_tay():
    ds = [_e("use_start", "2026-10-24 23:30:00"), _e("use_start", "2026-10-24 23:40:00"),   # bấm lặp: giữ mốc đầu
          _e("use_stop", "2026-10-25 00:30:00"), _e("use_stop", "2026-10-25 00:31:00"),     # Nghỉ lặp: bỏ qua
          _e("rescue", "2026-10-25 09:00:00", rescue="ctrl_c"),
          _e("rescue", "2026-10-25 09:05:00", rescue="reload_page", note="trang treo"),
          _e("incident", "2026-10-25 09:06:00", note="mất mạng 2 phút"),
          _e("use_start", "2026-10-25 10:00:00")]
    assert use_intervals(ds, None) == [(_ms("2026-10-24 23:30:00"), _ms("2026-10-25 00:30:00"), False)]
    n1 = day_summary(ds, "2026-10-24", _ms("2026-10-25 11:00:00"))
    n2 = day_summary(ds, "2026-10-25", _ms("2026-10-25 11:00:00"))
    assert (n1["use_s"], n2["use_s"]) == (1800.0, 1800.0 + 3600.0)     # 30' ngày đầu; 30' + 1 giờ còn mở tới 11:00
    assert (n1["use_open"], n2["use_open"]) == (False, True)
    assert (n2["rescues"], n2["manual_restarts"], n2["other_interventions"]) == (2, 1, 1)
    assert n2["rescues_by_kind"] == {"ctrl_c": 1, "reload_page": 1}
    assert n2["incidents"][0]["note"] == "mất mạng 2 phút" and n2["rescue_notes"][0]["note"] == "trang treo"
    assert n1["rescue_none_checked"] is False


def test_bao_cao_ngay_ghi_ro_0_da_kiem_va_chua_ghi(tmp_path):
    _ghi(tmp_path, [_e("use_start", "2026-10-24 08:00:00"), _e("use_stop", "2026-10-24 09:30:00"),
                    _e("rescue_none", "2026-10-24 17:00:00")])
    r = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 18:00:00"))
    t = r["trial"]
    assert (t["use_s"], t["rescues"], t["rescue_none_checked"], t["logged"], t["bad_lines"]) == (5400.0, 0, True, True, 0)
    chu = health_report.text(r)
    assert "Dùng thật theo thao tác đã ghi: 1.50 giờ (90 phút, 1 khoảng). Cứu bằng tay: 0 lần, đã kiểm. Sự cố đã ghi: 0." in chu
    # ngày có dùng nhưng chưa bấm "đã kiểm": không coi là 0
    _ghi(tmp_path, [_e("use_start", "2026-10-25 08:00:00"), _e("use_stop", "2026-10-25 08:10:00")])
    chu = health_report.text(health_report.report_day(tmp_path, "2026-10-25", now_ms=_ms("2026-10-25 18:00:00")))
    assert "Cứu bằng tay: chưa ghi; không coi là 0." in chu
    chu = health_report.text(health_report.report_day(tmp_path, "2026-10-26", now_ms=_ms("2026-10-26 18:00:00")))
    assert "Chưa có nhật ký dùng thử cho ngày này." in chu


def test_bao_cao_co_cuu_va_khoang_mo(tmp_path):
    _ghi(tmp_path, [_e("use_start", "2026-10-24 08:00:00"), _e("rescue", "2026-10-24 08:20:30", rescue="reboot"),
                    _e("rescue", "2026-10-24 08:40:00", rescue="reload_page"), _e("incident", "2026-10-24 08:41:00", note="x")])
    chu = health_report.text(health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 09:00:59")))
    assert ("Dùng thật theo thao tác đã ghi: 1.02 giờ (60 phút, 1 khoảng). Còn khoảng chưa bấm “Nghỉ”; đang tạm tính tới "
            "lúc báo cáo, cần xác nhận. Cứu bằng tay: 2 lần (khởi động lại: 1, can thiệp khác: 1). Sự cố đã ghi: 1.") in chu


def test_trang_thai_cho_trang(tmp_path):
    assert page_state(None) is None
    _ghi(tmp_path, [_e("use_start", "2026-10-24 08:00:00"), _e("rescue", "2026-10-24 08:30:00", rescue="reboot")])
    st = page_state(tmp_path, now_ms=_ms("2026-10-24 09:00:00"))
    assert st == {"using": True, "since_ms": _ms("2026-10-24 08:00:00"),
                  "today": {"use_s": 3600.0, "rescues": 1, "manual_restarts": 1, "other_interventions": 0,
                            "rescue_none_checked": False, "incidents": 0}}


def _app(tmp_path, bat=True):
    cfg = AppConfig(port=PORT, trial_log_dir=tmp_path / "logs" if bat else None, hello_timeout_s=2.0, idle_timeout_s=10.0)
    vf, bf = fake_factories(speed=20.0, think_s=0.01)
    return create_app(cfg, vf, bf)


def _cho(ws, kieu, **match):
    for _ in range(500):
        raw = ws.receive()
        if raw.get("text") is None:          # gói TTS nhị phân của lượt hỏi đáp
            continue
        m = json.loads(raw["text"])
        if m.get("type") == kieu and all(m.get(k) == v for k, v in match.items()):
            return m
    raise AssertionError(kieu)


def _hello(ws):
    ws.send_json({"type": "hello", "proto": 1, "client": "test", "session": "active",
                  "controls": {"vision": "off", "listen": "on"}})
    return _cho(ws, "welcome")


def test_trang_bam_may_chu_ghi_file_0600_khong_co_chu_hoi_thoai(tmp_path):
    h = {"origin": f"http://127.0.0.1:{PORT}"}
    with TestClient(_app(tmp_path)) as c, c.websocket_connect("/ws", headers=h) as ws:
        w = _hello(ws)
        assert w["trial"]["using"] is False
        ws.send_json({"type": "text_in", "text": "câu hỏi riêng tư số 7"})
        _cho(ws, "assistant_done")
        for i, (kind, them) in enumerate([("use_start", {}), ("rescue", {"rescue": "ctrl_c", "note": "treo lúc 9h"}),
                                          ("incident", {"note": "mạng chập chờn"}), ("use_stop", {})]):
            ws.send_json({"type": "trial_event", "request_id": f"r{i}", "kind": kind, **them})
            kq = _cho(ws, "trial_result", request_id=f"r{i}")
            assert kq["ok"] is True, kq
        assert kq["state"]["using"] is False and kq["state"]["today"]["rescues"] == 1
        ws.send_json({"type": "trial_event", "request_id": "sai", "kind": "rescue", "rescue": "doan"})
        kq = _cho(ws, "trial_result", request_id="sai")
        assert (kq["ok"], kq["code"], kq["message"]) == (False, "invalid", "Chọn cách đã cứu app trước khi ghi.")
    f = next((tmp_path / "logs").glob("trial-*.jsonl"))
    assert stat.S_IMODE(f.stat().st_mode) == 0o600
    noi_dung = f.read_text()
    assert [json.loads(x)["event"] for x in noi_dung.splitlines()] == ["use_start", "rescue", "incident", "use_stop"]
    d = json.loads(noi_dung.splitlines()[0])
    assert {k: d[k] for k in ("v", "profile", "vision", "session_active")} == {"v": 1, "profile": "chung", "vision": "off",
                                                                              "session_active": True}
    assert d["session_id"].startswith("s_") and isinstance(d["at_ms"], float)
    assert "câu hỏi riêng tư" not in noi_dung and "Mình nghe" not in noi_dung
    assert "treo lúc 9h" in noi_dung and "mạng chập chờn" in noi_dung        # chỉ chữ người dùng gõ trong khung


def test_tat_nhat_ky_thi_welcome_null_va_tu_choi(tmp_path):
    h = {"origin": f"http://127.0.0.1:{PORT}"}
    with TestClient(_app(tmp_path, bat=False)) as c, c.websocket_connect("/ws", headers=h) as ws:
        assert _hello(ws)["trial"] is None
        ws.send_json({"type": "trial_event", "request_id": "x", "kind": "use_start"})
        kq = _cho(ws, "trial_result", request_id="x")
        assert (kq["ok"], kq["code"], kq["state"]) == (False, "unsupported", None)
    assert not (tmp_path / "logs").exists()
