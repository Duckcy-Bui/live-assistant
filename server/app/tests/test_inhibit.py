"""T5.17 (L-34): chặn ngủ/khoá khi có phiên bật, bỏ chặn khi dừng/hết hạn. Lệnh giả, không đụng phiên GNOME thật."""
import asyncio
import sys
import time

from server.app.inhibit import Inhibitor, default_inhibit_cmd

from .conftest import page, run_server
from .test_ws import run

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
    async def t(port, app):
        hub = app.state.hub
        async with page(port) as p:
            await p.hello()
            await asyncio.sleep(0.2)
            assert hub.inhibitor.active, "phiên bật phải chặn ngủ/khoá"
            await p.send({"type": "session_stop", "by": "button"})
            await p.until_type("session_stop")
            await asyncio.sleep(0.2)
            assert not hub.inhibitor.active, "dừng phiên phải bỏ chặn"
            await p.send({"type": "session_start", "by": "button", "controls": {"vision": "off", "listen": "on"}})
            await p.until_type("session_start")
            await asyncio.sleep(0.2)
            assert hub.inhibitor.active
        # mất kết nối: phiên vẫn bật (đang chờ nối lại) → vẫn chặn; hết session_ttl_s → bỏ chặn
        await asyncio.sleep(0.3)
        assert hub.inhibitor.active
        t0 = time.monotonic()
        while hub.inhibitor.active and time.monotonic() - t0 < 5:
            await asyncio.sleep(0.1)
        assert not hub.inhibitor.active, "phiên hết hạn phải bỏ chặn"
        async with page(port) as p:
            await p.hello(session="stopped")           # trang mở lại nhưng chưa bấm Bắt đầu: không chặn
            await asyncio.sleep(0.3)
            assert not hub.inhibitor.active
    with run_server(inhibit_cmd=GIA, session_ttl_s=1.0, health_poll_s=0.1) as (port, app):
        run(t(port, app))
