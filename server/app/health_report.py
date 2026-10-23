"""T5.56/T5.61: tổng hợp data/logs/health-*.jsonl theo ngày (GĐ4: dùng thật 3 ngày liền không phải khởi động lại tay).

    .venv/bin/python -m server.app.health_report                     # hôm nay
    .venv/bin/python -m server.app.health_report --day 2026-10-23 --day 2026-10-24 --json

Chỉ đọc log, không ghi gì. Đọc MỌI file health-*.jsonl trong thư mục để dựng một dòng thời gian, rồi cắt theo ranh
giới ngày giờ máy (00:00 địa phương). Nhờ vậy phiên/lần chạy qua nửa đêm được tách đúng phần của từng ngày, không cộng
trùng (T5.61).

Lần chạy máy chủ (`run_id`; log cũ chưa có thì dùng `pid:<pid>`):
- `stop`: có server_stop.
- Không có server_stop mà có server_start mới sau đó: `crash` nếu cùng `boot_id` (tiến trình chết: lỗi, bị kill,
  OOM), `reboot` nếu khác `boot_id` (máy khởi động lại / mất điện), `unclean` nếu thiếu boot_id. Lúc chết ước tính
  bằng sự kiện cuối (thường là heartbeat), sai số tối đa một nhịp heartbeat.
- Chưa có server_stop và chưa có lần chạy mới: `running` chỉ khi sự kiện cuối cách thời điểm báo cáo không quá
  2 nhịp heartbeat; ngược lại `stale` (không coi là còn sống; có thể đã chết hoặc máy đang ngủ).
- `heartbeat_gaps`: khoảng giữa hai sự kiện liên tiếp của cùng lần chạy dài hơn 2 nhịp (máy ngủ, treo).

Thời gian phiên bật: từ session_start tới session_stop/session_expired; lần chạy chết thì cắt ở sự kiện cuối của nó
(`end: "cut"`); còn đang chạy thì tính tới thời điểm báo cáo. Đây là giờ phiên BẬT, không phải giờ dùng thật.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from .trial_log import STOP_EVENTS, day_summary as trial_day, page_state, read_trial

REPO = Path(__file__).resolve().parents[2]
HEARTBEAT_S = 60.0


def _so(x) -> bool:
    return type(x) in (int, float) and math.isfinite(x)


def _clean(e) -> dict | None:
    """Một dòng hợp lệ đã lọc kiểu (la-qa H04): v là đúng số nguyên 1 (không nhận True), at_ms hữu hạn, event là
    chuỗi; định danh (pid, run_id, session_id) có mà sai kiểu thì bỏ cả dòng (không đoán thuộc lần chạy/phiên nào).
    Trường phụ sai kiểu thành None thay vì làm hỏng báo cáo."""
    if not isinstance(e, dict) or type(e.get("v")) is not int or e["v"] != 1 or not isinstance(e.get("event"), str) \
            or not _so(e.get("at_ms")):
        return None
    if ("pid" in e and type(e["pid"]) is not int) or any(k in e and not isinstance(e[k], str)
                                                         for k in ("run_id", "session_id")):
        return None
    out = dict(e)
    for k in ("boot_id", "commit", "by", "reason", "where", "error"):
        if k in out and not isinstance(out[k], str):
            out[k] = None
    for k in ("port",):
        if k in out and type(out[k]) is not int:
            out[k] = None
    for k in ("heartbeat_s", "active_s", "uptime_s"):
        if k in out and not (_so(out[k]) and out[k] >= 0):
            out[k] = None
    return out


def read_events(path: Path) -> tuple[list[dict], int]:
    """Các dòng hợp lệ theo thứ tự file, và số dòng bỏ qua (hỏng, sai kiểu, dòng cuối chưa đủ)."""
    events, bad = [], 0
    if not path.exists():
        return events, bad
    for line in path.read_bytes().splitlines(keepends=True):
        try:
            e = _clean(json.loads(line)) if line.endswith(b"\n") else None
        except (ValueError, RecursionError):
            e = None
        if e is not None:
            events.append(e)
        else:
            bad += 1
    return events, bad


def read_all(folder: Path) -> tuple[list[dict], dict[str, int]]:
    """Mọi file health-*.jsonl, sắp theo at_ms (ổn định theo thứ tự file); số dòng hỏng theo ngày của tên file."""
    events, bad = [], {}
    for f in sorted(Path(folder).glob("health-*.jsonl")):
        ev, b = read_events(f)
        events += ev
        bad[f.stem.removeprefix("health-")] = b
    events.sort(key=lambda e: e["at_ms"])
    return events, bad


def run_key(e: dict) -> str:
    return e.get("run_id") or f"pid:{e.get('pid')}"


def day_bounds(day: str) -> tuple[float, float]:
    d0 = datetime.strptime(day, "%Y-%m-%d")
    return d0.timestamp() * 1000, (d0 + timedelta(days=1)).timestamp() * 1000


def day_of(at_ms: float) -> str:
    return datetime.fromtimestamp(at_ms / 1000).strftime("%Y-%m-%d")


def timeline(events: list[dict], now_ms: float | None) -> dict:
    """Lần chạy, khởi động lại không sạch, khoảng phiên bật, khoảng hụt heartbeat trên toàn bộ log.

    Hai lượt: (1) gom theo lần chạy để biết sự kiện cuối thật của mỗi lần chạy; (2) lần chạy không có server_stop
    được so với server_start ĐẦU TIÊN xảy ra sau sự kiện cuối của nó: cùng boot_id là `crash`, khác là `reboot`, thiếu
    là `unclean`. Không suy theo cổng; máy chủ chạy song song (vd bản thử cổng khác) còn heartbeat thì không bị cắt.
    now_ms=None: không kết luận còn sống; lần chạy chưa dừng là `open`, phiên của nó cắt ở sự kiện cuối."""
    runs: dict[str, dict] = {}
    gaps: list[dict] = []
    for e in events:
        rk, at = run_key(e), e["at_ms"]
        r = runs.get(rk)
        if r is None:
            r = runs[rk] = {"key": rk, "pid": e.get("pid"), "boot_id": None, "commit": None, "port": None,
                            "heartbeat_s": HEARTBEAT_S, "start_at": at, "last_seen": at, "stop_at": None}
        if e["event"] == "server_start":
            r.update(boot_id=e.get("boot_id"), commit=e.get("commit"), port=e.get("port"),
                     heartbeat_s=float(e.get("heartbeat_s") or HEARTBEAT_S))
        if at - r["last_seen"] > 2 * r["heartbeat_s"] * 1000:
            gaps.append({"run": rk, "from_at": r["last_seen"], "to_at": at, "gap_s": round((at - r["last_seen"]) / 1000, 1)})
        r["last_seen"] = at
        if e["event"] == "server_stop":
            r["stop_at"] = at
    starts = [e for e in events if e["event"] == "server_start"]
    unclean: list[dict] = []
    for r in runs.values():
        if r["stop_at"] is not None:
            r.update(end="stop", end_at=r["stop_at"])
            continue
        sau = next((e for e in starts if e["at_ms"] > r["last_seen"] and run_key(e) != r["key"]), None)
        if sau is not None:
            b0, b1 = r["boot_id"], sau.get("boot_id")
            kind = "unclean" if not (b0 and b1) else "crash" if b0 == b1 else "reboot"
            r.update(end=kind, end_at=r["last_seen"])
            unclean.append({"run": r["key"], "kind": kind, "last_seen_at": r["last_seen"], "restart_at": sau["at_ms"],
                            "gap_s": round((sau["at_ms"] - r["last_seen"]) / 1000, 1), "uncertainty_s": r["heartbeat_s"]})
        elif now_ms is None:
            r.update(end="open", end_at=r["last_seen"])
        else:
            song = now_ms - r["last_seen"] <= 2 * r["heartbeat_s"] * 1000
            r.update(end="running" if song else "stale", end_at=max(now_ms, r["last_seen"]) if song else r["last_seen"])
    unclean.sort(key=lambda u: u["restart_at"])
    sessions: list[dict] = []
    open_s: dict[tuple[str, str], float] = {}
    for e in events:
        rk, at, ev, sid = run_key(e), e["at_ms"], e["event"], e.get("session_id")
        if ev == "session_start" and sid:
            open_s.setdefault((rk, sid), at)
        elif ev in ("session_stop", "session_expired") and sid and (rk, sid) in open_s:
            how = (e.get("by") or "stop") if ev == "session_stop" else "expired"
            sessions.append({"session_id": sid, "run": rk, "start_at": open_s.pop((rk, sid)), "end_at": at, "end": how})
    for (rk, sid), at in open_s.items():      # phiên chưa dừng: tới lúc lần chạy kết thúc (hoặc tới bây giờ)
        r = runs[rk]
        sessions.append({"session_id": sid, "run": rk, "start_at": at, "end_at": max(at, r["end_at"]),
                         "end": "running" if r["end"] == "running" else "cut"})
    return {"runs": sorted(runs.values(), key=lambda r: r["start_at"]), "unclean": unclean, "sessions": sessions,
            "gaps": gaps}


def summarize(events: list[dict], now_ms: float | None = None) -> dict:
    """Tổng hợp TOÀN KHOẢNG log được đưa vào, KHÔNG chia theo ngày (dùng report()/report_day() cho số theo ngày).
    Giữ làm API tương thích với bản T5.56 cho fixture của la-qa (at_ms tương đối, không gắn ngày).
    now_ms=None: không kết luận còn sống; lần chạy chưa dừng là `open`, phiên của nó cắt ở sự kiện cuối.
    session_list: [{session_id, active_s, end}] với active_s là cả khoảng phiên trong log."""
    tl = timeline(events, now_ms)
    ev = Counter(e["event"] for e in events)
    reasons = Counter(str(e.get("reason")) for e in events if e["event"] == "ws_disconnect")
    reasons.update(f"{e['event']}:{e['reason']}" for e in events if e["event"] == "ws_connect" and e.get("reason"))
    ses = [{"session_id": x["session_id"], "active_s": round((x["end_at"] - x["start_at"]) / 1000, 1), "end": x["end"]}
           for x in tl["sessions"]]
    return {"server_starts": ev["server_start"], "server_stops": ev["server_stop"], "heartbeats": ev["heartbeat"],
            "unclean_restarts": len(tl["unclean"]), "crashes": sum(u["kind"] == "crash" for u in tl["unclean"]),
            "reboots": sum(u["kind"] == "reboot" for u in tl["unclean"]), "unclean_list": tl["unclean"],
            "still_running": sum(r["end"] == "running" for r in tl["runs"]),
            "open_runs": sum(r["end"] in ("open", "stale") for r in tl["runs"]),
            "ws_connects": ev["ws_connect"], "ws_reconnects": ev["ws_reconnect"], "session_resumes": ev["session_resume"],
            "disconnect_reasons": dict(reasons), "sessions": len(ses),
            "session_active_s": round(sum(x["active_s"] for x in ses), 1), "session_list": ses,
            "heartbeat_gaps": len(tl["gaps"]),
            "errors": dict(Counter(f"{e.get('where')}:{e.get('error')}" for e in events if e["event"] == "app_error"))}


def overlap_s(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0)) / 1000


def summarize_day(events: list[dict], tl: dict, day: str, bad_lines: int = 0) -> dict:
    d0, d1 = day_bounds(day)
    trong = [e for e in events if d0 <= e["at_ms"] < d1]
    ev = Counter(e["event"] for e in trong)
    reasons = Counter(str(e.get("reason")) for e in trong if e["event"] == "ws_disconnect")
    reasons.update(f"{e['event']}:{e['reason']}" for e in trong if e["event"] == "ws_connect" and e.get("reason"))
    errors = Counter(f"{e.get('where')}:{e.get('error')}" for e in trong if e["event"] == "app_error")
    runs = []
    for r in tl["runs"]:
        up = overlap_s(r["start_at"], r["end_at"], d0, d1)
        if up > 0 or d0 <= r["start_at"] < d1:
            runs.append({"run": r["key"], "pid": r["pid"], "commit": r["commit"], "boot_id": r["boot_id"],
                         "end": r["end"] if r["end_at"] < d1 else "continues", "up_s": round(up, 1),
                         "last_seen_at": r["last_seen"]})
    ses = []
    for s in tl["sessions"]:
        sec = overlap_s(s["start_at"], s["end_at"], d0, d1)
        if sec > 0 or d0 <= s["start_at"] < d1:
            ses.append({"session_id": s["session_id"], "active_s": round(sec, 1), "end": s["end"] if s["end_at"] < d1
                        else "continues", "crosses_midnight": s["start_at"] < d0 or s["end_at"] >= d1})
    unclean = [u for u in tl["unclean"] if d0 <= u["restart_at"] < d1]
    gaps = [g for g in tl["gaps"] if overlap_s(g["from_at"], g["to_at"], d0, d1) > 0]
    return {
        # no_data: ngày không có sự kiện nào (chưa có máy chủ ghi log, hoặc máy chủ chưa chạy bản có T5.56): các số 0
        # bên dưới KHÔNG có nghĩa là 0 lỗi/0 khởi động lại.
        "day": day, "events": len(trong), "no_data": not trong and not runs, "bad_lines": bad_lines,
        "server_starts": ev["server_start"], "server_stops": ev["server_stop"], "heartbeats": ev["heartbeat"],
        "unclean_restarts": len(unclean), "crashes": sum(u["kind"] == "crash" for u in unclean),
        "reboots": sum(u["kind"] == "reboot" for u in unclean), "unclean_list": unclean,
        "still_running": sum(r["end"] == "running" for r in runs),
        "stale_runs": sum(r["end"] == "stale" for r in runs),
        "server_up_s": round(sum(r["up_s"] for r in runs), 1), "runs": runs,
        "commits": list(dict.fromkeys(r["commit"] for r in runs if r["commit"])),
        "ws_connects": ev["ws_connect"], "ws_reconnects": ev["ws_reconnect"], "session_resumes": ev["session_resume"],
        "disconnect_reasons": dict(reasons),
        "sessions": len(ses), "session_active_s": round(sum(s["active_s"] for s in ses), 1), "session_list": ses,
        "heartbeat_gaps": len(gaps), "heartbeat_gap_s": round(sum(g["gap_s"] for g in gaps), 1),
        "errors": dict(errors), "inhibit": {k: ev[k] for k in ("inhibit_on", "inhibit_off") if ev[k]},
        "budget": [{"event": e["event"], "at_ms": e["at_ms"]} for e in trong if e["event"] in ("budget_80", "budget_100")],
    }


def stop_marks(events: list[dict], tl: dict) -> list[float]:
    """Mốc chặn khoảng quên bấm Nghỉ (T5.65), dùng chung cho báo cáo và trang: phiên/máy chủ dừng, server_start (lần
    chạy trước đã hết), và lúc lần chạy chết/mất nhịp (sự kiện cuối của nó)."""
    return sorted([e["at_ms"] for e in events if e["event"] in STOP_EVENTS]
                  + [r["end_at"] for r in tl["runs"] if r["end"] not in ("stop", "running")])


def trial_page_state(folder: Path | None, now_ms: float | None = None) -> dict | None:
    """Trạng thái nhật ký dùng thử cho trang với cùng mốc chặn như báo cáo (review la-voice T5.65)."""
    if folder is None:
        return None
    now = time.time() * 1000 if now_ms is None else now_ms
    events, _bad = read_all(folder)
    return page_state(folder, now, stop_marks(events, timeline(events, now)))


def report(folder: Path, days: list[str], now_ms: float | None = None) -> list[dict]:
    now = time.time() * 1000 if now_ms is None else now_ms
    events, bad = read_all(folder)
    tl = timeline(events, now)
    # T5.65: nhật ký dùng thử do người dùng tự bấm (trial-*.jsonl); khoảng chưa bấm Nghỉ tính tới lúc báo cáo, đánh dấu
    # use_open để người đọc xác nhận lại.
    trial, trial_bad = read_trial(folder)
    stops = stop_marks(events, tl)
    hom_nay = day_of(now)
    out = []
    for d in days:
        r = summarize_day(events, tl, d, bad.get(d, 0))
        d0, d1 = day_bounds(d)
        r["trial"] = {**trial_day(trial, d, now, stops), "bad_lines": trial_bad.get(d, 0),
                      "logged": any(d0 <= e["at_ms"] < d1 for e in trial), "is_today": d == hom_nay, "day": d}
        out.append(r)
    return out


def report_day(folder: Path, day: str, now_ms: float | None = None) -> dict:
    return report(folder, [day], now_ms)[0]


def gio(s: float) -> str:
    return f"{s / 3600:.2f} giờ"


def _gio_phut(ms: float, day: str) -> str:
    """Giờ-phút theo giờ máy; thuộc ngày khác ngày đang báo cáo thì kèm ngày (ui-copy 22)."""
    t = datetime.fromtimestamp(ms / 1000)
    return t.strftime("%H:%M") if t.strftime("%Y-%m-%d") == day else t.strftime("%H:%M ngày %d/%m")


def _chu_chua_nghi(x: dict, hom_nay: bool, day: str) -> str:
    """Khoảng quên bấm Nghỉ (ui-copy 22, bổ sung b2920e1): in giờ bắt đầu; "tới lúc báo cáo" chỉ cho khoảng còn mở
    của hôm nay."""
    tu = _gio_phut(x["start_ms"], day)
    if x["kind"] == "open" and hom_nay:
        return f" Còn khoảng chưa bấm “Nghỉ” từ {tu}; đang tạm tính tới lúc báo cáo, cần xác nhận."
    if x["kind"] == "cut":
        return (f" Khoảng từ {tu} chưa bấm “Nghỉ”; tạm tính đến mốc phiên hoặc máy chủ dừng "
                f"({_gio_phut(x['end_ms'], day)}), cần xác nhận.")
    return f" Khoảng từ {tu} chưa bấm “Nghỉ” và chưa có mốc dừng; tạm tính đến hết ngày này, cần xác nhận."


def text_trial(t: dict | None) -> str:
    """Dòng nhật ký dùng thử (T5.65). Không có lần cứu tay nào mà chưa bấm "đã kiểm" thì ghi rõ là chưa xác nhận,
    không coi là 0 (spec GĐ4 mục 4.4)."""
    if not t or not (t["logged"] or t["use_s"]):
        return "  Chưa có nhật ký dùng thử cho ngày này."
    # Câu chốt ui-copy mục 22. Số phút bỏ phần giây, không làm tròn lên.
    cuu = (f"Cứu bằng tay: {t['rescues']} lần (khởi động lại: {t['manual_restarts']}, can thiệp khác: "
           f"{t['other_interventions']})." if t["rescues"] else "Cứu bằng tay: 0 lần, đã kiểm."
           if t["rescue_none_checked"] else "Cứu bằng tay: chưa ghi; không coi là 0.")
    mo = "".join(_chu_chua_nghi(x, t.get("is_today", False), t.get("day", "")) for x in t.get("unconfirmed", []))
    return (f"  Dùng thật theo thao tác đã ghi: {gio(t['use_s'])} ({int(t['use_s'] // 60)} phút, "
            f"{len(t['use_intervals'])} khoảng).{mo} {cuu} Sự cố đã ghi: {len(t['incidents'])}."
            + (f" ({t['bad_lines']} dòng hỏng)" if t.get("bad_lines") else ""))


def text(r: dict) -> str:
    if r.get("no_data"):
        return (f"{r['day']}: chưa có log sức khoẻ cho ngày này"
                + (f" ({r['bad_lines']} dòng hỏng)" if r["bad_lines"] else "")
                + ". Không kết luận được gì; các số 0 không có nghĩa là không có lỗi."
                + (f"\n{text_trial(r['trial'])}" if r.get("trial") else ""))
    dong = [f"{r['day']}: {r['events']} sự kiện" + (f", {r['bad_lines']} dòng hỏng" if r["bad_lines"] else ""),
            f"  máy chủ: khởi động {r['server_starts']}, dừng sạch {r['server_stops']}, khởi động lại không sạch "
            f"{r['unclean_restarts']} (tiến trình chết {r['crashes']}, máy khởi động lại {r['reboots']}); "
            f"đang chạy {r['still_running']}, không còn nhịp {r['stale_runs']}; chạy {gio(r['server_up_s'])}; "
            f"commit {', '.join(r['commits']) or '-'}",
            f"  nhịp: {r['heartbeats']}, hụt nhịp {r['heartbeat_gaps']} lần ({gio(r['heartbeat_gap_s'])})",
            f"  kết nối: mới {r['ws_connects']}, nối lại {r['ws_reconnects']} (phiên chạy tiếp {r['session_resumes']}); "
            f"mất kết nối {json.dumps(r['disconnect_reasons'], ensure_ascii=False)}",
            f"  phiên bật: {r['sessions']}, tổng {gio(r['session_active_s'])} (giờ phiên bật, không phải giờ dùng thật)",
            f"  lỗi app: {json.dumps(r['errors'], ensure_ascii=False) if r['errors'] else 'không'}",
            f"  giữ máy thức: {json.dumps(r['inhibit'], ensure_ascii=False)}; mức tiền: "
            f"{', '.join(b['event'] for b in r['budget']) or 'không'}"]
    if "trial" in r:
        dong.append(text_trial(r["trial"]))
    return "\n".join(dong)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Tổng hợp health-*.jsonl theo ngày (T5.56/T5.61). Chỉ đọc.")
    ap.add_argument("--dir", type=Path, default=REPO / "data" / "logs")
    ap.add_argument("--day", action="append", help="YYYY-MM-DD, lặp được; mặc định hôm nay")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    ds = report(a.dir, a.day or [time.strftime("%Y-%m-%d")])
    print(json.dumps(ds, ensure_ascii=False, indent=2) if a.json else "\n".join(text(r) for r in ds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
