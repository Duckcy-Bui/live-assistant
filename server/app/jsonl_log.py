"""Ghi JSONL theo ngày cho log của tầng /ws (T5.50 turns, T5.56 health): data/logs/<tên>-<YYYY-MM-DD>.jsonl, ngày theo
giờ máy lúc ghi, file 0600, thư mục 0700, chỉ append (một os.write mỗi dòng). Lỗi ghi chỉ cảnh báo một lần, không bao
giờ ném lỗi ra ngoài."""
from __future__ import annotations

import json
import logging
import math
import os
import time
from pathlib import Path
from typing import Any

log = logging.getLogger("la.app")


def sach(x: Any) -> Any:
    """Số không hữu hạn (NaN/inf) thành null để mỗi dòng là JSON hợp lệ."""
    if isinstance(x, float) and not math.isfinite(x):
        return None
    if isinstance(x, dict):
        return {k: sach(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [sach(v) for v in x]
    return x


class JsonlLog:
    def __init__(self, folder: Path, name: str):
        self.folder = Path(folder)
        self.name = name
        self._warned = False

    def path_for(self, day: str | None = None) -> Path:
        return self.folder / f"{self.name}-{day or time.strftime('%Y-%m-%d')}.jsonl"

    def append(self, rec: dict) -> bool:
        """True khi dòng đã ghi đủ vào file. Lỗi (đầy đĩa, quyền, mất thư mục) trả False, không ném lỗi.
        File có sẵn với quyền lỏng hơn 0600 được chmod lại về 0600 (review la-voice T5.65)."""
        try:
            line = (json.dumps(sach(rec), ensure_ascii=False, allow_nan=False, default=str) + "\n").encode()
            self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(self.path_for(), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                if os.fstat(fd).st_mode & 0o077:
                    os.fchmod(fd, 0o600)
                if os.write(fd, line) != len(line):
                    raise OSError("ghi thiếu")
            finally:
                os.close(fd)
            return True
        except Exception as e:  # không bao giờ làm hỏng đường chạy chính
            if not self._warned:
                log.warning("không ghi được log %s: %s", self.name, type(e).__name__)
                self._warned = True
            return False
