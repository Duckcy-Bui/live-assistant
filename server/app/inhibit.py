"""Chặn máy tự ngủ (và tuỳ chọn cả tự khoá màn hình) trong lúc phiên bật (L-34, T5.17); tắt phiên thì bỏ chặn.

Dùng gnome-session-inhibit (GNOME tôn trọng cả idle lẫn suspend), không có thì systemd-inhibit.
Chặn = giữ một tiến trình con chạy; bỏ chặn = kết thúc tiến trình đó. Không cần quyền root.
"""
from __future__ import annotations

import asyncio
import logging
import shutil

log = logging.getLogger("la.app")

LY_DO = "Live Assistant: phiên đang bật"
XAC_NHAN_S = 0.3


CHE_DO = ("suspend", "idle+suspend")


def default_inhibit_cmd(che_do: str = "suspend") -> list[str] | None:
    """che_do "suspend" (mặc định, phương án b): chỉ chặn máy tự ngủ; màn hình vẫn tự khoá được.
    "idle+suspend" (phương án a): chặn cả tự ngủ lẫn tự khoá màn hình do không dùng."""
    if che_do not in CHE_DO:
        raise ValueError(f"[app].inhibit phải là false, \"suspend\" hoặc \"idle+suspend\", nhận {che_do!r}")
    ca_idle = che_do == "idle+suspend"
    if shutil.which("gnome-session-inhibit"):
        return ["gnome-session-inhibit", "--app-id", "live-assistant", "--reason", LY_DO,
                "--inhibit", "idle:suspend" if ca_idle else "suspend", "--inhibit-only"]
    if shutil.which("systemd-inhibit"):
        return ["systemd-inhibit", f"--what={'idle:sleep' if ca_idle else 'sleep'}", "--who=Live Assistant",
                f"--why={LY_DO}", "--mode=block", "sleep", "infinity"]
    return None


class Inhibitor:
    """acquire()/release() có thể gọi nhiều lần; chỉ giữ tối đa một tiến trình chặn."""

    def __init__(self, cmd: list[str] | None):
        self.cmd = cmd
        self.proc: asyncio.subprocess.Process | None = None
        self._khoa = asyncio.Lock()     # acquire chờ xác nhận XAC_NHAN_S; không cho release/acquire chen giữa

    @property
    def active(self) -> bool:
        return self.proc is not None and self.proc.returncode is None

    async def acquire(self) -> None:
        async with self._khoa:
            await self._acquire()

    async def release(self) -> None:
        async with self._khoa:
            await self._release()

    async def doi_lenh(self, cmd: list[str] | None) -> None:
        """T5.24: đổi chế độ lúc chạy. Bỏ chặn theo lệnh cũ; Hub gọi update_inhibit để chặn lại theo lệnh mới."""
        async with self._khoa:
            await self._release()
            self.cmd = cmd

    async def _acquire(self) -> None:
        if self.cmd is None or self.active:
            return
        try:
            p = await asyncio.create_subprocess_exec(*self.cmd, stdin=asyncio.subprocess.DEVNULL,
                                                     stdout=asyncio.subprocess.DEVNULL,
                                                     stderr=asyncio.subprocess.DEVNULL)
        except OSError as e:
            log.warning("Không bật được chặn ngủ/khoá: %s", type(e).__name__)
            self.proc = None
            return
        # Chỉ coi là đã chặn khi tiến trình còn sống sau XAC_NHAN_S (vd không có phiên GNOME thì thoát ngay).
        try:
            await asyncio.wait_for(asyncio.shield(p.wait()), XAC_NHAN_S)
        except asyncio.TimeoutError:
            self.proc = p
            log.info("Bật chặn ngủ/khoá (%s)", self.cmd[0])
            return
        log.warning("Chặn ngủ/khoá thoát ngay (mã %s)", p.returncode)
        self.proc = None

    async def _release(self) -> None:
        p, self.proc = self.proc, None
        if p is None or p.returncode is not None:
            return
        p.terminate()
        try:
            await asyncio.wait_for(p.wait(), 3)
        except asyncio.TimeoutError:
            p.kill()
            await p.wait()
        log.info("Bỏ chặn ngủ/khoá")
