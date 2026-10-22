"""T5.4: POST /control cho phím tắt GNOME (bin/la-ctl). Token trong file 600, chặn request từ trình duyệt."""
import logging
import os
import stat
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from server.app.control import TOKEN_HEADER, TokenError, ensure_token

from .conftest import page, run_server
from .test_ws import run

REPO = Path(__file__).resolve().parents[3]


def test_tao_token_quyen_600_va_tu_choi_file_long(tmp_path):
    p = tmp_path / "la" / "control-token"
    t1 = ensure_token(p)
    assert len(t1) >= 32 and ensure_token(p) == t1
    assert stat.S_IMODE(p.stat().st_mode) == 0o600 and stat.S_IMODE(p.parent.stat().st_mode) == 0o700
    os.chmod(p, 0o644)
    with pytest.raises(TokenError) as e:
        ensure_token(p)
    assert t1 not in str(e.value)


@pytest.fixture
def ctl(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="la.app")
    tok_file = tmp_path / "control-token"
    with run_server(speed=5.0, control_token_path=tok_file) as (port, app):
        yield port, app, tok_file.read_text().strip(), tok_file


def post(port, body, headers=None, raw=None):
    with httpx.Client() as c:
        return c.post(f"http://127.0.0.1:{port}/control", json=None if raw else body, content=raw, headers=headers or {})


def test_chan_khong_token_token_sai_origin_host(ctl, caplog):
    port, _, token, _ = ctl
    cmd = {"target": "listen", "action": "toggle"}
    assert post(port, cmd).status_code == 401
    assert post(port, cmd, {TOKEN_HEADER: "sai" * 20}).status_code == 403
    # đúng token nhưng từ trình duyệt (có Origin / Sec-Fetch-Site): vẫn từ chối
    assert post(port, cmd, {TOKEN_HEADER: token, "Origin": f"http://127.0.0.1:{port}"}).status_code == 403
    assert post(port, cmd, {TOKEN_HEADER: token, "Origin": "null"}).status_code == 403
    assert post(port, cmd, {TOKEN_HEADER: token, "Sec-Fetch-Site": "same-origin"}).status_code == 403
    assert post(port, cmd, {TOKEN_HEADER: token, "Host": "attacker.example"}).status_code == 403
    assert post(port, cmd, {TOKEN_HEADER: token}).status_code == 409          # chưa có trang nào mở
    assert post(port, {"target": "listen", "action": "xoa"}, {TOKEN_HEADER: token}).status_code == 400
    assert post(port, None, {TOKEN_HEADER: token}, raw=b"{" * 2000).status_code == 400
    with httpx.Client() as c:
        assert c.get(f"http://127.0.0.1:{port}/control").status_code in (404, 405)   # chỉ nhận POST
    assert token not in caplog.text


def test_lenh_thanh_controls_shortcut_va_nhac_chon_lai(ctl, caplog):
    port, app, token, _ = ctl
    H = {TOKEN_HEADER: token}

    async def t():
        async with page(port) as p:
            await p.hello()
            import asyncio
            loop = asyncio.get_running_loop()
            r = await loop.run_in_executor(None, post, port, {"target": "listen", "action": "toggle"}, H)
            assert r.status_code == 200 and r.json()["controls"]["listen"] == "paused"
            c = await p.until_type("controls")
            assert c["listen"] == "paused" and c["by"] == "shortcut"
            r = await loop.run_in_executor(None, post, port, {"target": "vision", "action": "pause"}, H)
            assert r.json()["controls"]["vision"] == "paused"
            assert (await p.until_type("controls", vision="paused"))["by"] == "shortcut"
            r = await loop.run_in_executor(None, post, port, {"target": "vision", "action": "resume"}, H)
            assert r.json()["controls"]["vision"] == "on"
            r = await loop.run_in_executor(None, post, port, {"target": "rechoose", "action": None}, H)
            assert r.status_code == 200
            assert (await p.until_type("rechoose_request"))["by"] == "shortcut"
            # dừng phiên: phím tắt không bật lại nghe được (L-10: bấm "Bắt đầu")
            await p.send({"type": "session_stop", "by": "button"})
            await p.until_type("session_stop")
            r = await loop.run_in_executor(None, post, port, {"target": "listen", "action": "resume"}, H)
            assert r.status_code == 409
            assert all(token not in str(m) for m in p.got)
    run(t())
    assert token not in caplog.text


def test_vision_khi_chua_chia_se(ctl):
    port, _, token, _ = ctl

    async def t():
        async with page(port) as p:
            await p.hello(sharing={"active": False}, controls={"vision": "off", "listen": "on"})
            import asyncio
            r = await asyncio.get_running_loop().run_in_executor(
                None, post, port, {"target": "vision", "action": "toggle"}, {TOKEN_HEADER: token})
            assert r.status_code == 409 and "chia sẻ" in r.json()["error"]
    run(t())


def test_la_ctl_that(ctl):
    port, _, token, tok_file = ctl

    async def t():
        async with page(port) as p:
            await p.hello()
            import asyncio
            loop = asyncio.get_running_loop()
            env = {**os.environ, "LA_CONTROL_TOKEN_FILE": str(tok_file)}
            chay = lambda *a: subprocess.run([sys.executable, str(REPO / "bin/la-ctl"), "--port", str(port), *a],
                                             capture_output=True, text=True, env=env, timeout=10)
            ok = await loop.run_in_executor(None, chay, "listen", "pause")
            assert ok.returncode == 0 and ok.stdout.strip() == "Nghe: đã tạm dừng", ok
            assert token not in ok.stdout + ok.stderr
            await p.until_type("controls", listen="paused")
            sai = tok_file.parent / "sai-token"
            sai.write_text("x" * 40); os.chmod(sai, 0o600)
            bad = await loop.run_in_executor(None, lambda: subprocess.run(
                [sys.executable, str(REPO / "bin/la-ctl"), "--port", str(port), "--token-file", str(sai), "listen", "resume"],
                capture_output=True, text=True, timeout=10))
            assert bad.returncode == 1 and "Token sai" in bad.stderr
    run(t())


def test_endpoint_tat_khi_khong_cau_hinh_token(server):
    port, _ = server
    assert post(port, {"target": "listen", "action": "toggle"}, {TOKEN_HEADER: "x" * 40}).status_code == 503


# ---------- T5.8: lỗi la-qa tìm (symlink token, target không phải chuỗi) ----------

def test_tu_choi_symlink_token_va_thu_muc(tmp_path):
    that = tmp_path / "that"
    that.mkdir(mode=0o700)
    f = that / "control-token"
    ensure_token(f)
    # file token là symlink tới file 600 hợp lệ → từ chối
    d = tmp_path / "la"
    d.mkdir(mode=0o700)
    (d / "control-token").symlink_to(f)
    with pytest.raises(TokenError, match="symlink"):
        ensure_token(d / "control-token")
    # thư mục chứa là symlink → từ chối
    (tmp_path / "la-link").symlink_to(that)
    with pytest.raises(TokenError, match="symlink"):
        ensure_token(tmp_path / "la-link" / "control-token")
    # thư mục quyền lỏng → từ chối
    os.chmod(that, 0o755)
    with pytest.raises(TokenError, match="700"):
        ensure_token(f)


def test_la_ctl_tu_choi_symlink(tmp_path):
    that = tmp_path / "that"
    that.mkdir(mode=0o700)
    f = that / "control-token"
    ensure_token(f)
    d = tmp_path / "la"
    d.mkdir(mode=0o700)
    (d / "control-token").symlink_to(f)
    r = subprocess.run([sys.executable, str(REPO / "bin/la-ctl"), "--port", "9", "--token-file",
                        str(d / "control-token"), "listen", "toggle"], capture_output=True, text=True, timeout=10)
    assert r.returncode != 0 and "symlink" in r.stderr
    assert f.read_text().strip() not in r.stdout + r.stderr


@pytest.mark.parametrize("body", [{"target": []}, {"target": {}}, {"target": ["listen"], "action": "toggle"},
                                  {"target": "listen", "action": ["toggle"]}, {"target": "listen", "action": {}},
                                  {"target": 1, "action": "toggle"}, [], "listen"])
def test_target_action_khong_phai_chuoi_tra_400(ctl, body):
    port, _, token, _ = ctl
    assert post(port, body, {TOKEN_HEADER: token}).status_code == 400
