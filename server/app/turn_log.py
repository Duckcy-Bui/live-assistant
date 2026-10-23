"""T5.50: log từng lượt cho QA (R1-A..R3-J): mỗi `assistant_done` và `cost` brain gửi trang thì ghi một dòng JSONL vào
data/logs/turns-<YYYY-MM-DD>.jsonl (ngày giờ máy, quyền 0600, chỉ append).

Không ghi chữ của người dùng hay trợ lý, không ghi ảnh: `assistant_done` chỉ lấy các khoá trong ASSISTANT_DONE_KEYS;
`cost` lấy nguyên tin trừ `type` và `rows` (rows chỉ có ở tin cost lúc nối lại, trùng các dòng đã ghi).
Ghi lỗi chỉ log cảnh báo, không bao giờ ném lỗi ra ngoài (tin gửi trang không bị ảnh hưởng)."""
from __future__ import annotations

import json
import logging
import math
import os
import time
from pathlib import Path
from typing import Any

from . import protocol as P

log = logging.getLogger("la.app")

SCHEMA = 1
ASSISTANT_DONE_KEYS = ("model", "with_frame", "interrupted", "reason", "answered_by", "timing", "sentences_total",
                       "sentences_played", "deferred", "failed_segs")
LOGGED_TYPES = ("assistant_done", "cost")


def _sach(x: Any) -> Any:
    """Số không hữu hạn (NaN/inf) thành null để mỗi dòng là JSON hợp lệ."""
    if isinstance(x, float) and not math.isfinite(x):
        return None
    if isinstance(x, dict):
        return {k: _sach(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_sach(v) for v in x]
    return x


def turn_record(session_id: str, msg: dict, turn_timing: dict | None, at_ms: float | None = None) -> dict | None:
    """Một dòng log (dict) cho tin brain → trang; tin không cần ghi thì None."""
    t = msg.get("type")
    if t not in LOGGED_TYPES:
        return None
    rec: dict[str, Any] = {"v": SCHEMA, "at_ms": P.now_ms() if at_ms is None else at_ms, "session_id": session_id,
                           "type": t}
    if t == "assistant_done":
        rec["turn"] = msg.get("turn")
        rec.update({k: msg.get(k) for k in ASSISTANT_DONE_KEYS})
    else:
        last = msg.get("last")
        rec["turn"] = last.get("turn") if isinstance(last, dict) else None
        rec["cost"] = {k: v for k, v in msg.items() if k not in ("type", "rows")}
        if isinstance(msg.get("rows"), list):
            rec["cost_rows_n"] = len(msg["rows"])
    rec["turn_timing"] = turn_timing if isinstance(rec["turn"], int) else None
    return _sach(rec)


class TurnLog:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self._warned = False

    def path_for(self, day: str | None = None) -> Path:
        return self.folder / f"turns-{day or time.strftime('%Y-%m-%d')}.jsonl"

    def write(self, session_id: str, msg: dict, turn_timing: dict | None) -> None:
        try:
            rec = turn_record(session_id, msg, turn_timing)
            if rec is None:
                return
            line = (json.dumps(rec, ensure_ascii=False, allow_nan=False, default=str) + "\n").encode()
            self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(self.path_for(), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, line)
            finally:
                os.close(fd)
        except Exception as e:  # không bao giờ làm hỏng đường gửi trang
            if not self._warned:
                log.warning("không ghi được log lượt: %s", type(e).__name__)
                self._warned = True
