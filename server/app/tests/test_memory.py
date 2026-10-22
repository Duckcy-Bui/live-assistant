"""T5.12: ghi nhớ v2 (websocket.md 4.15, brain.md mục 9) qua /ws với kho giả trong RAM. Offline, không LLM/TTS."""
from .conftest import page, run_server
from .test_ws import run

ND = {"title": "Sửa lỗi đăng nhập", "goal": "Tìm vì sao token hết hạn",
      "done": [{"text": "Đọc log", "source": "user_reported"}], "pending": ["Chưa chạy lại test"],
      "next_step": "Chạy pytest tests/auth", "uncertain": []}


def kq(p, rid, **match):
    return p.until(lambda m: isinstance(m, dict) and m.get("type") == "memory_result" and m.get("request_id") == rid
                   and all(m.get(k) == v for k, v in match.items()))


async def yc(p, rid, op, pid="chung", **kw):
    await p.send({"type": "memory_request", "request_id": rid, "op": op, "profile_id": pid, **kw})


def test_luong_v2_bat_tom_tat_luu_sua_xoa():
    async def t(port):
        async with page(port) as p:
            w = await p.hello()
            st = w["memory"]
            assert st["available"] is True and st["profiles"]["chung"] == {"enabled": False, "epoch": 0, "count": 0}
            await p.send({"type": "text_in", "text": "sửa lỗi đăng nhập"})
            await p.until_type("assistant_done", timeout=10)
            # summarize: pending=true rồi pending=false + draft
            await yc(p, "s1", "summarize", speak=False)
            assert (await kq(p, "s1", pending=True))["ok"] is True
            d = (await kq(p, "s1", pending=False))["draft"]
            assert d["can_save"] is False and d["expected_revision"] == 0 and d["scope"]["kind"] == "available_session"
            # ghi nhớ đang tắt → không lưu
            await yc(p, "v1", "save", draft_id=d["draft_id"], content=ND, expected_epoch=0, expected_revision=0, confirmed=True)
            assert (await kq(p, "v1"))["code"] == "disabled"
            # bật (expected_epoch đúng) → epoch tăng; nháp cũ mang epoch cũ → conflict
            await yc(p, "b0", "set_enabled", enabled=True, expected_epoch=5)
            assert (await kq(p, "b0"))["code"] == "conflict"
            await yc(p, "b1", "set_enabled", enabled=True, expected_epoch=0)
            assert (await kq(p, "b1"))["state"] == {"enabled": True, "epoch": 1}
            assert (await p.until_type("memory_state"))["profiles"]["chung"]["enabled"] is True
            await yc(p, "v2", "save", draft_id=d["draft_id"], content=ND, expected_epoch=d["expected_epoch"],
                     expected_revision=0, confirmed=True)
            assert (await kq(p, "v2"))["code"] == "conflict"            # nháp tạo trước khi bật: epoch cũ
            # tóm tắt lại sau khi bật rồi lưu
            await yc(p, "s2", "summarize", speak=False)
            d = (await kq(p, "s2", pending=False))["draft"]
            assert d["can_save"] is True
            await yc(p, "v3", "save", draft_id=d["draft_id"], content=ND, expected_epoch=d["expected_epoch"],
                     expected_revision=0, confirmed=True)
            r = await kq(p, "v3")
            assert r["ok"] is True and r["note"]["revision"] == 1 and r["removed_count"] == 0
            assert r["state"]["epoch"] == 2                                   # lưu cũng tăng epoch
            sid = r["note"]["id"]
            # cùng request_id + cùng payload: trả lại; khác payload: conflict
            await yc(p, "v3", "save", draft_id=d["draft_id"], content=ND, expected_epoch=d["expected_epoch"],
                     expected_revision=0, confirmed=True)
            assert (await kq(p, "v3"))["note"]["id"] == sid
            await yc(p, "v3", "save", draft_id=d["draft_id"], content={**ND, "goal": "khác"}, expected_epoch=1,
                     expected_revision=0, confirmed=True)
            assert (await kq(p, "v3", ok=False))["code"] == "conflict"
            await yc(p, "l1", "list")
            ds = await kq(p, "l1")
            assert [n["id"] for n in ds["notes"]] == [sid] and ds["notes"][0]["title"] == ND["title"]
            # sửa: get trả note + draft; lưu tăng revision
            await yc(p, "g1", "get", summary_id=sid)
            g = await kq(p, "g1")
            assert g["note"]["content"] == ND and g["draft"]["expected_revision"] == 1
            await yc(p, "e1", "save", draft_id=g["draft"]["draft_id"], content={**ND, "next_step": "Chạy lại toàn bộ test"},
                     expected_epoch=g["draft"]["expected_epoch"], expected_revision=1, confirmed=True)
            assert (await kq(p, "e1"))["note"]["revision"] == 2
            # nội dung sai / không an toàn / thiếu confirmed
            await yc(p, "x1", "draft_new", content={**ND, "khoa_la": 1})
            assert (await kq(p, "x1"))["code"] == "invalid"
            await yc(p, "x2", "draft_new", content={**ND, "goal": "mật khẩu là 123"})
            assert (await kq(p, "x2"))["code"] == "unsafe_content"
            await yc(p, "x3", "draft_new", content={**ND, "title": " ".join(["chữ"] * 9)})
            assert (await kq(p, "x3"))["code"] == "too_long"
            # recall: ghép chữ tại chỗ
            await yc(p, "r1", "recall", speak=False)
            assert "Bước tiếp theo: Chạy lại toàn bộ test" in (await kq(p, "r1"))["text"]
            # xoá cả hồ sơ: preview → token → delete; token cũ dùng lại → conflict
            await yc(p, "p1", "delete_preview", summary_id=None)
            pv = await kq(p, "p1")
            assert pv["count"] == 1 and pv["titles"] == [ND["title"]]
            await yc(p, "d1", "delete", confirm_token=pv["confirm_token"], confirmed=True)
            r = await kq(p, "d1")
            assert r["deleted_count"] == 1 and r["state"]["epoch"] == 4     # bật 1, lưu 2, sửa-lưu 3, xoá 4
            await yc(p, "d2", "delete", confirm_token=pv["confirm_token"], confirmed=True)
            assert (await kq(p, "d2"))["code"] == "conflict"
    with run_server(speed=5.0, memory=True) as (port, _):
        run(t(port))


def test_phong_bi_sai():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            for rid, body in [("a1", {"op": "xoa_het_may", "profile_id": "code"}),
                              ("a2", {"op": "list", "profile_id": "../etc"}),
                              ("a3", {"op": "list"})]:
                await p.send({"type": "memory_request", "request_id": rid, **body})
                r = await kq(p, rid)
                assert r["ok"] is False and r["code"] == "invalid", body
            await p.send({"type": "memory_request", "request_id": "x" * 65, "op": "list", "profile_id": "code"})
            assert (await p.until_type("notice"))["code"] == "bad_packet"
            await p.send({"type": "memory_list", "op_id": "cu"})          # message nháp v1 không còn: bỏ qua
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
    with run_server(memory=True) as (port, _):
        run(t(port))


def test_cong_chinh_tat(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            w = await p.hello()
            assert w["memory"]["available"] is False
            await yc(p, "c1", "set_enabled", pid="code", enabled=True, expected_epoch=0)
            assert (await kq(p, "c1"))["code"] == "disabled"
    run(t())


def test_quan_ly_sau_dung_phien_nhung_khong_tom_tat():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "session_stop", "by": "button"})
            await p.until_type("session_stop")
            await yc(p, "s9", "summarize", speak=False)
            assert (await kq(p, "s9"))["code"] == "stopped"               # không gọi model sau Dừng phiên
            await yc(p, "l9", "list", pid="code")
            assert (await kq(p, "l9"))["notes"] == []                    # quản lý cục bộ vẫn chạy
    with run_server(memory=True) as (port, _):
        run(t(port))
