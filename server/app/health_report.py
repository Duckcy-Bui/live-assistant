"""T5.56: tổng hợp data/logs/health-<ngày>.jsonl theo ngày (GĐ4: dùng thật 3 ngày liền không phải khởi động lại tay).

    .venv/bin/python -m server.app.health_report                     # hôm nay
    .venv/bin/python -m server.app.health_report --day 2026-10-23 --day 2026-10-24 --json

Chỉ đọc log, không ghi gì. Số liệu mỗi ngày:
- khởi động máy chủ, dừng sạch, khởi động lại không sạch (server_start khi tiến trình trước chưa ghi server_stop);
- kết nối mới, nối lại, lý do mất kết nối;
- số phiên và thời gian phiên bật (phiên còn mở lúc máy chủ khởi động lại/hết log thì tính tới sự kiện cuối của
  tiến trình đó, đánh dấu `cut`);
- lỗi tầng app theo chỗ và loại, giữ máy thức bật/tắt, mức tiền ngày.
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def read_events(path: Path) -> tuple[list[dict], int]:
    """Các dòng hợp lệ (v=1, có event, at_ms) theo thứ tự file, và số dòng bỏ qua (hỏng/dòng cuối chưa đủ)."""
    events, bad = [], 0
    if not path.exists():
        return events, bad
    for line in path.read_bytes().splitlines(keepends=True):
        try:
            e = json.loads(line) if line.endswith(b"\n") else None
        except ValueError:
            e = None
        if isinstance(e, dict) and e.get("v") == 1 and isinstance(e.get("event"), str) \
                and isinstance(e.get("at_ms"), (int, float)):
            events.append(e)
        else:
            bad += 1
    return events, bad


def summarize(events: list[dict]) -> dict:
    starts = stops = unclean = 0
    commits: list[str] = []
    pid_open: set = set()            # tiến trình đã server_start nhưng chưa server_stop
    last_at: dict = {}               # pid → at_ms sự kiện cuối
    conn = Counter()
    reasons = Counter()
    errors = Counter()
    inhibit = Counter()
    budget: list[dict] = []
    open_s: dict[str, dict] = {}     # session_id → {pid, start_at}
    sessions: list[dict] = []

    def dong_phien(sid: str, active_s, how: str, at=None) -> None:
        o = open_s.pop(sid, None)
        if o is None and active_s is None:
            return
        if active_s is None and o is not None and at is not None:
            active_s = round((at - o["start_at"]) / 1000, 1)
        sessions.append({"session_id": sid, "active_s": active_s, "end": how})

    def cat_theo_pid(pid) -> None:
        for sid in [s for s, o in open_s.items() if o["pid"] == pid]:
            dong_phien(sid, None, "cut", last_at.get(pid))

    for e in events:
        ev, pid, at, sid = e["event"], e.get("pid"), e["at_ms"], e.get("session_id")
        if ev == "server_start":
            starts += 1
            for cu in list(pid_open):
                unclean += 1
                cat_theo_pid(cu)
                pid_open.discard(cu)
            pid_open.add(pid)
            if e.get("commit") and e["commit"] not in commits:
                commits.append(e["commit"])
        last_at[pid] = at
        if ev == "server_stop":
            stops += 1
            cat_theo_pid(pid)
            pid_open.discard(pid)
        elif ev in ("ws_connect", "ws_reconnect"):
            conn[ev] += 1
            if e.get("reason"):
                reasons[f"{ev}:{e['reason']}"] += 1
        elif ev == "ws_disconnect":
            reasons[str(e.get("reason"))] += 1
        elif ev == "session_start" and isinstance(sid, str):
            open_s.setdefault(sid, {"pid": pid, "start_at": at})
        elif ev == "session_stop" and isinstance(sid, str):
            dong_phien(sid, e.get("active_s"), str(e.get("by") or "stop"))
        elif ev == "session_expired" and isinstance(sid, str):
            dong_phien(sid, e.get("active_s") if e.get("was_active") else None, "expired", at)
        elif ev == "session_resume":
            conn["session_resume"] += 1
        elif ev in ("inhibit_on", "inhibit_off"):
            inhibit[ev] += 1
        elif ev in ("budget_80", "budget_100"):
            budget.append({"event": ev, "at_ms": at})
        elif ev == "app_error":
            errors[f"{e.get('where')}:{e.get('error')}"] += 1
    for pid in list(pid_open):         # hết log mà tiến trình chưa dừng: phiên còn mở tính tới sự kiện cuối
        cat_theo_pid(pid)
    for sid in list(open_s):
        dong_phien(sid, None, "cut", last_at.get(open_s[sid]["pid"]))
    tong = sum(s["active_s"] for s in sessions if isinstance(s["active_s"], (int, float)))
    return {"server_starts": starts, "server_stops": stops, "unclean_restarts": unclean,
            "still_running": len(pid_open), "commits": commits,
            "ws_connects": conn["ws_connect"], "ws_reconnects": conn["ws_reconnect"],
            "session_resumes": conn["session_resume"], "disconnect_reasons": dict(reasons),
            "sessions": len(sessions), "session_active_s": round(tong, 1), "session_list": sessions,
            "errors": dict(errors), "inhibit": dict(inhibit), "budget": budget}


def report_day(folder: Path, day: str) -> dict:
    events, bad = read_events(folder / f"health-{day}.jsonl")
    return {"day": day, "events": len(events), "bad_lines": bad, **summarize(events)}


def text(r: dict) -> str:
    gio = r["session_active_s"] / 3600
    dong = [f"{r['day']}: {r['events']} sự kiện" + (f", {r['bad_lines']} dòng hỏng" if r["bad_lines"] else ""),
            f"  máy chủ: khởi động {r['server_starts']}, dừng sạch {r['server_stops']}, "
            f"khởi động lại không sạch {r['unclean_restarts']}, còn chạy {r['still_running']}; commit {', '.join(r['commits']) or '-'}",
            f"  kết nối: mới {r['ws_connects']}, nối lại {r['ws_reconnects']} (phiên chạy tiếp {r['session_resumes']}); "
            f"mất kết nối {json.dumps(r['disconnect_reasons'], ensure_ascii=False)}",
            f"  phiên: {r['sessions']}, bật tổng {gio:.2f} giờ",
            f"  lỗi app: {json.dumps(r['errors'], ensure_ascii=False) if r['errors'] else 'không'}",
            f"  giữ máy thức: {json.dumps(r['inhibit'], ensure_ascii=False)}; mức tiền: "
            f"{', '.join(b['event'] for b in r['budget']) or 'không'}"]
    return "\n".join(dong)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Tổng hợp health-<ngày>.jsonl (T5.56). Chỉ đọc.")
    ap.add_argument("--dir", type=Path, default=REPO / "data" / "logs")
    ap.add_argument("--day", action="append", help="YYYY-MM-DD, lặp được; mặc định hôm nay")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    ds = [report_day(a.dir, d) for d in (a.day or [time.strftime("%Y-%m-%d")])]
    print(json.dumps(ds, ensure_ascii=False, indent=2) if a.json else "\n".join(text(r) for r in ds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
