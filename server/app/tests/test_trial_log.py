"""T5.65: nhật ký dùng thử (trial-<ngày>.jsonl) — chủ dự án tự bấm trên trang. Hàm thuần + app qua TestClient (ASGI
trong tiến trình, không mở cổng), FakeBrain/FakeVoice, không GPU/API."""
import json
import stat
import unicodedata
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
    assert use_intervals(ds, None) == [(_ms("2026-10-24 23:30:00"), _ms("2026-10-25 00:30:00"), "closed")]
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
    assert ("Dùng thật theo thao tác đã ghi: 1.02 giờ (60 phút, 1 khoảng). Còn khoảng chưa bấm “Nghỉ” từ 08:00; đang tạm "
            "tính tới lúc báo cáo, cần xác nhận. Cứu bằng tay: 2 lần (khởi động lại: 1, can thiệp khác: 1). Sự cố đã ghi: 1.") in chu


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


# ---------- review la-voice T5.65 (lead 13:21) ----------

def _ghi_health(folder, ds):
    for d in ds:
        f = folder / f"health-{datetime.fromtimestamp(d['at_ms'] / 1000):%Y-%m-%d}.jsonl"
        with f.open("a") as h:
            h.write(json.dumps(d) + "\n")


def test_quen_nghi_bi_chan_o_lan_dung_phien_va_bat_dau_lai_mo_khoang_moi(tmp_path):
    # Bắt đầu 20:00 ngày 22, quên Nghỉ; 23:00 dừng phiên; hôm sau 09:00 bấm Bắt đầu lại, 10:00 Nghỉ.
    _ghi(tmp_path, [_e("use_start", "2026-10-22 20:00:00"), _e("use_start", "2026-10-23 09:00:00"),
                    _e("use_stop", "2026-10-23 10:00:00")])
    _ghi_health(tmp_path, [{"v": 1, "event": "session_stop", "at_ms": _ms("2026-10-22 23:00:00"), "pid": 1,
                            "run_id": "r1", "session_id": "s1", "by": "button"}])
    n22, n23, n24 = health_report.report(tmp_path, ["2026-10-22", "2026-10-23", "2026-10-24"],
                                         now_ms=_ms("2026-10-24 12:00:00"))
    assert (n22["trial"]["use_s"], n23["trial"]["use_s"], n24["trial"]["use_s"]) == (3 * 3600.0, 3600.0, 0.0)
    assert n22["trial"]["unconfirmed"][0]["kind"] == "cut" and n23["trial"]["unconfirmed"] == []
    assert "Khoảng từ 20:00 chưa bấm “Nghỉ”; tạm tính đến mốc phiên hoặc máy chủ dừng (23:00), cần xác nhận." \
        in health_report.text(n22)
    assert "đang tạm tính" not in health_report.text(n22)


def test_quen_nghi_khong_co_moc_dung_ngay_da_qua_khong_noi_tam_tinh(tmp_path):
    _ghi(tmp_path, [_e("use_start", "2026-10-22 20:00:00")])
    n22, n23 = health_report.report(tmp_path, ["2026-10-22", "2026-10-23"], now_ms=_ms("2026-10-23 01:00:00"))
    assert (n22["trial"]["use_s"], n23["trial"]["use_s"]) == (4 * 3600.0, 3600.0)
    assert "Khoảng từ 20:00 chưa bấm “Nghỉ” và chưa có mốc dừng; tạm tính đến hết ngày này, cần xác nhận." \
        in health_report.text(n22)
    # khoảng bắt đầu từ ngày trước: giờ kèm ngày
    assert "Còn khoảng chưa bấm “Nghỉ” từ 20:00 ngày 22/10; đang tạm tính tới lúc báo cáo" in health_report.text(n23)


def test_may_chu_chet_khong_server_stop_cung_chan_khoang(tmp_path):
    _ghi(tmp_path, [_e("use_start", "2026-10-24 08:00:00")])
    _ghi_health(tmp_path, [{"v": 1, "event": "server_start", "at_ms": _ms("2026-10-24 07:00:00"), "pid": 1, "run_id": "r1",
                            "boot_id": "b", "heartbeat_s": 60},
                           {"v": 1, "event": "heartbeat", "at_ms": _ms("2026-10-24 09:00:00"), "pid": 1, "run_id": "r1"}])
    r = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 15:00:00"))   # r1 mất nhịp: stale
    assert r["trial"]["use_s"] == 3600.0 and r["trial"]["unconfirmed"][0]["kind"] == "cut"


def test_dong_ho_lui_giu_thu_tu_ghi(tmp_path):
    # Bắt đầu ghi lúc 10:00; NTP lùi giờ; Nghỉ ghi at_ms 09:59:55. Theo thứ tự ghi: khoảng rỗng, không thành khoảng mở.
    _ghi(tmp_path, [_e("use_start", "2026-10-24 10:00:00"), _e("use_stop", "2026-10-24 09:59:55")])
    r = health_report.report_day(tmp_path, "2026-10-24", now_ms=_ms("2026-10-24 12:00:00"))
    assert (r["trial"]["use_s"], r["trial"]["use_open"]) == (0.0, False)
    assert page_state(tmp_path, now_ms=_ms("2026-10-24 12:00:00"))["using"] is False


def test_ghi_chu_nfc_giu_zwj_bo_bidi():
    nfd = "Tie\u0302\u0301ng Vie\u0323\u0302t"                   # "Tiếng Việt" dạng NFD
    assert clean_note(nfd) == "Tiếng Việt"
    assert clean_note("👩\u200d💻 xong") == "👩\u200d💻 xong"      # ZWJ trong emoji giữ nguyên
    assert clean_note("a\u202eb\u2028c") == "a b c"                  # bidi và ngắt dòng U+2028 bị thay
    dai = clean_note(("ệ" * 299) + "👩\u200d💻")
    assert len(dai) <= NOTE_MAX and not dai.endswith("\u200d") and "\u200d" not in dai[-1:]
    assert len(clean_note(unicodedata.normalize("NFD", "ệ" * 400))) == NOTE_MAX   # cắt theo chữ đã NFC


def test_ghi_loi_tra_write_failed_va_chmod_file_co_san(tmp_path):
    from server.app.jsonl_log import JsonlLog
    f = tmp_path / "logs"
    f.mkdir()
    lg = JsonlLog(f, "trial")
    lg.path_for().write_text("")
    lg.path_for().chmod(0o664)
    assert lg.append({"v": 1}) is True
    assert stat.S_IMODE(lg.path_for().stat().st_mode) == 0o600
    hong = JsonlLog(tmp_path / "la-file", "trial")
    (tmp_path / "la-file").write_text("không phải thư mục")
    assert hong.append({"v": 1}) is False


def test_trang_bao_write_failed_va_chong_trung_request_id(tmp_path):
    h = {"origin": f"http://127.0.0.1:{PORT}"}
    app = _app(tmp_path)
    with TestClient(app) as c, c.websocket_connect("/ws", headers=h) as ws:
        _hello(ws)
        for _ in range(2):          # gửi lại cùng request_id: chỉ 1 dòng, lần 2 duplicate
            ws.send_json({"type": "trial_event", "request_id": "cuu1", "kind": "rescue", "rescue": "ctrl_c"})
            kq = _cho(ws, "trial_result", request_id="cuu1")
            assert kq["ok"] is True
        assert kq["duplicate"] is True and kq["state"]["today"]["rescues"] == 1
        app.state.hub.trial_log.append = lambda rec: False          # giả đầy đĩa
        ws.send_json({"type": "trial_event", "request_id": "cuu2", "kind": "rescue", "rescue": "reboot"})
        kq = _cho(ws, "trial_result", request_id="cuu2")
        assert (kq["ok"], kq["code"]) == (False, "write_failed") and kq["state"]["today"]["rescues"] == 1
    f = next((tmp_path / "logs").glob("trial-*.jsonl"))
    assert len(f.read_text().splitlines()) == 1


def test_may_chu_chet_roi_chay_lai_trang_khong_con_bao_dang_dung(tmp_path):
    """Kiểm lại của la-voice (17e1e7e): Bắt đầu 20:00 22/10, máy chủ chết, server_start 23/10 09:00. Trang lúc 10:00 không
    được báo 'đang dùng'; bấm Bắt đầu lại sau khi chạy lại thì phần dùng sau đó được tính."""
    from server.app.health_report import trial_page_state
    _ghi(tmp_path, [_e("use_start", "2026-10-22 20:00:00")])
    _ghi_health(tmp_path, [
        {"v": 1, "event": "server_start", "at_ms": _ms("2026-10-22 19:00:00"), "pid": 1, "run_id": "r1", "boot_id": "b",
         "heartbeat_s": 60},
        {"v": 1, "event": "heartbeat", "at_ms": _ms("2026-10-22 21:00:00"), "pid": 1, "run_id": "r1"},
        {"v": 1, "event": "server_start", "at_ms": _ms("2026-10-23 09:00:00"), "pid": 2, "run_id": "r2", "boot_id": "b",
         "heartbeat_s": 60},
        {"v": 1, "event": "heartbeat", "at_ms": _ms("2026-10-23 09:59:30"), "pid": 2, "run_id": "r2"}])
    st = trial_page_state(tmp_path, now_ms=_ms("2026-10-23 10:00:00"))
    assert (st["using"], st["today"]["use_s"]) == (False, 0.0)
    # bản tối thiểu (không dựng dòng thời gian) cũng chặn ở server_start
    assert page_state(tmp_path, now_ms=_ms("2026-10-23 10:00:00"))["using"] is False
    _ghi(tmp_path, [_e("use_start", "2026-10-23 10:00:00"), _e("use_stop", "2026-10-23 11:00:00")])
    n22, n23 = health_report.report(tmp_path, ["2026-10-22", "2026-10-23"], now_ms=_ms("2026-10-23 12:00:00"))
    assert (n22["trial"]["use_s"], n23["trial"]["use_s"]) == (3600.0, 3600.0)   # 20:00→21:00 (lần chết), 10:00→11:00
    assert trial_page_state(tmp_path, now_ms=_ms("2026-10-23 12:00:00"))["today"]["use_s"] == 3600.0
