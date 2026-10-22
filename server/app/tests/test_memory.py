"""T5.12: hợp đồng ghi nhớ (websocket.md 4.15) qua /ws với kho giả trong RAM. Offline, không LLM/TTS."""
from .conftest import page, run_server
from .test_ws import run

ND = {"title": "Sửa lỗi đăng nhập", "goal": "Tìm vì sao token hết hạn", "done": [{"text": "Đọc log", "source": "user_said"}],
      "pending": ["Chưa chạy lại test"], "next": "Chạy pytest tests/auth", "uncertain": []}


def kq(p, op_id):
    return p.until(lambda m: isinstance(m, dict) and m.get("type") == "memory_result" and m.get("op_id") == op_id)


def test_luong_day_du_bat_tom_tat_luu_sua_xoa():
    async def t(port):
        async with page(port) as p:
            w = await p.hello()
            assert w["memory"]["available"] is True and w["memory"]["profiles"]["chung"] == {"enabled": False, "count": 0}
            # gõ một câu để có lịch sử, rồi tóm tắt (hồ sơ hiện tại: chung)
            await p.send({"type": "text_in", "text": "sửa lỗi đăng nhập"})
            await p.until_type("assistant_done", timeout=10)
            await p.send({"type": "memory_summarize", "op_id": "s1"})
            d = await p.until_type("memory_draft")
            assert d["profile_id"] == "chung" and d["can_save"] is False and d["scope"]["kind"] == "full"
            # ghi nhớ đang tắt → không lưu được
            await p.send({"type": "memory_save", "op_id": "v1", "profile_id": "chung", "draft_id": d["draft_id"], "content": ND})
            assert (await kq(p, "v1"))["code"] == "disabled"
            # bật rồi lưu
            await p.send({"type": "memory_set", "op_id": "b1", "profile_id": "chung", "enabled": True})
            assert (await kq(p, "b1"))["ok"] is True
            assert (await p.until_type("memory_state"))["profiles"]["chung"]["enabled"] is True
            await p.send({"type": "memory_save", "op_id": "v2", "profile_id": "chung", "draft_id": d["draft_id"], "content": ND})
            r = await kq(p, "v2")
            assert r["ok"] is True and r["version"] == 1
            sid = r["summary_id"]
            # cùng op_id gửi lại: trả kết quả cũ, không lưu lần hai
            await p.send({"type": "memory_save", "op_id": "v2", "profile_id": "chung", "draft_id": d["draft_id"], "content": ND})
            assert (await kq(p, "v2"))["summary_id"] == sid
            await p.send({"type": "memory_list", "op_id": "l1", "profile_id": "chung"})
            ds = await p.until_type("memory_items")
            assert [i["summary_id"] for i in ds["items"]] == [sid] and ds["items"][0]["title"] == ND["title"]
            # sửa với base_version đúng → version 2; base_version cũ → conflict
            await p.send({"type": "memory_save", "op_id": "e1", "profile_id": "chung", "summary_id": sid, "base_version": 1,
                          "content": {**ND, "next": "Chạy lại toàn bộ test"}})
            assert (await kq(p, "e1"))["version"] == 2
            await p.send({"type": "memory_save", "op_id": "e2", "profile_id": "chung", "summary_id": sid, "base_version": 1, "content": ND})
            assert (await kq(p, "e2"))["code"] == "conflict"
            await p.send({"type": "memory_get", "op_id": "g1", "profile_id": "chung", "summary_id": sid})
            it = await p.until_type("memory_item")
            assert it["content"]["next"] == "Chạy lại toàn bộ test" and it["version"] == 2
            # quá giới hạn
            await p.send({"type": "memory_save", "op_id": "e3", "profile_id": "chung", "summary_id": sid, "base_version": 2,
                          "content": {**ND, "title": "x" * 81}})
            assert (await kq(p, "e3"))["code"] == "too_long"
            # xoá hết: confirm_count phải khớp
            await p.send({"type": "memory_delete", "op_id": "x1", "profile_id": "chung", "all": True, "confirm_count": 5})
            assert (await kq(p, "x1"))["code"] == "conflict"
            await p.send({"type": "memory_delete", "op_id": "x2", "profile_id": "chung", "all": True, "confirm_count": 1})
            r = await kq(p, "x2")
            assert r["ok"] is True and r["deleted_count"] == 1
            assert (await p.until_type("memory_state"))["profiles"]["chung"]["count"] == 0
    with run_server(speed=5.0, memory=True) as (port, _):
        run(t(port))


def test_kiem_dang_tai_ws():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            sai = [
                {"type": "memory_set", "op_id": "a1", "profile_id": "khong-co", "enabled": True},
                {"type": "memory_set", "op_id": "a2", "profile_id": "code", "enabled": "có"},
                {"type": "memory_get", "op_id": "a3", "profile_id": "code", "summary_id": "../../etc/passwd"},
                {"type": "memory_save", "op_id": "a4", "profile_id": "code", "content": ND},                         # thiếu id
                {"type": "memory_save", "op_id": "a5", "profile_id": "code", "draft_id": "d1", "summary_id": "s1",
                 "base_version": 1, "content": ND},                                                                  # cả hai
                {"type": "memory_save", "op_id": "a6", "profile_id": "code", "draft_id": "d1", "content": {"goal": "x" * 9000}},
                {"type": "memory_delete", "op_id": "a7", "profile_id": "code", "all": True},                        # thiếu confirm
            ]
            for m in sai:
                await p.send(m)
                r = await kq(p, m["op_id"])
                assert r["ok"] is False and r["code"] == "invalid", m
            await p.send({"type": "memory_list", "op_id": "x" * 65, "profile_id": "code"})                         # op_id sai
            assert (await p.until_type("notice"))["code"] == "bad_packet"
            await p.send({"type": "memory_hack", "op_id": "z"})
            await p.send({"type": "ping", "t_ms": 1})
            await p.until_type("pong")
    with run_server(memory=True) as (port, _):
        run(t(port))


def test_cong_chinh_tat_va_phien_dung(server):
    port, _ = server

    async def t():
        async with page(port) as p:
            w = await p.hello()
            assert w["memory"]["available"] is False
            await p.send({"type": "memory_set", "op_id": "c1", "profile_id": "code", "enabled": True})
            assert (await kq(p, "c1"))["code"] == "disabled"
    run(t())

    async def t2(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "session_stop", "by": "button"})
            await p.until_type("session_stop")
            await p.send({"type": "memory_summarize", "op_id": "s9"})
            assert (await kq(p, "s9"))["code"] == "stopped"          # không gọi model sau Dừng phiên
            await p.send({"type": "memory_list", "op_id": "l9", "profile_id": "code"})
            assert (await p.until_type("memory_items"))["items"] == []   # quản lý cục bộ vẫn chạy
    with run_server(memory=True) as (port2, _):
        run(t2(port2))
