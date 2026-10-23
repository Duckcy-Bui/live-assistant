"""T5.24: cài đặt chạy qua /ws (websocket.md 4.17), lưu data/settings.json 0600. Offline, thư mục tạm, lệnh chặn giả."""
import asyncio
import json
import os
import stat
import sys

from server.app.fakes import fake_factories
from server.app.settings import SettingsStore

from .conftest import page, run_server
from .test_ws import run

GIA = [sys.executable, "-c", "import time; time.sleep(600)"]
CMD = {"inhibit_cmd": GIA, "inhibit_mode": "suspend", "inhibit_cmd_for": lambda _m: list(GIA)}


def ka_cuoi(p):
    return [m for m in p.got if isinstance(m, dict) and m.get("type") == "keep_awake"][-1]


def kq(p, rid):
    return p.until(lambda m: isinstance(m, dict) and m.get("type") == "settings_result" and m.get("request_id") == rid)


async def dat(p, rid, rev, **changes):
    await p.send({"type": "settings_set", "request_id": rid, "expected_revision": rev, "changes": changes})
    return await kq(p, rid)


def test_welcome_luu_va_ap_dung_luc_chay(tmp_path):
    f = tmp_path / "data" / "settings.json"

    async def t(port, app):
        hub = app.state.hub
        async with page(port) as p:
            w = (await p.hello())["settings"]
            assert w["revision"] == 0 and w["overridden"] == [] and w["load_error"] is None
            assert w["values"] == {"tts_voice": None, "voice_commands": False, "inhibit": "suspend", "light_model": None}
            assert [g["id"] for g in w["voices"]] == ["Ngọc Huyền", "Hải Đăng"] and w["inhibit_supported"] is True
            r = await dat(p, "a1", 0, tts_voice="Hải Đăng", voice_commands=True)
            assert r["ok"] is True and r["settings"]["revision"] == 1
            assert r["settings"]["applied"] == {"tts_voice": "now", "voice_commands": "now"}
            s = next(iter(hub.sessions.values()))
            assert s.voice.tts_voice == "Hải Đăng" and s.brain.voice_commands is True
            # file 0600, chỉ các khoá đã ghi đè, không có key/đường dẫn key
            assert stat.S_IMODE(os.stat(f).st_mode) == 0o600
            assert json.loads(f.read_text()) == {"version": 1, "values": {"tts_voice": "Hải Đăng", "voice_commands": True}}
            # đổi chế độ chặn ngủ lúc chạy → keep_awake theo chế độ mới; false → không chặn
            r = await dat(p, "a2", 1, inhibit="idle+suspend")
            # keep_awake gửi trước settings_result (đổi chặn xong mới trả kết quả)
            assert r["ok"] and ka_cuoi(p) == {"type": "keep_awake", "active": True, "mode": "idle+suspend", "supported": True}
            r = await dat(p, "a3", 2, inhibit=False)
            assert r["ok"] and ka_cuoi(p) == {"type": "keep_awake", "active": False, "mode": None, "supported": False}
            assert not hub.inhibitor.active
            # về mặc định của config: xoá khoá khỏi file
            r = await dat(p, "a4", 3, voice_commands=None, tts_voice=None)
            assert r["settings"]["overridden"] == ["inhibit"] and r["settings"]["values"]["voice_commands"] is False
            assert s.voice.tts_voice is None
            # giá trị bằng mặc định cũng không ghi đè
            r = await dat(p, "a5", 4, inhibit="suspend")
            assert r["settings"]["overridden"] == [] and json.loads(f.read_text())["values"] == {}
    with run_server(settings_path=f, **CMD) as (port, app):
        run(t(port, app))

    # khởi động lại: chế độ đã lưu được áp ngay
    f.write_text(json.dumps({"version": 1, "values": {"inhibit": False, "tts_voice": "Ngọc Huyền"}}))
    os.chmod(f, 0o600)

    async def t2(port, app):
        async with page(port) as p:
            w = await p.hello()
            assert w["keep_awake"]["supported"] is False and w["settings"]["values"]["inhibit"] is False
            assert w["settings"]["applied"] == {"tts_voice": "now"}
            assert next(iter(app.state.hub.sessions.values())).voice.tts_voice == "Ngọc Huyền"
    with run_server(settings_path=f, **CMD) as (port, app):
        run(t2(port, app))


def test_tu_choi_sai_va_xung_dot(tmp_path):
    f = tmp_path / "settings.json"

    async def t(port):
        async with page(port) as p:
            await p.hello()
            for rid, ch, code in [("b1", {"api_key": "x"}, "invalid"), ("b2", {"tts_voice": "khong_co"}, "invalid"),
                                  ("b3", {"inhibit": "idle"}, "invalid"), ("b4", {"voice_commands": "true"}, "invalid"),
                                  ("b5", {}, "invalid")]:
                await p.send({"type": "settings_set", "request_id": rid, "expected_revision": 0, "changes": ch})
                r = await kq(p, rid)
                assert r["ok"] is False and r["code"] == code, (rid, r)
            r = await dat(p, "b6", 7, voice_commands=True)
            assert r["code"] == "conflict" and r["settings"]["revision"] == 0
            await p.send({"type": "settings_set", "request_id": "x" * 65, "expected_revision": 0, "changes": {}})
            assert (await p.until_type("notice"))["code"] == "bad_packet"
            assert not f.exists()                       # không lưu gì khi sai
    with run_server(settings_path=f, **CMD) as (port, _):
        run(t(port))


def test_hook_chua_co_thi_pending(tmp_path):
    """Brain/voice thật chưa có apply_settings: đã lưu nhưng báo pending, không giả là đã áp; không có danh sách giọng."""
    vf, bf = fake_factories(speed=20.0)

    def vf2(hooks):
        v = vf(hooks)
        v.voice_catalog = lambda: []        # chuỗi không có VieNeu: như chưa có danh sách
        v.apply_settings = None
        return v

    def bf2(ctx, voice):
        b = bf(ctx, voice)
        b.apply_settings = None
        return b

    async def t(port):
        async with page(port) as p:
            w = (await p.hello())["settings"]
            assert w["voices"] is None
            r = await dat(p, "c1", 0, voice_commands=True)
            assert r["ok"] is True and r["settings"]["applied"] == {"voice_commands": "pending"}
            r = await dat(p, "c2", 1, tts_voice="Ngọc Huyền")
            assert r["code"] == "unsupported"
    with run_server(voice_factory=vf2, brain_factory=bf2, settings_path=tmp_path / "s.json") as (port, _):
        run(t(port))


def test_file_khong_an_toan_hoac_sai_thi_bo_qua(tmp_path):
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"version": 1, "values": {"voice_commands": True}}))
    os.chmod(f, 0o644)
    s = SettingsStore(f)
    s.load()
    assert s.values == {} and s.load_error == "unsafe"
    os.chmod(f, 0o600)
    f.write_text('{"version": 1, "values": {"api_key": "sk-x"}}')
    s.load()
    assert s.values == {} and s.load_error == "invalid"
    that = tmp_path / "that.json"
    that.write_text(json.dumps({"version": 1, "values": {"voice_commands": True}}))
    os.chmod(that, 0o600)
    link = tmp_path / "link.json"
    link.symlink_to(that)
    s = SettingsStore(link)
    s.load()
    assert s.values == {} and s.load_error == "unreadable"
    s = SettingsStore(that)
    s.load()
    assert s.values == {"voice_commands": True} and s.load_error is None
    asyncio.run(asyncio.sleep(0))


def test_brain_that_apply_settings(tmp_path):
    """T5.24 với BrainSession thật (provider giả, ledger tạm): có hook apply_settings thì 'now' và policy riêng phiên."""
    from server.brain.session import BrainSession

    from .test_brain_that import brain_that
    co_hook = hasattr(BrainSession, "apply_settings")

    async def t(port, app):
        async with page(port) as p:
            await p.hello()
            r = await dat(p, "d1", 0, voice_commands=True)
            assert r["ok"] is True
            assert r["settings"]["applied"]["voice_commands"] == ("now" if co_hook else "pending")
            if co_hook:
                # brain áp từ lượt mới (giữ lượt đang nói/soạn): gửi một lượt rồi mới kiểm
                s = next(iter(app.state.hub.sessions.values()))
                assert s.brain.policy.voice_commands is False
                await p.send({"type": "text_in", "text": "xin chào"})
                for _ in range(50):
                    if s.brain.policy.voice_commands:
                        break
                    await asyncio.sleep(0.05)
                assert s.brain.policy.voice_commands is True
                assert app.state.hub.brain_factory.config.session_policy.voice_commands is False   # không sửa policy chung
    with run_server(speed=5.0, brain_factory=brain_that(tmp_path), settings_path=tmp_path / "s.json") as (port, app):
        run(t(port, app))


def test_cau_chu_loi_de_hieu(tmp_path):
    """T5.25 / ui-copy 16: lỗi cài đặt và gói sai không lộ khoá hay giao thức."""
    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "settings_set", "request_id": "e1", "expected_revision": 0, "changes": {"api_key": "x"}})
            r = await kq(p, "e1")
            assert r["message"] == "Lựa chọn cài đặt chưa hợp lệ. Chọn lại rồi lưu."
            await p.send({"type": "settings_set", "request_id": "e2", "expected_revision": 0, "changes": {"tts_voice": "khong_co"}})
            assert (await kq(p, "e2"))["message"] == "Giọng này không có trong danh sách. Chọn lại giọng."
            await p.send({"type": "controls", "vision": "lung_tung"})
            n = await p.until_type("notice", code="bad_packet")
            assert n["message"] == "Dữ liệu gửi chưa hợp lệ. Thử lại thao tác vừa rồi."
        async with page(port) as p:     # notice cùng mã giới hạn 1 lần / 5 s mỗi kết nối: dùng kết nối mới
            await p.hello()
            await p.send({"type": "text_in", "text": "   "})
            assert (await p.until_type("notice", message="Chưa có câu hỏi để gửi."))["code"] == "bad_packet"
    with run_server(settings_path=tmp_path / "s.json", **CMD) as (port, _):
        run(t(port))



def test_chon_model_luot_thuong(tmp_path):
    """T4.88 / L-48: model lượt thường qua settings_set. Danh sách và tiền ước tính lấy từ brain (FakeBrain: số giả);
    model chưa dùng được (thiếu key/giá) thì từ chối kèm lý do; brain áp từ lượt mới."""
    f = tmp_path / "s.json"

    async def t(port, app):
        async with page(port) as p:
            w = (await p.hello())["settings"]
            ms = {m["id"]: m for m in w["models"]}
            assert list(ms) == ["claude-haiku-4-5-20251001", "claude-sonnet-5-5", "claude-haiku-5-5"]
            assert ms["claude-sonnet-5-5"]["est_vnd_per_turn"] == 19.0 and ms["claude-haiku-5-5"]["available"] is False
            assert ms["claude-haiku-5-5"]["reason"] == "no_key" and ms["claude-haiku-5-5"]["est_vnd_per_turn"] is None
            r = await dat(p, "m1", 0, light_model="claude-sonnet-5-5")
            assert r["ok"] and r["settings"]["applied"]["light_model"] == "now"
            assert next(iter(app.state.hub.sessions.values())).brain.light_model == "claude-sonnet-5-5"
            assert json.loads(f.read_text())["values"] == {"light_model": "claude-sonnet-5-5"}
            r = await dat(p, "m2", 1, light_model="claude-haiku-5-5")
            assert r["code"] == "invalid" and r["message"] == "Model này chưa dùng được. Chọn model khác."
            r = await dat(p, "m3", 1, light_model="gpt-4o")
            assert r["code"] == "invalid" and r["message"] == "Model này không có trong danh sách. Chọn lại model."
            r = await dat(p, "m4", 1, light_model=None)          # về mặc định của config
            assert r["ok"] and r["settings"]["overridden"] == []
    with run_server(settings_path=f, **CMD) as (port, app):
        run(t(port, app))

    def bf2(ctx, voice):                                      # brain chưa có hook model_catalog
        b = fake_factories(speed=20.0)[1](ctx, voice)
        b.model_catalog = None
        return b

    async def t2(port):
        async with page(port) as p:
            assert (await p.hello())["settings"]["models"] is None
            r = await dat(p, "m5", 0, light_model="claude-sonnet-5-5")
            assert r["code"] == "unsupported"
    with run_server(brain_factory=bf2, settings_path=tmp_path / "s2.json") as (port, _):
        run(t2(port))


def test_brain_that_chon_model(tmp_path):
    """T4.88 với BrainSession thật (provider giả, ledger tạm): có hook model_catalog thì welcome.settings.models đúng
    shape, chọn model available được áp từ lượt mới; chưa có hook thì models = None (trang ẩn ô chọn)."""
    from server.brain.session import BrainSession

    from .test_brain_that import brain_that
    co_hook = hasattr(BrainSession, "model_catalog")

    async def t(port, app):
        async with page(port) as p:
            ms = (await p.hello())["settings"]["models"]
            if not co_hook:
                assert ms is None
                return
            assert ms and all(set(m) == {"id", "name", "available", "reason", "est_vnd_per_turn"} for m in ms)
            for m in ms:
                assert (m["reason"] is None) == m["available"], m          # chưa dùng được thì phải có lý do
                assert m["est_vnd_per_turn"] is None or m["est_vnd_per_turn"] > 0
            chon = next((m for m in ms if m["available"] and m["id"] != app.state.hub.mac_dinh.get("light_model")), None)
            if chon:
                r = await dat(p, "b1", 0, light_model=chon["id"])
                assert r["ok"] is True and r["settings"]["applied"]["light_model"] == "now", r
            khong = next((m for m in ms if not m["available"]), None)
            if khong:
                r = await dat(p, "b2", r["settings"]["revision"] if chon else 0, light_model=khong["id"])
                assert r["code"] == "invalid"
    with run_server(speed=5.0, brain_factory=brain_that(tmp_path), settings_path=tmp_path / "s.json") as (port, app):
        run(t(port, app))
