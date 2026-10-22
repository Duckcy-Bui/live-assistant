"""Khôi phục đúng session, mặc định chỉ in kế hoạch, không tác động Herdr."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import time
import tomllib
import uuid

ROOT = Path("/home/duckcy/work/live-assistant")
NAMES = {"la-po", "la-voice", "la-brain", "la-frontend", "la-qa", "la-lead", "la-verify"}
LEAD_ID = "6c412a57-59ff-4d4a-8ea6-c20e1b429c3b"
PROTECTED = {"w1:pF", "w1:pG", "w1:pK", "w1:p1G", "w1:pN"}


class Blocked(Exception):
    pass


def stamp():
    return subprocess.check_output(["date", "-Is"], text=True).strip()


def load_config(path):
    config = tomllib.loads(path.read_text())
    sessions_path = path.parent / config["sessions_file"]
    if sessions_path.resolve().parent != path.parent.resolve():
        raise Blocked("sessions_file phải nằm cạnh team.toml")
    sessions = json.loads(sessions_path.read_text())
    if config.get("version") != 1 or sessions.get("schema_version") != 1:
        raise Blocked("Schema không hỗ trợ")
    if set(config["agents"]) != NAMES or set(sessions["agents"]) != NAMES:
        raise Blocked("Danh sách agent không đúng team")
    if config["project_root"] != str(ROOT) or config["workspace_label"] != "live-assistant":
        raise Blocked("Sai project/workspace")
    for name, a in sessions["agents"].items():
        if name == "la-verify":
            if a.get("enabled") is not False:
                raise Blocked("la-verify chưa được tham gia")
            continue
        if type(a.get("enabled")) is not bool:
            raise Blocked("Thiếu enabled")
        if not a["enabled"]:
            continue
        uuid.UUID(a["session_id"])
        expected = ROOT / ".worktrees" / name
        if name == "la-lead":
            if a["session_id"] != LEAD_ID or a["cwd"] != "/home/duckcy":
                raise Blocked("la-lead không khớp L-07")
        elif Path(a["cwd"]).resolve() != expected:
            raise Blocked("cwd worker ngoài worktree được giao")
        if a["kind"] not in {"codex", "claude"}:
            raise Blocked("Agent kind không hỗ trợ")
        args = a["launch_args"]
        if not isinstance(args, list) or not all(isinstance(v, str) for v in args):
            raise Blocked("launch_args phải là list string")
        required = (["-m", a["model"], "-c", "model_reasoning_effort=" + a["effort"],
                     "--dangerously-bypass-approvals-and-sandbox"] if a["kind"] == "codex" else
                    ["--model", a["model"], "--effort", a["effort"]])
        if not flags_present(args, required):
            raise Blocked("Thiếu model/effort/cờ quyền trong launch_args")
        allowed = (required if a["kind"] == "codex" else
                   required + (["--dangerously-skip-permissions"] if name == "la-lead" else
                               ["--permission-mode", "auto", "--add-dir", str(ROOT)]))
        # Không chạy shell snippet hoặc cờ ngoài tập đã review trong sessions.
        if sorted(args) != sorted(allowed) or not flags_present(args, allowed):
            raise Blocked("launch_args ngoài cấu hình được phép")
    return config, sessions, sessions_path


def flags_present(argv, required):
    i = 0
    while i < len(required):
        token = required[i]
        takes_value = token in {"-m", "--model", "-c", "--effort", "--permission-mode", "--add-dir"}
        part = required[i:i + (2 if takes_value else 1)]
        if takes_value:
            positions = [j for j in range(len(argv) - 1) if argv[j] == token]
            if token == "-c":
                key = part[1].split("=", 1)[0] + "="
                positions = [j for j in positions if argv[j + 1].startswith(key)]
            if not positions or argv[positions[-1]:positions[-1] + 2] != part:
                return False
        elif token not in argv:
            return False
        i += len(part)
    return True


def resume_args(a):
    return (["resume", a["session_id"]] if a["kind"] == "codex" else
            ["--resume", a["session_id"]]) + a["launch_args"]


class Herdr:
    def server_ready(self, timeout_s=5):
        p = subprocess.run(["herdr", "status", "server"], capture_output=True,
                           text=True, timeout=timeout_s)
        return p.returncode == 0 and "status: running" in p.stdout and "endpoint_compatible: yes" in p.stdout

    def read(self, pane):
        p = subprocess.run(["herdr", "agent", "read", pane, "--source", "detection", "--lines", "30"],
                           capture_output=True, text=True, timeout=10)
        if p.returncode:
            raise Blocked("Không đọc được hộp thoại agent")
        return p.stdout

    def call(self, *args, tolerate=False, timeout_s=40):
        p = subprocess.run(["herdr", *args], capture_output=True, text=True, timeout=timeout_s)
        try:
            result = json.loads(p.stdout if p.returncode == 0 else p.stderr)
        except ValueError:
            raise Blocked("Herdr không trả JSON") from None
        if p.returncode and not tolerate:
            raise Blocked("Herdr thất bại: " + str(result.get("error", {}).get("code", "unknown")))
        return result.get("result", result)


def notify_open_herdr():
    try:
        subprocess.run(["notify-send", "Live Assistant đang chờ Herdr",
                        "Mở terminal và chạy herdr để khôi phục team. Chờ tối đa 20 phút."],
                       capture_output=True, timeout=2, check=True)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def wait_for_herdr(h, config, sessions, log, *, clock=time.monotonic, sleep=time.sleep,
                   notify=notify_open_herdr):
    """Chỉ đọc trạng thái; không khởi động server, không điều khiển pane trong lúc chờ."""
    timeout = config["herdr_wait_s"]
    poll = config["herdr_poll_s"]
    grace = config["herdr_restore_grace_s"]
    required = config["herdr_stable_samples"]
    if not (0 < timeout <= 1200 and 0 < poll <= 30 and 0 <= grace < timeout and required >= 2):
        raise Blocked("Cấu hình chờ Herdr không hợp lệ")
    deadline = clock() + timeout
    previous = None
    stable = 0
    ready_since = None
    notified = False
    last_reason = None
    ids = {a["session_id"] for a in sessions["agents"].values() if a.get("enabled")}
    while clock() < deadline:
        try:
            if not h.server_ready(timeout_s=min(5, deadline - clock())):
                raise Blocked("Herdr server chưa chạy hoặc endpoint chưa tương thích")
            if ready_since is None:
                ready_since = clock()
            remaining = deadline - clock()
            if remaining <= 0:
                break
            workspaces = h.call("workspace", "list", timeout_s=min(5, remaining))["workspaces"]
            remaining = deadline - clock()
            if remaining <= 0:
                break
            agents = h.call("agent", "list", timeout_s=min(5, remaining))["agents"]
            if clock() >= deadline:
                break
            snapshot = (
                sorted((w["workspace_id"], w.get("pane_count"), w.get("tab_count"))
                       for w in workspaces if w.get("label") == config["workspace_label"]),
                sorted((a["pane_id"], a.get("name") or "", a.get("agent") or "", sid(a) or "")
                       for a in agents if a.get("name") in NAMES - {"la-verify"} or sid(a) in ids))
            stable = stable + 1 if snapshot == previous else 1
            previous = snapshot
            if stable >= required and clock() - ready_since >= grace:
                log("READY: Herdr tương thích; topology team ổn định " + str(stable) + " lần")
                return
            reason = "WAIT: Herdr đang khôi phục pane; chờ topology ổn định"
        except (Blocked, OSError, KeyError, ValueError, subprocess.SubprocessError):
            stable, previous, ready_since = 0, None, None
            reason = "WAIT: Herdr chưa sẵn sàng; chưa điều khiển pane nào"
            if not notified:
                result = notify()
                log("NOTIFY: đã nhắc mở Herdr" if result else "NOTIFY: không gửi được; hãy mở terminal herdr")
                notified = True
        if reason != last_reason:
            log(reason)
            last_reason = reason
        remaining = deadline - clock()
        if remaining > 0:
            sleep(min(poll, remaining))
    log("BLOCKED: hết " + str(timeout) + " giây chờ Herdr/topology; không restart agent, không bật watchdog")
    raise Blocked("Herdr chưa sẵn sàng sau thời hạn chờ; cần lead kiểm tra rồi chạy lại")


def sid(agent):
    return (agent.get("agent_session") or {}).get("value")


def choose_agent(name, spec, agents, workspace):
    # Chỉ dùng metadata để tìm đúng session; không đọc nội dung pane ngoài team.
    matches = [a for a in agents if a.get("name") == name or sid(a) == spec["session_id"]]
    if len(matches) > 1:
        raise Blocked(name + ": có nhiều pane nhận cùng danh tính")
    if not matches:
        return None
    a = matches[0]
    pane = a["pane_id"]
    if pane in PROTECTED or pane.startswith("w2:"):
        raise Blocked(name + ": pane bị bảo vệ")
    if a.get("workspace_id") != workspace and not (name == "la-lead" and pane == "w1:pH"):
        raise Blocked(name + ": nằm ngoài workspace được phép")
    if a.get("agent") != spec["kind"] or sid(a) != spec["session_id"]:
        raise Blocked(name + ": sai kind hoặc session")
    if a.get("name") not in {None, name}:
        raise Blocked(name + ": pane đang có tên agent khác")
    if a.get("foreground_cwd", a.get("cwd")) != spec["cwd"]:
        raise Blocked(name + ": cwd hiện tại khác sessions.json")
    return a


def process_flags(h, pane, spec):
    info = h.call("pane", "process-info", "--pane", pane)["process_info"]
    for p in info["foreground_processes"]:
        argv = p.get("argv", [])
        if argv and Path(argv[0]).name == spec["kind"]:
            return flags_present(argv, spec["launch_args"])
    return False


def shell_ready(h, pane):
    info = h.call("pane", "process-info", "--pane", pane)["process_info"]
    processes = info["foreground_processes"]
    return (bool(processes) and all(p["pid"] == info["shell_pid"] and
            Path(p.get("argv", [""])[0]).name.lstrip("-") in {"zsh", "bash", "sh"}
            for p in processes))


def trusted_dialog(text, cwd):
    # Chỉ tự trả lời đúng hộp thoại trust repo được user cho phép trong T0.3.
    lower = text.lower()
    return cwd in text and "trust" in lower and "folder" in lower and "yes, i trust" in lower


def wait_ready(h, name, pane, spec, timeout=90, sleep=time.sleep):
    deadline = time.monotonic() + timeout
    trusted_once = False
    while time.monotonic() < deadline:
        a = h.call("pane", "get", pane)["pane"]
        if a.get("agent"):
            if a["agent"] != spec["kind"] or (sid(a) and sid(a) != spec["session_id"]):
                raise Blocked(name + ": khởi động nhầm session")
            if sid(a) == spec["session_id"] and a.get("agent_status") in {"idle", "done"}:
                if process_flags(h, pane, spec):
                    return
            if a.get("agent_status") == "blocked":
                # Không ghi transcript ra log.
                text = h.read(pane)
                if spec["kind"] == "claude" and not trusted_once and trusted_dialog(text, spec["cwd"]):
                    h.call("agent", "send-keys", pane, "down", "enter")
                    trusted_once = True
                else:
                    raise Blocked(name + ": hộp thoại cần kiểm tra, không tự trả lời")
        sleep(1)
    raise Blocked(name + ": hết hạn chờ ready/session lock; không xoá lock, không mở session mới")


def restore(h, config, sessions, save, *, start_watchdog=False):
    workspaces = h.call("workspace", "list")["workspaces"]
    matches = [w for w in workspaces if w.get("label") == config["workspace_label"]]
    if len(matches) > 1:
        raise Blocked("Workspace trùng tên")
    workspace = matches[0]["workspace_id"] if matches else None
    # Kiểm tra TẤT CẢ danh tính trước khi sửa bất kỳ pane nào.
    agents = h.call("agent", "list")["agents"]
    selected = {name: choose_agent(name, a, agents, workspace)
                for name, a in sessions["agents"].items() if a.get("enabled")}
    for name, spec in sessions["agents"].items():
        if spec.get("enabled") and selected[name] is None:
            if any(a.get("pane_id") == spec["pane"] for a in agents):
                raise Blocked(name + ": saved pane giữ agent khác/thiếu session ID")
    # Nếu saved w1:pH có occupant khác thì không tự tạo bản lead trùng.
    if selected.get("la-lead") is None:
        occupant = [a for a in agents if a.get("pane_id") == "w1:pH"]
        if occupant:
            raise Blocked("w1:pH giữ session khác; không phục hồi la-lead")
    if workspace is None:
        result = h.call("workspace", "create", "--cwd", str(ROOT), "--label", config["workspace_label"], "--no-focus")
        workspace = result["workspace"]["workspace_id"]
    sessions["workspace"] = workspace
    for name, spec in sessions["agents"].items():
        if not spec.get("enabled"):
            continue
        # Đọc lại để tránh dùng trạng thái cũ trước khi dừng agent.
        live = choose_agent(name, spec, h.call("agent", "list")["agents"], workspace)
        if live is not None:
            pane = live["pane_id"]
            spec["pane"] = pane
            save()
            if process_flags(h, pane, spec):
                print(name + ": đúng session và cờ; giữ nguyên", flush=True)
                continue
            if live.get("agent_status") not in {"idle", "done"}:
                raise Blocked(name + ": thiếu cờ nhưng đang working/blocked/unknown; không dừng")
            if pane == os.environ.get("HERDR_PANE_ID"):
                raise Blocked(name + ": không tự dừng pane gọi script")
            h.call("agent", "send-keys", pane, "ctrl+c")
            # Chỉ gửi tối đa 2 Ctrl-C cho agent đã kiểm tra idle, không kill PID.
            for i in range(20):
                if shell_ready(h, pane):
                    break
                if i == 5:
                    current = h.call("pane", "get", pane)["pane"]
                    if sid(current) != spec["session_id"] or current.get("agent_status") not in {"idle", "done"}:
                        raise Blocked(name + ": thay đổi trạng thái trong lúc thoát")
                    h.call("agent", "send-keys", pane, "ctrl+c")
                time.sleep(0.5)
            else:
                raise Blocked(name + ": không về shell; không gửi lệnh resume")
        else:
            # Pane mới, không gửi shell command vào saved pane có thể đã đổi chủ.
            result = h.call("tab", "create", "--workspace", workspace, "--cwd", spec["cwd"],
                            "--label", name, "--no-focus")
            pane = result["root_pane"]["pane_id"]
            spec["pane"] = pane
            save()
        if not shell_ready(h, pane):
            raise Blocked(name + ": pane không ở shell")
        # Chờ nhả thread lock trước resume Codex; không đọc/xoá lock ngoài dự án.
        if spec["kind"] == "codex":
            time.sleep(config["lock_wait_s"])
        h.call("agent", "start", name, "--kind", spec["kind"], "--pane", pane,
               "--timeout", "30000", "--", *resume_args(spec), tolerate=True)
        wait_ready(h, name, pane, spec, config["ready_timeout_s"])
        print(name + ": resume đúng session và cờ, ready", flush=True)
    if start_watchdog:
        subprocess.run(["systemctl", "--user", "start", config["watchdog_timer"]], check=True, timeout=15)
    lead = sessions["agents"]["la-lead"]["pane"]
    h.call("agent", "prompt", lead,
           "Team đã được khôi phục theo sessions.json. Đọc status/ và handoff/ ở /home/duckcy/work/live-assistant, kiểm tra output mới rồi giao việc tiếp.")
    # Prompt thành công chỉ là submitted, không tuyên bố team đã làm việc.
    print("Đã gửi lead; vẫn cần xác minh output mới và nghiệm thu reboot ≤10 phút.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=Path(__file__).with_name("team.toml"))
    p.add_argument("--apply", action="store_true")
    p.add_argument("--start-watchdog", action="store_true")
    args = p.parse_args()
    config, sessions, path = load_config(args.config)
    if not args.apply:
        print(json.dumps({"mode": "plan", "agents": {n: {"pane": a["pane"], "cwd": a["cwd"],
              "argv": [a["kind"], *resume_args(a)]} for n, a in sessions["agents"].items() if a.get("enabled")}},
              ensure_ascii=False, indent=2))
        return
    if os.environ.get("HERDR_ENV") != "1":
        raise Blocked("Phải có môi trường Herdr của phiên được lead review")
    if path.resolve().parent != ROOT / "ops":
        raise Blocked("Apply chỉ từ ops cây chính sau tích hợp/review")
    # Khoá trong dự án, không chạm thread locks của Codex.
    with (ROOT / "ops/team-up.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

        def log(message):
            line = stamp() + " " + message
            print(line, flush=True)
            with (ROOT / "ops/team-up.log").open("a") as output:
                output.write(line + "\n")

        h = Herdr()
        wait_for_herdr(h, config, sessions, log)

        def save():
            sessions["updated_at"] = stamp()
            temporary = path.with_suffix(".team-up.tmp")
            with temporary.open("w") as out:
                json.dump(sessions, out, ensure_ascii=False, indent=2)
                out.write("\n")
                out.flush()
                os.fsync(out.fileno())
            temporary.replace(path)

        try:
            restore(h, config, sessions, save, start_watchdog=args.start_watchdog)
        except Blocked as error:
            log("BLOCKED: " + str(error))
            raise
        log("SUBMITTED: đã khôi phục và báo lead; còn chờ xác minh output mới/reboot")


if __name__ == "__main__":
    try:
        main()
    except (Blocked, ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        # Không xuất stdout/stderr của process hay transcript chứa dữ liệu riêng.
        print("BLOCKED: " + (str(error) if isinstance(error, Blocked) else type(error).__name__))
        raise SystemExit(1)
