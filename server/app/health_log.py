"""T5.56 (GĐ4: dùng thật 3 ngày liền không phải khởi động lại tay): sự kiện sức khoẻ của tầng /ws vào
data/logs/health-<YYYY-MM-DD>.jsonl (0600, append; cách ghi như turns, xem jsonl_log.py).

Mỗi dòng: {"v": 1, "at_ms", "event", "pid", ...trường của sự kiện}. Không ghi chữ hội thoại, ảnh hay nội dung lỗi;
lỗi chỉ ghi loại (tên class) và chỗ xảy ra. Tổng hợp theo ngày: `python -m server.app.health_report`."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import protocol as P
from .jsonl_log import JsonlLog

SCHEMA = 1
EVENTS = ("server_start", "server_stop", "ws_connect", "ws_reconnect", "ws_disconnect", "session_start",
          "session_stop", "session_resume", "session_expired", "inhibit_on", "inhibit_off", "budget_80",
          "budget_100", "app_error")


def git_commit(repo: Path) -> str | None:
    """Commit đang chạy (rút gọn); không có git hoặc lỗi thì None."""
    try:
        r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                           timeout=2)
        return r.stdout.strip() or None if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


class HealthLog(JsonlLog):
    def __init__(self, folder: Path):
        super().__init__(folder, "health")
        self.pid = os.getpid()

    def event(self, event: str, **fields) -> None:
        self.append({"v": SCHEMA, "at_ms": P.now_ms(), "event": event, "pid": self.pid, **fields})
