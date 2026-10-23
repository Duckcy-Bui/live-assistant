"""T5.56 (GĐ4: dùng thật 3 ngày liền không phải khởi động lại tay): sự kiện sức khoẻ của tầng /ws vào
data/logs/health-<YYYY-MM-DD>.jsonl (0600, append; cách ghi như turns, xem jsonl_log.py).

Mỗi dòng: {"v": 1, "at_ms", "event", "pid", "run_id", ...trường của sự kiện}. T5.61: `run_id` định danh một lần chạy
máy chủ (pid có thể dùng lại sau khi khởi động lại máy); `server_start` có `boot_id` của nhân Linux để phân biệt máy
khởi động lại với tiến trình chết; `heartbeat` mỗi `heartbeat_s` giây để biết tiến trình chết lúc nào. Không ghi chữ hội thoại, ảnh hay nội dung lỗi;
lỗi chỉ ghi loại (tên class) và chỗ xảy ra. Tổng hợp theo ngày: `python -m server.app.health_report`."""
from __future__ import annotations

import os
import subprocess
import uuid
from pathlib import Path

from . import protocol as P
from .jsonl_log import JsonlLog

SCHEMA = 1
EVENTS = ("server_start", "server_stop", "heartbeat", "ws_connect", "ws_reconnect", "ws_disconnect", "session_start",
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


HEARTBEAT_S = 60.0
BOOT_ID_PATH = Path("/proc/sys/kernel/random/boot_id")


def boot_id(path: Path = BOOT_ID_PATH) -> str | None:
    """Mã lần khởi động máy của nhân Linux (đổi sau mỗi lần bật máy); đọc không được thì None."""
    try:
        return path.read_text().strip() or None
    except OSError:
        return None


class HealthLog(JsonlLog):
    def __init__(self, folder: Path, heartbeat_s: float = HEARTBEAT_S):
        super().__init__(folder, "health")
        self.pid = os.getpid()
        self.run_id = uuid.uuid4().hex[:12]
        self.heartbeat_s = heartbeat_s

    def event(self, event: str, **fields) -> None:
        self.append({"v": SCHEMA, "at_ms": P.now_ms(), "event": event, "pid": self.pid, "run_id": self.run_id,
                     **fields})
