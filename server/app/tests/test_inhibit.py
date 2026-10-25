"""T5.17 (L-34): chặn ngủ/khoá khi có phiên bật, bỏ chặn khi dừng/hết hạn. Lệnh giả, không đụng phiên GNOME thật."""
import asyncio
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from server.app import ws
from server.app.inhibit import Inhibitor, default_inhibit_cmd

from .conftest import page, run_server
from .test_ws import run
from .waits import wait_until

GIA = [sys.executable, "-c", "import time; time.sleep(600)"]


def test_che_do_mac_dinh_chi_chan_ngu_khong_chan_khoa():
    cmd = default_inhibit_cmd()                      # mặc định "suspend" (phương án b)
    assert cmd is None or cmd[0] in ("gnome-session-inhibit", "systemd-inhibit")
    if cmd and cmd[0] == "gnome-session-inhibit":
        assert cmd[cmd.index("--inhibit") + 1] == "suspend" and "--inhibit-only" in cmd
    if cmd and cmd[0] == "systemd-inhibit":
        assert "--what=sleep" in cmd
    ca = default_inhibit_cmd("idle+suspend")          # phương án a: chặn cả tự khoá
    if ca and ca[0] == "gnome-session-inhibit":
        assert ca[ca.index("--inhibit") + 1] == "idle:suspend"
    try:
        default_inhibit_cmd("idle")
    except ValueError:
        pass
    else:
        raise AssertionError("giá trị lạ phải bị từ chối")


def test_inhibitor_bat_tat_nhieu_lan():
    async def t():
        i = Inhibitor(GIA)
        await i.acquire(); p1 = i.proc
        await i.acquire()
        assert i.active and i.proc is p1           # không sinh tiến trình thứ hai
        await i.release()
        assert not i.active and p1.returncode is not None
        await i.release()                          # gọi thêm không lỗi
        await Inhibitor(None).acquire()            # tắt chặn: không làm gì
    asyncio.run(t())


def test_phien_bat_thi_chan_dung_thi_bo_het_han_thi_bo():
    # Chỉ clock của Hub giả; asyncio/Inhibitor vẫn dùng clock thật để chờ I/O.
    now = [time.monotonic()]

    async def t(port, app):
        hub = app.state.hub
        async with page(port) as p:
            await p.hello()
            await wait_until(lambda: hub.inhibitor.active, why="phiên bật chưa giữ inhibitor")
            assert hub.inhibitor.active, "phiên bật phải chặn ngủ/khoá"
            await p.send({"type": "session_stop", "by": "button"})
            await p.until_type("session_stop")
            await wait_until(lambda: not hub.inhibitor.active, why="dừng chưa nhả inhibitor")
            assert not hub.inhibitor.active, "dừng phiên phải bỏ chặn"
            await p.send({"type": "session_start", "by": "button", "controls": {"vision": "off", "listen": "on"}})
            await p.until_type("session_start")
            await wait_until(lambda: hub.inhibitor.active, why="bật lại chưa xác nhận inhibitor")
            assert hub.inhibitor.active
        # mất kết nối: phiên vẫn bật (đang chờ nối lại) → vẫn chặn; hết session_ttl_s → bỏ chặn
        await wait_until(lambda: all(s.conn is None for s in hub.sessions.values()), why="chưa detach kết nối")
        assert hub.inhibitor.active

        async def gc_checkpoints():
            # Chạy trên loop của server, không đổi session từ thread client.
            session, = hub.sessions.values()
            assert session.active and session.conn is None and session.detached_mono is not None
            ttl = hub.cfg.session_ttl_s
            now[0] = time.monotonic()               # ghim lại mốc trước hai checkpoint
            session.detached_mono = now[0] - ttl / 2
            await hub._gc()                         # tuổi 0,5 TTL: chưa được nhả
            assert hub.sessions.get(session.id) is session and session.active
            assert hub.inhibitor.active, "GC trước TTL phải giữ inhibitor"
            now[0] += ttl
            await hub._gc()                         # tuổi 1,5 TTL: phải hết hạn
            assert session.id not in hub.sessions
            assert not hub.inhibitor.active, "GC sau TTL phải nhả inhibitor"

        await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(gc_checkpoints(), app.state.loop))
        assert not hub.inhibitor.active, "phiên hết hạn phải bỏ chặn"
        async with page(port) as p:
            await p.hello(session="stopped")           # trang mở lại nhưng chưa bấm Bắt đầu: không chặn
            assert not hub.inhibitor.active
    with patch.object(ws, "time", SimpleNamespace(monotonic=lambda: now[0])):
        with run_server(inhibit_cmd=GIA, session_ttl_s=1.0, health_poll_s=0.1) as (port, app):
            run(t(port, app))


def test_keep_awake_bao_trang_chi_khi_da_xac_nhan():
    async def t(port):
        async with page(port) as p:
            w = await p.hello()
            assert w["keep_awake"] == {"active": True, "mode": "suspend", "supported": True}
            await p.send({"type": "session_stop", "by": "button"})
            ka = await p.until_type("keep_awake")
            assert ka["active"] is False and ka["supported"] is True
            await p.send({"type": "session_start", "by": "button", "controls": {"vision": "off", "listen": "on"}})
            assert (await p.until_type("keep_awake", active=True))["supported"] is True
    with run_server(inhibit_cmd=GIA, inhibit_mode="suspend") as (port, _):
        run(t(port))


def test_keep_awake_lenh_thoat_ngay_la_chua_giu_duoc():
    async def t(port):
        async with page(port) as p:
            w = await p.hello()
            assert w["keep_awake"] == {"active": False, "mode": "suspend", "supported": True}
            await p.send({"type": "session_start", "by": "button", "controls": {"vision": "off", "listen": "on"}})
            assert (await p.until_type("keep_awake"))["active"] is False   # vẫn báo (force) để trang thôi chờ
    with run_server(inhibit_cmd=[sys.executable, "-c", "pass"], inhibit_mode="suspend") as (port, _):
        run(t(port))


def test_keep_awake_tat_trong_cau_hinh():
    async def t(port):
        async with page(port) as p:
            assert (await p.hello())["keep_awake"] == {"active": False, "mode": None, "supported": False}
    with run_server() as (port, _):
        run(t(port))


def test_jpeg_quality_sai_la_loi_cau_hinh(tmp_path):
    """T4.39: [app].jpeg_quality ngoài 0.5–1.0 → mã 2 trước khi mở cổng."""
    import subprocess
    from pathlib import Path
    cfg = tmp_path / "config.toml"
    cfg.write_text('[app]\nhost = "127.0.0.1"\nport = 8795\ninhibit = false\njpeg_quality = 70\n'
                   'turn_log_dir = ""\nhealth_log_dir = ""\ntrial_log_dir = ""\n')   # T5.56: không ghi lẫn data/logs nếu lỡ chạy tới lifespan
    r = subprocess.run([sys.executable, "-m", "server.app", "--config", str(cfg), "--fake"],
                       cwd=Path(__file__).resolve().parents[3], capture_output=True, text=True, timeout=30)
    assert r.returncode == 2 and "jpeg_quality" in r.stderr


def test_max_edge_sai_la_loi_cau_hinh(tmp_path):
    """T4.73: [app].max_edge ngoài 640–1456 (vd 1568 vượt mức Standard của Haiku 4.5) → mã 2 trước khi mở cổng."""
    import subprocess
    from pathlib import Path
    for gia_tri in ("1568", "1280.0", "true"):
        cfg = tmp_path / "config.toml"
        cfg.write_text(f'[app]\nhost = "127.0.0.1"\nport = 8795\ninhibit = false\nmax_edge = {gia_tri}\n'
                       'turn_log_dir = ""\nhealth_log_dir = ""\ntrial_log_dir = ""\n')
        r = subprocess.run([sys.executable, "-m", "server.app", "--config", str(cfg), "--fake"],
                           cwd=Path(__file__).resolve().parents[3], capture_output=True, text=True, timeout=30,
                           env={**__import__("os").environ, "CUDA_VISIBLE_DEVICES": ""})
        assert r.returncode == 2 and "max_edge" in r.stderr, (gia_tri, r.returncode)
