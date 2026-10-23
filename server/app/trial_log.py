"""T5.65 (GĐ4, docs/spec/g4-acceptance-method.md mục 4): nhật ký dùng thử do chủ dự án tự bấm trên trang.

data/logs/trial-<YYYY-MM-DD>.jsonl (0600, append; cách ghi như health/turns, xem jsonl_log.py). Mỗi dòng:
{"v": 1, "at_ms", "event", "session_id", ...}. `event`:
- `use_start` / `use_stop`: bắt đầu / nghỉ dùng thật (khoảng dùng thật do người dùng xác nhận, không suy từ log).
- `rescue` {rescue, note}: một lần cứu tay; `rescue` thuộc RESCUE_KINDS.
- `rescue_none` {note}: người dùng xác nhận "hôm nay chưa phải cứu tay" sau khi đã kiểm (mục 4.4: 0 phải là 0 đã kiểm).
- `incident` {note}: ghi chú sự cố ngắn.
Chỉ ghi chữ người dùng tự gõ vào ô ghi chú (tối đa NOTE_MAX ký tự); không ghi chữ hội thoại, ảnh hay âm thanh.
"""
from __future__ import annotations

import json
import math
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from . import protocol as P
from .jsonl_log import JsonlLog

SCHEMA = 1
NOTE_MAX = 300
# Nhóm theo mục 4: khởi động lại tay (manual_restart) tách với can thiệp tay khác.
RESCUE_KINDS = {"ctrl_c": "manual_restart", "restart_service": "manual_restart", "reboot": "manual_restart",
                "reload_page": "other", "reopen_firefox": "other", "other": "other"}
EVENTS = ("use_start", "use_stop", "rescue", "rescue_none", "incident")


# Ký tự định dạng hướng chữ (bidi) có thể làm đảo thứ tự khi đọc log: bỏ. Các ký tự định dạng khác (vd ZWJ trong
# emoji, ZWNJ) giữ nguyên.
_BIDI = set("\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u061c")


def clean_note(x) -> str | None:
    """Ghi chú người dùng gõ: chuẩn hoá NFC, bỏ ký tự điều khiển/ngắt dòng/bidi (giữ ZWJ), gộp khoảng trắng, cắt
    NOTE_MAX ký tự mà không cắt giữa một chữ có dấu hay cụm emoji; rỗng thì None."""
    if not isinstance(x, str):
        return None
    s = unicodedata.normalize("NFC", x)
    s = "".join(" " if c in _BIDI or unicodedata.category(c) in ("Cc", "Cs", "Co", "Cn", "Zl", "Zp") else c for c in s)
    s = " ".join(s.split())
    if len(s) > NOTE_MAX:
        cat = NOTE_MAX
        # lùi về đầu cụm: không để dấu kết hợp/biến thể đứng đầu phần bỏ, không cắt ngay sau ZWJ
        while cat > 0 and (unicodedata.category(s[cat])[0] == "M" or s[cat] == "\u200d" or s[cat - 1] == "\u200d"):
            cat -= 1
        s = s[:cat].rstrip()
    return s or None


def record_from_msg(msg: dict) -> tuple[dict | None, str | None]:
    """Tin `trial_event` của trang → (bản ghi, None) hoặc (None, câu lỗi)."""
    kind = msg.get("kind")
    if kind not in EVENTS:
        return None, "Chưa ghi được thao tác này. Tải lại trang rồi thử lại."
    rec: dict = {"event": kind}
    note = clean_note(msg.get("note"))
    if kind == "rescue":
        if msg.get("rescue") not in RESCUE_KINDS:
            return None, "Chọn cách đã cứu app trước khi ghi."
        rec["rescue"] = msg["rescue"]
    if kind == "incident" and not note:
        return None, "Nhập vài chữ mô tả sự cố."
    if kind in ("rescue", "rescue_none", "incident") and note:
        rec["note"] = note
    return rec, None


class TrialLog(JsonlLog):
    def __init__(self, folder: Path):
        super().__init__(folder, "trial")

    def event(self, rec: dict, session_id: str | None) -> bool:
        """True khi dòng đã ghi thật vào file."""
        return self.append({"v": SCHEMA, "at_ms": P.now_ms(), **rec, "session_id": session_id})


# ---------- đọc và tính (dùng chung cho trang và health_report) ----------

def _so(x) -> bool:
    return type(x) in (int, float) and math.isfinite(x)


def read_trial(folder: Path) -> tuple[list[dict], dict[str, int]]:
    """Mọi dòng hợp lệ của trial-*.jsonl theo THỨ TỰ GHI (tên file theo ngày, rồi số dòng), không sắp lại theo at_ms:
    đồng hồ máy lùi (NTP, chỉnh tay) không làm đảo Bắt đầu/Nghỉ (review la-voice T5.65). Số dòng hỏng theo ngày."""
    events, bad = [], {}
    for f in sorted(Path(folder).glob("trial-*.jsonl")):
        n = 0
        for line in f.read_bytes().splitlines(keepends=True):
            try:
                e = json.loads(line) if line.endswith(b"\n") else None
            except (ValueError, RecursionError):
                e = None
            if isinstance(e, dict) and type(e.get("v")) is int and e["v"] == 1 and e.get("event") in EVENTS \
                    and _so(e.get("at_ms")) and (e["event"] != "rescue" or e.get("rescue") in RESCUE_KINDS):
                events.append(e)
            else:
                n += 1
        bad[f.stem.removeprefix("trial-")] = n
    return events, bad


# Mốc chặn khoảng quên bấm Nghỉ trong health-*.jsonl (T5.56). server_start cũng là mốc: lần chạy trước đó đã hết
# (dừng sạch hoặc chết). health_report.stop_marks thêm lúc lần chạy chết/mất nhịp (sự kiện cuối của nó).
STOP_EVENTS = ("server_stop", "session_stop", "session_expired", "server_start")


def read_stop_marks(folder: Path) -> list[float]:
    """Mốc chặn tối thiểu đọc thẳng từ health-*.jsonl (không cần dựng dòng thời gian)."""
    marks = []
    for f in sorted(Path(folder).glob("health-*.jsonl")):
        for line in f.read_bytes().splitlines(keepends=True):
            try:
                e = json.loads(line) if line.endswith(b"\n") else None
            except (ValueError, RecursionError):
                continue
            if isinstance(e, dict) and e.get("event") in STOP_EVENTS and _so(e.get("at_ms")):
                marks.append(float(e["at_ms"]))
    return sorted(marks)


def use_intervals(events: list[dict], open_end_ms: float | None,
                  stops: list[float] = ()) -> list[tuple[float, float, str]]:
    """Khoảng dùng thật (start, end, kind), theo thứ tự ghi. kind: `closed` (có Nghỉ), `cut` (quên Nghỉ, chặn ở mốc
    phiên/máy chủ dừng đầu tiên sau Bắt đầu — `stops`), `open` (quên Nghỉ, chưa có mốc dừng: tới open_end_ms; None thì
    không tính). Bắt đầu lặp lại khi đang dùng thì giữ mốc đầu, trừ khi giữa hai lần có mốc dừng (khoảng cũ bị chặn,
    mở khoảng mới). Nghỉ khi không dùng thì bỏ qua. Đồng hồ lùi (end < start) cho khoảng rỗng, không âm."""
    out, bat_dau = [], None

    def chan(sau: float, truoc: float | None) -> float | None:
        return next((m for m in stops if m > sau and (truoc is None or m <= truoc)), None)

    for e in events:
        at = e["at_ms"]
        if e["event"] == "use_start":
            if bat_dau is not None and (m := chan(bat_dau, at)) is not None:
                out.append((bat_dau, m, "cut"))
                bat_dau = None
            if bat_dau is None:
                bat_dau = at
        elif e["event"] == "use_stop" and bat_dau is not None:
            m = chan(bat_dau, at)
            out.append((bat_dau, m, "cut") if m is not None else (bat_dau, max(at, bat_dau), "closed"))
            bat_dau = None
    if bat_dau is not None:
        m = chan(bat_dau, None)
        if m is not None:
            out.append((bat_dau, m, "cut"))
        elif open_end_ms is not None and open_end_ms > bat_dau:
            out.append((bat_dau, open_end_ms, "open"))
    return out


def day_bounds(day: str) -> tuple[float, float]:
    d0 = datetime.strptime(day, "%Y-%m-%d")
    return d0.timestamp() * 1000, (d0 + timedelta(days=1)).timestamp() * 1000


def day_summary(events: list[dict], day: str, open_end_ms: float | None, stops: list[float] = ()) -> dict:
    """Số của một ngày: phút dùng thật (hợp các khoảng, cắt theo ngày, không trùng), cứu tay theo loại/nhóm, đã kiểm 0
    lần cứu tay chưa, sự cố. Ghi chú giữ nguyên chữ người dùng gõ. `unconfirmed`: các khoảng quên bấm Nghỉ có phần
    trong ngày (kind open/cut, start, end) để báo cáo in giờ bắt đầu và yêu cầu xác nhận."""
    d0, d1 = day_bounds(day)
    ivs = use_intervals(events, open_end_ms, stops)
    doan = sorted((max(a, d0), min(b, d1)) for a, b, _k in ivs if b > d0 and a < d1 and b > a)
    hop: list[list[float]] = []
    for a, b in doan:
        if hop and a <= hop[-1][1]:
            hop[-1][1] = max(hop[-1][1], b)
        else:
            hop.append([a, b])
    trong = [e for e in events if d0 <= e["at_ms"] < d1]
    cuu = [e for e in trong if e["event"] == "rescue"]
    theo_loai: dict[str, int] = {}
    for e in cuu:
        theo_loai[e["rescue"]] = theo_loai.get(e["rescue"], 0) + 1
    chua_nghi = [{"kind": k, "start_ms": a, "end_ms": b} for a, b, k in ivs if k != "closed" and b > d0 and a < d1]
    return {
        "use_s": round(sum(b - a for a, b in hop) / 1000, 1), "use_intervals": [[a, b] for a, b in hop],
        "use_open": any(x["kind"] == "open" for x in chua_nghi), "unconfirmed": chua_nghi,
        "rescues": len(cuu), "rescues_by_kind": theo_loai,
        "manual_restarts": sum(RESCUE_KINDS[e["rescue"]] == "manual_restart" for e in cuu),
        "other_interventions": sum(RESCUE_KINDS[e["rescue"]] == "other" for e in cuu),
        "rescue_none_checked": any(e["event"] == "rescue_none" for e in trong),
        "incidents": [{"at_ms": e["at_ms"], "note": e.get("note")} for e in trong if e["event"] == "incident"],
        "rescue_notes": [{"at_ms": e["at_ms"], "rescue": e["rescue"], "note": e["note"]} for e in cuu if e.get("note")],
    }


def page_state(folder: Path | None, now_ms: float | None = None, stops: list[float] | None = None) -> dict | None:
    """Trạng thái cho trang: đang dùng thật từ lúc nào, số hôm nay (giờ máy). None nếu không ghi nhật ký dùng thử.
    Khoảng quên Nghỉ đã bị chặn ở mốc dừng thì không còn là "đang dùng". Máy chủ dùng
    health_report.trial_page_state để có cùng mốc chặn với báo cáo; stops=None thì đọc mốc tối thiểu."""
    if folder is None:
        return None
    now_ms = time.time() * 1000 if now_ms is None else now_ms
    events, _bad = read_trial(folder)
    stops = read_stop_marks(folder) if stops is None else stops
    mo = [iv for iv in use_intervals(events, now_ms, stops) if iv[2] == "open"]
    hom_nay = day_summary(events, datetime.fromtimestamp(now_ms / 1000).strftime("%Y-%m-%d"), now_ms, stops)
    return {"using": bool(mo), "since_ms": mo[0][0] if mo else None,
            "today": {k: hom_nay[k] for k in ("use_s", "rescues", "manual_restarts", "other_interventions",
                                               "rescue_none_checked")} | {"incidents": len(hom_nay["incidents"])}}
