"""Chặn máy tự ngủ/khoá màn hình trong lúc phiên bật (L-34, T5.17); tắt phiên thì bỏ chặn.

Dùng gnome-session-inhibit (GNOME tôn trọng cả idle lẫn suspend), không có thì systemd-inhibit.
Chặn = giữ một tiến trình con chạy; bỏ chặn = kết thúc tiến trình đó. Không cần quyền root.
"""
from __future__ import annotations

import asyncio
import logging
import shutil

log = logging.getLogger("la.app")

LY_DO = "Live Assistant: phiên đang bật"


def default_inhibit_cmd() -> list[str] | None:
    if shutil.which("gnome-session-inhibit"):
        return ["gnome-session-inhibit", "--app-id", "live-assistant", "--reason", LY_DO,
                "--inhibit", "idle:suspend", "--inhibit-only"]
    if shutil.which("systemd-inhibit"):
        return ["systemd-inhibit", "--what=idle:sleep", "--who=Live Assistant", f"--why={LY_DO}", "--mode=block",
                "sleep", "infinity"]
    return None


class Inhibitor:
    """acquire()/release() có thể gọi nhiều lần; chỉ giữ tối đa một tiến trình chặn."""

    def __init__(self, cmd: list[str] | None):
        self.cmd = cmd
        self.proc: asyncio.subprocess.Process | None = None

    @property
    def active(self) -> bool:
        return self.proc is not None and self.proc.returncode is None

    async def acquire(self) -> None:
        if self.cmd is None or self.active:
            return
        try:
            self.proc = await asyncio.create_subprocess_exec(*self.cmd, stdin=asyncio.subprocess.DEVNULL,
                                                             stdout=asyncio.subprocess.DEVNULL,
                                                             stderr=asyncio.subprocess.DEVNULL)
            log.info("Bật chặn ngủ/khoá (%s)", self.cmd[0])
        except OSError as e:
            log.warning("Không bật được chặn ngủ/khoá: %s", type(e).__name__)
            self.proc = None

    async def release(self) -> None:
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
