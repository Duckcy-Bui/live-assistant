"""Watchdog một vòng: chỉ tên la-* được cho phép trong sessions.json.

Mặc định chỉ quan sát. --notify chỉ dùng sau review, không bật timer ở đây.
Không lưu output pane; chỉ lưu hash, trạng thái, mốc thời gian và reset đã parse.
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

TEAM = ("la-lead", "la-po", "la-voice", "la-brain", "la-frontend", "la-qa", "la-verify")
PROTECTED = {"w1:pF", "w1:pG", "w1:pK", "w1:p1G", "w1:pN"}
LABELS = {"working": "đang chạy", "idle": "rảnh", "blocked": "bị chặn",
          "quota": "hết quota", "hung": "treo", "error": "lỗi",
          "inactive": "chưa tham gia", "unknown": "chưa rõ"}


def call_herdr(*args):
    # Không echo stdout/stderr: có thể chứa nội dung riêng hoặc key của pane.
    result = subprocess.run(["herdr", "agent", *args], capture_output=True,
                            text=True, timeout=15, check=True)
    return json.loads(result.stdout) if args[0] == "list" else result.stdout


def permitted(name, record):
    # la-verify chưa tham gia GĐ0/1, kể cả sessions cũ chứa w1:pN.
    return (name in TEAM and name != "la-verify" and
            record.get("enabled", True) is True and
            record.get("pane") not in PROTECTED and
            not str(record.get("pane", "")).startswith("w2:"))


def quota_signal(output, patterns):
    # Chỉ thông báo cuối pane; regex được neo đầu dòng, không khớp prose/code.
    lines = [re.sub(r"^[\s│┃╭╰❯>●⎿⚠!✻*]+", "", line).strip()
             for line in output.splitlines()[-24:]]
    for index in range(len(lines) - 1, -1, -1):
        line = lines[index]
        if any(p.search(line) for p in patterns):
            # Herdr có thể tách thông báo reset sang dòng kế; chỉ ghép phần lịch.
            schedule = []
            for following in lines[index + 1:index + 3]:
                if re.match(r"^(?:(?:your (?:\w+ )?limit will )?reset|try again (?:at|in))\b", following, re.I):
                    schedule.append(following)
                else:
                    break
            return " ".join([line, *schedule])
    return None


def output_digest(output):
    # Bỏ dòng UI có spinner/đếm thời gian; chúng không chứng minh có output mới.
    lines = []
    for line in output.splitlines():
        if re.search(r"esc to interrupt|\? for shortcuts|ctrl\+enter|Press up to edit|tokens? ·|bypass permissions|Context left|agent read .+--source", line, re.I):
            continue
        if re.match(r"^\s*[•*✻✶✽✢·⠋⠇⠧⠼]?\s*(Working|Thinking|Infusing|Cooked|Churning|Running)\b", line, re.I):
            continue
        if line.strip():
            lines.append(line.rstrip())
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def reset_time(signal, now):
    if not signal or now.utcoffset() is None:
        return None
    # Giữ giờ tuyệt đối có offset; không suy đoán ngày từ thông báo weekly có ngày chưa hiểu.
    iso = re.search(r"\b(\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:Z|[+-]\d\d:\d\d))", signal)
    if iso:
        try:
            return datetime.fromisoformat(iso[1].replace("Z", "+00:00")).isoformat()
        except ValueError:
            return None
    relative = re.search(r"\btry again in\s+([^.!;\n(]+)", signal, re.I)
    if relative:
        value = relative[1].strip()
        units = {"day": 86400, "hour": 3600, "minute": 60, "second": 1}
        parts = list(re.finditer(r"\b(\d+)\s+(days?|hours?|minutes?|seconds?)\b", value, re.I))
        remainder = re.sub(r"\b\d+\s+(?:days?|hours?|minutes?|seconds?)\b", "", value, flags=re.I)
        if not parts or re.sub(r"\band\b|[\s,]", "", remainder, flags=re.I):
            return None
        try:
            seconds = sum(int(p[1]) * units[p[2].lower().rstrip("s")] for p in parts)
            return (now + timedelta(seconds=seconds)).isoformat() if seconds > 0 else None
        except (ValueError, OverflowError):
            return None
    match = re.search(r"(?:\bresets?(?: at)?|\bwill reset at|\btry again at)\s+(\d{1,2})(?::(\d\d))?\s*(am|pm)?(?![\w:])(?:\s*\(([^)]+)\))?", signal, re.I)
    if not match:
        return None
    zone = match[4]
    if zone and (zone not in {"Asia/Bangkok", "Asia/Saigon", "Asia/Ho_Chi_Minh", "+07:00", "UTC+7"} or now.utcoffset() != timedelta(hours=7)):
        return None
    hour, minute = int(match[1]), int(match[2] or 0)
    if match[3]:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if match[3].lower() == "pm" else 0)
    if hour > 23 or minute > 59:
        return None
    # Không ghi timezone: dùng timezone có offset của máy lúc quan sát (theo yêu cầu T0.2b).
    when = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if when <= now:
        when += timedelta(days=1)
    return when.isoformat()


def activity_signals(root, name):
    """Chỉ metadata của lane được phép, không đọc nội dung status/handoff."""
    def mtime(path):
        try:
            return path.stat().st_mtime_ns
        except OSError:
            return None
    commit = None
    if (root / ".git").exists():
        try:
            commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "--verify", f"refs/heads/{name}"],
                                             text=True, stderr=subprocess.DEVNULL, timeout=3).strip()
        except (OSError, subprocess.SubprocessError):
            pass
    return {"status_mtime_ns": mtime(root / "status" / f"{name}.md"),
            "handoff_mtime_ns": mtime(root / "handoff" / f"{name}.md"), "branch_commit": commit}


def classify(agent, output, old, now, patterns, signals=None):
    session = (agent.get("agent_session") or {}).get("value")
    if session and session != old.get("session_id"):
        old = {}
    digest = output_digest(output)
    changed = digest != old.get("digest")
    fresh = now.timestamp() if changed else old.get("last_output", now.timestamp())
    status = agent.get("agent_status", "unknown")
    activity = {"digest": digest, "agent_status": status, **(signals or {})}
    active = activity != old.get("activity")
    last_activity = now.timestamp() if active else old.get("last_activity", now.timestamp())
    record = dict(old, digest=digest, last_output=fresh, activity=activity, last_activity=last_activity)
    if session:
        record["session_id"] = session
    if active:
        record.pop("hung_prompt", None)
    signal = quota_signal(output, patterns)
    # Reset cần output mới sau prompt VÀ trạng thái working, không chỉ prompt thành công.
    if old.get("awaiting_reset") and old.get("reset_digest") and digest != old["reset_digest"] and status == "working" and not signal:
        for key in ("quota_since", "reset_at", "awaiting_reset", "reset_digest", "quota_notice", "last_reset_prompt"):
            record.pop(key, None)
        record["resumed_at"] = now.isoformat()
    if signal:
        if "quota_since" not in record:
            record["quota_since"] = now.isoformat()
        notice = hashlib.sha256(signal.encode()).hexdigest()
        if notice != record.get("quota_notice"):
            record["reset_at"] = reset_time(signal, now)
            record["quota_notice"] = notice
        state = "quota"
    elif record.get("quota_since"):
        state = "quota"
    elif status == "blocked":
        state = "blocked"
    elif status in {"idle", "done"}:
        state = "idle"
    elif status == "working" and now.timestamp() - last_activity > 1200:
        state = "hung"
    else:
        state = "working" if status == "working" else "unknown"
    record["state"] = state
    return record


def due_reset(record, now):
    if not record.get("quota_since"):
        return False
    if record.get("reset_at"):
        due = datetime.fromisoformat(record["reset_at"]) + timedelta(minutes=2)
    else:
        due = datetime.fromisoformat(record["quota_since"]) + timedelta(minutes=30)
    last = record.get("last_reset_prompt")
    return now >= due and (not last or now.timestamp() - last >= 1800)


def check_is_stale(path, now):
    if not path.exists():
        return True
    # Log cũ mới được checkout không được tính là lead vừa kiểm tra.
    stamps = re.findall(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:?\d\d)", path.read_text())
    dates = []
    for value in stamps:
        try:
            dates.append(datetime.fromisoformat(value.replace("Z", "+00:00")))
        except ValueError:
            pass
    return not dates or (now - max(dates)).total_seconds() > 1200


def run(root, patterns_path, now, notify=False, api=call_herdr):
    sessions = json.loads((root / "ops/sessions.json").read_text())
    if sessions.get("schema_version", 1) != 1 or not isinstance(sessions.get("agents"), dict):
        raise ValueError("sessions schema không hợp lệ")
    patterns = [re.compile(s) for s in patterns_path.read_text().splitlines() if s and not s.startswith("#")]
    state_path = root / ("ops/watchdog-state.json" if notify else "ops/watchdog-observe-state.json")
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    listed = api("list")["result"]["agents"]
    live = {a.get("name"): a for a in listed if a.get("name") in TEAM}
    current = {}
    eligible = set()
    for name in TEAM:
        registration = sessions["agents"].get(name)
        if not registration or not permitted(name, registration):
            current[name] = {"state": "inactive"}
            continue
        agent = live.get(name)
        if not agent or agent.get("pane_id") != registration.get("pane"):
            current[name] = dict(state.get(name, {}), state="blocked", reason="chưa đăng ký hoặc pane không khớp")
            continue
        eligible.add(name)
        try:
            output = api("read", name, "--source", "recent-unwrapped")
            # CLI read hiện tại trả raw text; không lưu text xuống đĩa.
            current[name] = classify(agent, output, state.get(name, {}), now, patterns, activity_signals(root, name))
        except (subprocess.SubprocessError, ValueError):
            current[name] = dict(state.get(name, {}), state="error", reason="không đọc được pane")
    events = []
    prompt_digests = {}
    attempted = set()

    def prompt(name, message):
        if name not in eligible or current[name]["state"] in {"blocked", "error"}:
            return False
        if not notify:
            events.append(f"would_prompt:{name}")
            return False
        attempted.add(name)
        try:
            api("prompt", name, message)
            events.append(f"prompt_submitted:{name}")
        except (subprocess.SubprocessError, ValueError):
            events.append(f"prompt_failed:{name}")
            return False
        try:
            # Đọc lại xác nhận UI, chỉ ghi boolean; không coi submit là đã chạy lại.
            after = api("read", name, "--source", "recent-unwrapped")
            prompt_digests[name] = output_digest(after)
            if message in after:
                events.append(f"prompt_needs_check:{name}")
        except (subprocess.SubprocessError, ValueError):
            events.append(f"prompt_readback_unavailable:{name}")
        return True

    for name, record in current.items():
        # Khi readback sau submit thất bại, vòng sau chỉ lấy baseline, chưa báo resumed.
        if record.get("awaiting_reset") and not record.get("reset_digest"):
            record["reset_digest"] = record["digest"]
        if record["state"] == "quota" and due_reset(record, now):
            if prompt(name, "Quota có thể đã reset. Đọc handoff và commit làm thay, xác nhận output mới rồi nhận lại việc. Nếu vẫn hết quota, ghi giờ reset; không tự gộp code."):
                record.update(last_reset_prompt=now.timestamp(), awaiting_reset=True,
                              reset_digest=prompt_digests.get(name))
            if name in attempted:
                record["last_reset_prompt"] = now.timestamp()
        if record["state"] == "hung":
            last = record.get("hung_prompt")
            if last is None:
                if prompt(name, "Watchdog không thấy output mới quá 20 phút. Báo trạng thái, điểm chặn và cập nhật handoff cho la-lead."):
                    record["hung_prompt"] = now.timestamp()
                    # Không coi echo của chính lời nhắc là agent đã trả lời.
                    record["digest"] = prompt_digests.get(name, record["digest"])
                    record["activity"]["digest"] = record["digest"]
            elif now.timestamp() - last >= 600:
                events.append(f"hung_escalate:{name}")
        else:
            record.pop("hung_prompt", None)
        if notify and record.get("quota_since") and any(record.get(key) != state.get(name, {}).get(key) for key in ("quota_since", "reset_at")):
            with (root / "status/quota.md").open("a") as file:
                file.write(f'| {name} | {record["quota_since"]} | {record.get("reset_at") or "chưa rõ; thử mỗi 30 phút"} | chờ lead phân công | chưa |\n')

    stale = check_is_stale(root / "status/lead-checks.md", now)
    lead_quota = current["la-lead"]["state"] == "quota"
    target = "la-po" if lead_quota else "la-lead"
    needs_route = stale or lead_quota or any(r["state"] in {"quota", "hung", "blocked", "error"} for r in current.values())
    route = state.get("_route", {})
    if needs_route and target not in attempted and not current[target].get("awaiting_reset") and current[target]["state"] not in {"quota", "blocked", "error"}:
        if now.timestamp() - route.get("last_prompt", 0) >= 600:
            summary = ", ".join(f"{n}: {LABELS[r['state']]}" for n, r in current.items())
            message = f"Watchdog: {summary}. Đọc TASKS/status/handoff, kiểm tra và ghi lead-checks; giao việc/gỡ chặn, xử lý dự phòng theo TEAM-PLAN."
            if target == "la-po":
                message += " Lead hết quota: chỉ điều phối, không gộp main hoặc duyệt thiết kế."
            prompt(target, message)
            if target in attempted:
                route = {"last_prompt": now.timestamp()}
    current["_route"] = route
    line = {"at": now.isoformat(), "mode": "notify" if notify else "observe",
            "agents": {n: LABELS[r["state"]] for n, r in current.items() if n in TEAM},
            "events": events}
    with (root / "ops/watchdog.log").open("a") as file:
        file.write(json.dumps(line, ensure_ascii=False) + "\n")
    # Observe có state riêng để lần smoke không ghi đè state điều phối thật.
    temporary = state_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n")
    os.replace(temporary, state_path)
    return line


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("/home/duckcy/work/live-assistant"))
    parser.add_argument("--notify", action="store_true")
    args = parser.parse_args()
    if subprocess.run(["/bin/bash", "-c", 'test "${HERDR_ENV:-}" = 1']).returncode:
        parser.error("Cần HERDR_ENV=1; không truy cập herdr từ ngoài phiên")
    now = datetime.fromisoformat(subprocess.check_output(["date", "-Is"], text=True).strip())
    root = args.root.resolve()
    with (root / "ops/watchdog.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        try:
            result = run(root, Path(__file__).with_name("quota-patterns.txt"), now, args.notify)
            print(json.dumps(result, ensure_ascii=False))
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            # Không in exception/pane text (S1).
            with (root / "ops/watchdog.log").open("a") as file:
                file.write(json.dumps({"at": now.isoformat(), "error": "cấu hình/Herdr không khả dụng; không tiếp tục vòng"}, ensure_ascii=False) + "\n")
            print("Watchdog lỗi cấu hình hoặc Herdr; không gửi prompt. Kiểm tra sessions/schema và kết nối.")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
