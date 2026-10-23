"""T5.50: log từng lượt cho QA (R1-A..R3-J): mỗi `assistant_done` và `cost` brain gửi trang thì ghi một dòng JSONL vào
data/logs/turns-<YYYY-MM-DD>.jsonl (ngày giờ máy, quyền 0600, chỉ append).

Không ghi chữ của người dùng hay trợ lý, không ghi ảnh: `assistant_done` chỉ lấy các khoá trong ASSISTANT_DONE_KEYS;
`cost` lấy nguyên tin trừ `type` và `rows` (rows chỉ có ở tin cost lúc nối lại, trùng các dòng đã ghi).
T5.83: mọi dòng có khoá `acceptance` = nhãn thẻ G2 của lượt {run_id, kind, card_id, auxiliary_id, card_attempt_id,
marker_id} hoặc null (UNMARKED); `v` vẫn là 1.
Ghi lỗi chỉ log cảnh báo, không bao giờ ném lỗi ra ngoài (tin gửi trang không bị ảnh hưởng)."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from . import protocol as P
from .jsonl_log import JsonlLog, sach

log = logging.getLogger("la.app")

SCHEMA = 1
ASSISTANT_DONE_KEYS = ("model", "with_frame", "interrupted", "reason", "answered_by", "timing", "sentences_total",
                       "sentences_played", "deferred", "failed_segs")
LOGGED_TYPES = ("assistant_done", "cost")


def turn_record(session_id: str, msg: dict, turn_timing: dict | None, at_ms: float | None = None,
                acceptance: dict | None = None) -> dict | None:
    """Một dòng log (dict) cho tin brain → trang; tin không cần ghi thì None.
    T5.83: `acceptance` là nhãn thẻ G2 đã chụp lúc speech_start của lượt (null = UNMARKED); khoá luôn có."""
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
    rec["acceptance"] = dict(acceptance) if isinstance(acceptance, dict) and isinstance(rec["turn"], int) else None
    return sach(rec)


class TurnLog(JsonlLog):
    def __init__(self, folder: Path):
        super().__init__(folder, "turns")

    def write(self, session_id: str, msg: dict, turn_timing: dict | None, acceptance: dict | None = None) -> None:
        try:
            rec = turn_record(session_id, msg, turn_timing, acceptance=acceptance)
        except Exception as e:  # không bao giờ làm hỏng đường gửi trang
            log.warning("không dựng được dòng log lượt: %s", type(e).__name__)
            return
        if rec is not None:
            self.append(rec)
