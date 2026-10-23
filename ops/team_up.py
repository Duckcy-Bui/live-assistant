"""Khôi phục session/cờ, fork Codex bị khoá; mặc định chỉ in kế hoạch."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import time
import tomllib
import uuid

ROOT = Path("/home/duckcy/work/live-assistant")
NAMES = {"la-po", "la-voice", "la-brain", "la-frontend", "la-qa", "la-lead", "la-verify"}
LEAD_ID = "6c412a57-59ff-4d4a-8ea6-c20e1b429c3b"
PROTECTED = {"w1:pF", "w1:pG", "w1:pK", "w1:p1G", "w1:pN"}
CODEX_SESSIONS = Path.home() / ".codex/sessions"
ROLLOUT_ID = re.compile(r"rollout-.+-([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\.jsonl$")


class Blocked(Exception):
    pass


class BootstrapNetworkError(Blocked):
    """CLI đã về shell sau lỗi mạng bootstrap cụ thể; được retry có giới hạn."""


class KiroSessionPending(Blocked):
    """Chưa có lock sống khớp; startup được chờ trong deadline, không đoán ID."""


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
    for key, default, low, high in (("bootstrap_attempts", 3, 1, 3),
                                   ("bootstrap_retry_s", 10, 1, 30),
                                   ("exit_timeout_s", 15, 1, 30)):
        value = config.get(key, default)
        if type(value) is not int or not low <= value <= high:
            raise Blocked("Cấu hình phục hồi không hợp lệ: " + key)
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
        if a["kind"] not in {"codex", "claude", "kiro"}:
            raise Blocked("Agent kind không hỗ trợ")
        if a["kind"] == "kiro" and name not in {"la-lead", "la-voice", "la-frontend"}:
            raise Blocked("Kiro chỉ được dùng cho ba agent đã giao T5.87")
        if a["kind"] == "kiro":
            a.setdefault("session_id", None)
        if a.get("session_id") is not None or a["kind"] != "kiro":
            uuid.UUID(a["session_id"])
        expected = ROOT / ".worktrees" / name
        if name == "la-lead" and a["kind"] == "kiro":
            if a["cwd"] != str(ROOT):
                raise Blocked("Kiro la-lead phải chạy trong cây chính")
        elif name == "la-lead":
            if a["session_id"] != LEAD_ID or a["cwd"] != "/home/duckcy":
                raise Blocked("la-lead không khớp L-07")
        elif Path(a["cwd"]).resolve() != expected:
            raise Blocked("cwd worker ngoài worktree được giao")
        args = a["launch_args"]
        if not isinstance(args, list) or not all(isinstance(v, str) for v in args):
            raise Blocked("launch_args phải là list string")
        required = (["-m", a["model"], "-c", "model_reasoning_effort=" + a["effort"],
                     "--dangerously-bypass-approvals-and-sandbox"] if a["kind"] == "codex" else
                    ["--model", a["model"], "--effort", a["effort"]])
        if not flags_present(args, required):
            raise Blocked("Thiếu model/effort/cờ quyền trong launch_args")
        allowed = (["chat", *required, "-a"] if a["kind"] == "kiro" else
                   required if a["kind"] == "codex" else
                   required + (["--dangerously-skip-permissions"] if name == "la-lead" else
                               ["--permission-mode", "auto", "--add-dir", str(ROOT)]))
        # Không chạy shell snippet hoặc cờ ngoài tập đã review trong sessions.
        if sorted(args) != sorted(allowed) or not flags_present(args, allowed):
            raise Blocked("launch_args ngoài cấu hình được phép")
        if a["kind"] == "kiro" and args[0] != "chat":
            raise Blocked("Kiro launch_args phải bắt đầu bằng chat")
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
    if a["kind"] == "kiro":
        return [*a["launch_args"], *(["--resume-id", a["session_id"]]
                if a.get("session_id") else ["--resume"])]
    return (["resume", a["session_id"]] if a["kind"] == "codex" else
            ["--resume", a["session_id"]]) + a["launch_args"]


def executable(spec):
    return "kiro-cli" if spec["kind"] == "kiro" else spec["kind"]


def cli_process(argv, spec):
    if not argv:
        return False
    if spec["kind"] == "kiro":
        return Path(argv[0]).name in {"kiro-cli", "kiro-cli-chat"} and argv[1:2] == ["chat"]
    return Path(argv[0]).name == spec["kind"]


def _metadata_json(path):
    """Chỉ .lock/.json metadata; không mở .jsonl, không theo symlink."""
    if path.suffix not in {".lock", ".json"}:
        raise ValueError("Không phải metadata")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "r") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > 1024 * 1024:
            raise ValueError("Metadata quá lớn hoặc không phải file")
        return json.load(stream)


def _process_stamp(pid, proc_root):
    if type(pid) is not int or pid <= 0:
        raise ValueError("PID không hợp lệ")
    # comm có thể chứa khoảng trắng hoặc dấu ngoặc; trường sau ')' là state.
    fields = (proc_root / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()
    if fields[0] == "Z":
        raise ValueError("Tiến trình đã chết")
    return int(fields[1]), int(fields[19])  # ppid, starttime; chống PID tái sử dụng.


def kiro_lock_sessions(pids, cwd, *, session_id=None, sessions_root=None, proc_root=None):
    """UUID có lock PID sống thuộc cây foreground, metadata cwd khớp. Chỉ đọc."""
    root = sessions_root or Path.home() / ".kiro/sessions/cli"
    proc_root = proc_root or Path("/proc")
    roots = {}
    for pid in pids:
        try: roots[pid] = _process_stamp(pid, proc_root)
        except (OSError, ValueError, IndexError): pass
    if not roots:
        return set()
    if session_id is not None:
        uuid.UUID(session_id)
        paths = [root / (session_id + ".lock")]
    else:
        paths = root.glob("*.lock")
    found = set()
    for path in paths:
        try:
            candidate = str(uuid.UUID(path.stem))
            lock = _metadata_json(path)
            metadata = _metadata_json(root / (candidate + ".json"))
            if not isinstance(lock, dict) or not isinstance(metadata, dict) or metadata.get("cwd") != cwd:
                continue
            pid = lock.get("pid")
            chain = {}
            for _ in range(128):
                if pid in chain: break
                chain[pid] = _process_stamp(pid, proc_root)
                if pid in roots:
                    if chain[pid] == roots[pid] and all(_process_stamp(p, proc_root) == value for p, value in chain.items()):
                        found.add(candidate)
                    break
                pid = chain[pid][0]
        except (OSError, ValueError, TypeError, IndexError, AttributeError):
            continue
    return found


def kiro_foreground_root(info, spec, *, proc_root=None):
    """Kiro có wrapper + chat + bun cùng foreground; lấy CLI trực tiếp dưới shell."""
    shell_pid = info.get("shell_pid")
    if type(shell_pid) is not int or shell_pid <= 0:
        raise Blocked("Kiro: thiếu shell PID")
    processes = [p for p in info["foreground_processes"] if cli_process(p.get("argv", []), spec)]
    roots = []
    for process in processes:
        parent = process.get("parent_pid", process.get("ppid"))
        if type(parent) is not int:
            try: parent = _process_stamp(process.get("pid"), proc_root or Path("/proc"))[0]
            except (OSError, ValueError, IndexError): continue
        if parent == shell_pid:
            roots.append(process)
    if len(roots) != 1:
        raise Blocked("Kiro: không xác định được CLI gốc duy nhất dưới shell của pane")
    return roots[0]


def verify_kiro_session(h, pane, spec, *, proc_root=None, sessions_root=None):
    info = h.call("pane", "process-info", "--pane", pane)["process_info"]
    process = kiro_foreground_root(info, spec, proc_root=proc_root)
    expected = spec.get("session_id")
    argv = process["argv"]
    positions = [i for i, arg in enumerate(argv) if arg == "--resume-id"]
    if positions and (len(positions) != 1 or len(argv) <= positions[0]+1 or
                      (expected is not None and argv[positions[0]+1] != expected)):
        raise Blocked("Kiro: argv resume-id khác sessions.json")
    # argv chỉ chứng minh lệnh đã gửi, không chứng minh phiên đã được mở.
    roots = {key: value for key, value in {"proc_root": proc_root,
             "sessions_root": sessions_root}.items() if value is not None}
    candidates = kiro_lock_sessions([process.get("pid")], spec["cwd"], session_id=expected, **roots)
    if not candidates:
        raise KiroSessionPending("Kiro: chưa có lock PID/cwd/session khớp")
    if len(candidates) != 1:
        raise Blocked("Kiro: không xác minh được lock PID/cwd/session duy nhất")
    if positions and argv[positions[0]+1] not in candidates:
        raise Blocked("Kiro: lock khác argv resume-id")
    return next(iter(candidates))


class Herdr:
    def server_ready(self, timeout_s=5):
        p = subprocess.run(["herdr", "status", "server"], capture_output=True,
                           text=True, timeout=timeout_s)
        return p.returncode == 0 and "status: running" in p.stdout and "endpoint_compatible: yes" in p.stdout

    def read(self, pane):
        p = subprocess.run(["herdr", "agent", "read", pane, "--source", "recent-unwrapped", "--lines", "80"],
                           capture_output=True, text=True, timeout=10)
        if p.returncode:
            raise Blocked("Không đọc được hộp thoại agent")
        return p.stdout

    def visible(self, pane):
        # Pane read vẫn dùng được sau khi CLI lỗi và trả lại shell.
        p = subprocess.run(["herdr", "pane", "read", pane, "--source", "visible", "--lines", "40"],
                           capture_output=True, text=True, timeout=10)
        if p.returncode:
            raise Blocked("Không đọc được trạng thái hiển thị của pane")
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
    expected_id = spec.get("session_id")
    matches = [a for a in agents if a.get("name") == name or
               (expected_id is not None and sid(a) == expected_id) or
               (spec["kind"] == "kiro" and a.get("pane_id") == spec["pane"])]
    if len(matches) > 1:
        raise Blocked(name + ": có nhiều pane nhận cùng danh tính")
    if not matches:
        return None
    a = matches[0]
    pane = a["pane_id"]
    if pane in PROTECTED or pane.startswith("w2:"):
        raise Blocked(name + ": pane bị bảo vệ")
    if a.get("workspace_id") != workspace and not (name == "la-lead" and spec["kind"] == "claude" and pane == "w1:pH"):
        raise Blocked(name + ": nằm ngoài workspace được phép")
    if a.get("agent") != spec["kind"] or (spec["kind"] != "kiro" and sid(a) != expected_id):
        raise Blocked(name + ": sai kind hoặc session")
    if a.get("name") not in {None, name}:
        raise Blocked(name + ": pane đang có tên agent khác")
    if a.get("foreground_cwd", a.get("cwd")) != spec["cwd"]:
        raise Blocked(name + ": cwd hiện tại khác sessions.json")
    return a


def process_flags(h, pane, spec):
    info = h.call("pane", "process-info", "--pane", pane)["process_info"]
    if spec["kind"] == "kiro":
        return flags_present(kiro_foreground_root(info, spec)["argv"], spec["launch_args"])
    for p in info["foreground_processes"]:
        argv = p.get("argv", [])
        if cli_process(argv, spec):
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


def conversation_locked(text):
    return "this conversation is open in another app" in " ".join(text.lower().split())


def lock_modal(text):
    """Tiêu đề + lựa chọn ở dòng riêng; không khớp câu trích trong transcript."""
    lines = [line.strip(" \t│┃║╭╮╰╯┌┐└┘─━") for line in text.lower().splitlines()]
    return (any(line.rstrip(".!:") == "this conversation is open in another app" for line in lines)
            and any(re.fullmatch(r"(?:\[f\]|f)(?:\s*[-:.)])?\s+fork(?:\s+(?:this\s+)?conversation)?", line)
                    for line in lines))


def bootstrap_network_error(text):
    flat = " ".join(text.lower().split())
    return ("account/read failed during tui bootstrap" in flat
            and "workspace routing discovery timed out" in flat)


def register_name(h, name, spec, pane, workspace):
    current = choose_agent(name, spec, h.call("agent", "list")["agents"], workspace)
    if current is None or current["pane_id"] != pane:
        raise Blocked(name + ": danh tính đổi trước khi đăng ký tên")
    if spec["kind"] == "kiro":
        verify_kiro_session(h, pane, spec)
    if current.get("name") != name:
        h.call("agent", "rename", pane, name)
        current = choose_agent(name, spec, h.call("agent", "list")["agents"], workspace)
        if current is None or current.get("name") != name or current["pane_id"] != pane:
            raise Blocked(name + ": chưa xác minh tên sau đăng ký")
        if spec["kind"] == "kiro":
            verify_kiro_session(h, pane, spec)


def saved_shell(h, name, spec, workspace, *, verified_lead=False):
    """Tái dùng đúng pane đã lưu, không để shell lỗi rồi tạo tab mới mỗi lần."""
    pane = spec["pane"]
    if pane in PROTECTED or pane.startswith("w2:"):
        raise Blocked(name + ": saved pane bị bảo vệ")
    # Không tái sử dụng shell lead ngoài workspace; ngoại lệ L-07 cần đúng session.
    lead_shell = verified_lead and name == "la-lead" and pane == "w1:pH" and spec["session_id"] == LEAD_ID
    if not pane.startswith(workspace + ":") and not lead_shell:
        return None
    result = h.call("pane", "get", pane, tolerate=True)
    if result.get("error", {}).get("code") == "pane_not_found":
        return None
    current = result.get("pane")
    if not current:
        raise Blocked(name + ": không xác minh được saved pane")
    if (current.get("agent") or current.get("name") not in {None, name}
            or (current.get("workspace_id") != workspace and not lead_shell)
            or current.get("foreground_cwd", current.get("cwd")) != spec["cwd"]
            or not shell_ready(h, pane)):
        raise Blocked(name + ": saved pane đã đổi chủ hoặc chưa về shell")
    return pane


def stop_idle(h, name, pane, spec, workspace, timeout, *, sleep=time.sleep, clock=time.monotonic):
    """Thoát CLI đúng session đang rảnh, không kill hoặc đóng pane."""
    if pane == os.environ.get("HERDR_PANE_ID"):
        raise Blocked(name + ": không tự dừng pane gọi script")

    def check():
        current = choose_agent(name, spec, h.call("agent", "list")["agents"], workspace)
        if current is None or current["pane_id"] != pane:
            raise Blocked(name + ": danh tính đổi trong lúc thoát")
        if spec["kind"] == "kiro":
            verify_kiro_session(h, pane, spec)
        locked = (spec["kind"] == "codex" and current.get("agent_status") in {"blocked", "unknown"}
                  and lock_modal(h.visible(pane)))
        if current.get("agent_status") not in {"idle", "done"} and not locked:
            raise Blocked(name + ": thay đổi trạng thái trong lúc thoát; không dừng")
        info = h.call("pane", "process-info", "--pane", pane)["process_info"]
        if not any(cli_process(p.get("argv", []), spec)
                   for p in info["foreground_processes"]):
            raise Blocked(name + ": foreground không còn là CLI đã xác minh")

    check()
    h.call("agent", "send-keys", pane, "ctrl+c")
    deadline = clock() + timeout
    second_at = clock() + min(2, timeout / 2)
    second = False
    while clock() < deadline:
        if shell_ready(h, pane):
            return
        if not second and clock() >= second_at:
            check()
            if spec["kind"] in {"claude", "kiro"}:
                if spec["kind"] == "kiro":
                    # Không gửi một slash command chưa được UI hiện tại hỗ trợ.
                    if not re.search(r"/quit\s+to\s+exit\b", h.visible(pane), re.IGNORECASE):
                        raise Blocked(name + ": Kiro không hiện /quit to exit; không đoán lệnh thoát")
                    check()
                h.call("agent", "prompt", pane, "/quit" if spec["kind"] == "kiro" else "/exit")
            else:
                h.call("agent", "send-keys", pane, "ctrl+c")
            second = True
        sleep(min(.5, max(0, deadline - clock())))
    raise Blocked(name + ": không về shell; không gửi lệnh resume")


def codex_pid(h, pane, spec):
    """Chỉ PID foreground của CLI trong pane, không tìm daemon dùng chung."""
    info = h.call("pane", "process-info", "--pane", pane)["process_info"]
    matches = [p for p in info["foreground_processes"]
               if p.get("argv") and Path(p["argv"][0]).name == "codex"
               and p["argv"][1:2] != ["app-server"]
               and flags_present(p["argv"], spec["launch_args"])]
    if len(matches) != 1 or type(matches[0].get("pid")) is not int or matches[0]["pid"] <= 0:
        raise Blocked("Không xác định được đúng PID Codex/cờ trong pane")
    return matches[0]["pid"]


def codex_rollouts(pid, *, sessions_root=None, timeout_s=5):
    """Chỉ metadata rollout đang mở bởi PID đã xác minh; không đọc hội thoại."""
    root = (sessions_root or CODEX_SESSIONS).resolve()
    try:
        process = subprocess.run(["lsof", "-nP", "-a", "-p", str(pid), "-Fpn"],
                                 capture_output=True, text=True, timeout=timeout_s)
    except (OSError, subprocess.TimeoutExpired):
        raise Blocked("Không chạy được lsof trong thời hạn; không đoán session fork") from None
    if process.returncode not in {0, 1}:
        raise Blocked("Không đọc được metadata lsof của Codex")
    owner = None
    found = {}
    for line in process.stdout.splitlines():
        if line.startswith("p"):
            owner = line[1:]
        elif line.startswith("n") and owner == str(pid):
            path = Path(line[1:])
            match = ROLLOUT_ID.fullmatch(path.name)
            if not match or not path.is_absolute() or path.is_symlink():
                continue
            resolved = path.resolve()
            if not resolved.is_relative_to(root):
                continue
            try:
                metadata = resolved.stat()
            except FileNotFoundError:
                continue
            if stat.S_ISREG(metadata.st_mode):
                found[match[1]] = max(found.get(match[1], -1), metadata.st_mtime_ns)
    return found


def wait_ready(h, name, pane, spec, timeout=90, sleep=time.sleep, *, clock=time.monotonic,
               save=None, log=print, session_reader=None):
    deadline = clock() + timeout
    trusted_once = False
    fork_pid = None
    previous_rollouts = set()
    old_id = spec["session_id"]
    session_reader = session_reader or codex_rollouts
    phase = "agent_detection"
    previous_phase = None
    if pane in PROTECTED or pane.startswith("w2:"):
        raise Blocked(name + ": pane bị bảo vệ")
    while clock() < deadline:
        a = h.call("pane", "get", pane)["pane"]
        if not a.get("agent") and shell_ready(h, pane):
            if fork_pid is not None:
                raise Blocked(name + ": CLI thoát sau fork chưa xác minh; không retry session cũ")
            if spec["kind"] == "codex" and bootstrap_network_error(h.visible(pane)):
                raise BootstrapNetworkError(name + ": workspace routing discovery timed out; CLI đã về shell")
            raise Blocked(name + ": CLI đã thoát về shell; lỗi không nằm trong allowlist retry")
        if a.get("agent"):
            if a["agent"] != spec["kind"]:
                raise Blocked(name + ": khởi động nhầm session")
            if spec["kind"] == "kiro":
                if a.get("foreground_cwd", a.get("cwd")) != spec["cwd"]:
                    raise Blocked(name + ": Kiro khởi động sai cwd")
                if a.get("agent_status") in {"idle", "done"} and process_flags(h, pane, spec):
                    try:
                        new_id = verify_kiro_session(h, pane, spec)
                    except KiroSessionPending:
                        # Cả --resume-id và --resume đều phải chờ lock, không tin argv.
                        phase = "kiro_session_lock"
                    else:
                        if spec.get("session_id") is None:
                            if save is None: raise Blocked(name + ": thiếu hàm lưu session Kiro")
                            spec["session_id"] = new_id
                            save()
                        return
            if fork_pid is not None:
                phase = "fork_rollout"
                if codex_pid(h, pane, spec) != fork_pid:
                    raise Blocked(name + ": PID đổi trong lúc fork; không nhận session khác")
                candidates = session_reader(fork_pid, timeout_s=max(.01, min(5, deadline - clock())))
                candidates = {key: value for key, value in candidates.items()
                              if key not in previous_rollouts and key != old_id}
                if candidates:
                    phase = "fork_metadata"
                    newest = max(candidates.values())
                    ids = [key for key, value in candidates.items() if value == newest]
                    if len(ids) != 1:
                        raise Blocked(name + ": rollout mới nhất không duy nhất")
                    new_id = ids[0]
                    uuid.UUID(new_id)
                    if sid(a) not in {None, old_id, new_id}:
                        raise Blocked(name + ": metadata session không khớp rollout fork")
                    if sid(a) == new_id:
                        spec["session_id"] = new_id
                        try:
                            save()
                        except OSError as error:
                            raise Blocked(f"{name}: fork {old_id} -> {new_id} đã xác minh nhưng chưa lưu sessions.json ({type(error).__name__})") from None
                        log(f"FORK: {name}: pane={pane} pid={fork_pid} session_id {old_id} -> {new_id}; đã lưu sessions.json")
                        fork_pid = None
                if fork_pid is not None:
                    if phase != previous_phase:
                        log(f"READY_WAIT: {name}: pane={pane} phase={phase}")
                        previous_phase = phase
                    sleep(1)
                    continue
            if spec["kind"] != "kiro" and sid(a) and sid(a) != spec["session_id"]:
                raise Blocked(name + ": khởi động nhầm session")
            # Chỉ màn hình hiện tại, không recent scrollback. Herdr có thể nhận modal
            # lock là idle/done; khi đó cần cả tiêu đề và dòng phím fork riêng.
            status = a.get("agent_status")
            text = h.visible(pane) if status != "working" else ""
            locked = lock_modal(text)
            if spec["kind"] == "codex" and locked:
                if save is None:
                    raise Blocked(name + ": thiếu hàm lưu sessions.json; không fork")
                if spec["session_id"] != old_id or fork_pid is not None:
                    raise Blocked(name + ": fork vẫn bị khoá; không fork lần hai")
                fork_pid = codex_pid(h, pane, spec)
                previous_rollouts = set(session_reader(fork_pid, timeout_s=max(.01, min(5, deadline - clock()))))
                h.call("agent", "send-keys", pane, "f")
                log(f"FORK_WAIT: {name}: pane={pane} pid={fork_pid}; bấm f cho đúng hộp thoại khoá phiên")
                sleep(1)
                continue
            if spec["kind"] != "kiro" and sid(a) is not None and sid(a) == spec["session_id"] and status in {"idle", "done"}:
                if process_flags(h, pane, spec):
                    return
            if status == "blocked":
                # Không ghi transcript ra log.
                if spec["kind"] == "claude" and not trusted_once and trusted_dialog(text, spec["cwd"]):
                    h.call("agent", "send-keys", pane, "down", "enter")
                    trusted_once = True
                else:
                    raise Blocked(name + ": hộp thoại cần kiểm tra, không tự trả lời")
            if spec["kind"] != "kiro":
                phase = "metadata" if sid(a) != spec["session_id"] else "ready_status"
        if phase != previous_phase:
            log(f"READY_WAIT: {name}: pane={pane} phase={phase}")
            previous_phase = phase
        sleep(1)
    raise Blocked(name + f": hết hạn chờ ready hoặc xác minh rollout fork (phase={phase}); không xoá lock, không dừng daemon")


def restore_agent(h, name, spec, config, workspace, save, log, *, sleep=None, clock=None):
    sleep, clock = sleep or time.sleep, clock or time.monotonic
    # Đọc lại để tránh dùng trạng thái cũ trước khi dừng agent.
    live = choose_agent(name, spec, h.call("agent", "list")["agents"], workspace)
    if live is not None:
        pane = live["pane_id"]
        if spec["kind"] == "kiro":
            verified_id = verify_kiro_session(h, pane, spec)
            if spec.get("session_id") is None:
                spec["session_id"] = verified_id
        spec["pane"] = pane
        save()
        # Đặt lại tên cả khi agent đang working/thiếu cờ: không gửi phím hay ngắt lượt.
        register_name(h, name, spec, pane, workspace)
        if process_flags(h, pane, spec):
            modal = (spec["kind"] == "codex" and live.get("agent_status") in {"idle", "done"}
                     and lock_modal(h.visible(pane)))
            try:
                if live.get("agent_status") in {None, "unknown", "blocked"} or modal:
                    wait_ready(h, name, pane, spec, config["ready_timeout_s"], save=save, log=log,
                               sleep=sleep, clock=clock)
                    register_name(h, name, spec, pane, workspace)
                    log(name + ": ready sau xử lý hộp thoại; đúng session và cờ")
                else:
                    log(name + ": đúng session và cờ; giữ nguyên")
                return
            except BootstrapNetworkError:
                log(f"BOOTSTRAP_RETRY: {name}: pane={pane}; Herdr resume lỗi mạng, đã về shell")
                sleep(config.get("bootstrap_retry_s", 10))
                live = None
        # Hộp thoại khoá Codex chưa có lượt chạy; có thể thoát CLI rồi mở đúng cờ.
        if live is not None:
            locked = (spec["kind"] == "codex" and live.get("agent_status") in {"blocked", "unknown"}
                      and lock_modal(h.visible(pane)))
            if live.get("agent_status") not in {"idle", "done"} and not locked:
                raise Blocked(name + ": thiếu cờ nhưng đang working/blocked/unknown; không dừng")
            stop_idle(h, name, pane, spec, workspace, config.get("exit_timeout_s", 15),
                      sleep=sleep, clock=clock)
    else:
        pane = saved_shell(h, name, spec, workspace)
        if pane is None:
            result = h.call("tab", "create", "--workspace", workspace, "--cwd", spec["cwd"],
                            "--label", name, "--no-focus")
            pane = result["root_pane"]["pane_id"]
        if pane in PROTECTED or pane.startswith("w2:") or not pane.startswith(workspace + ":"):
            raise Blocked(name + ": Herdr trả pane ngoài workspace được phép")
        spec["pane"] = pane
        save()
    if not shell_ready(h, pane):
        raise Blocked(name + ": pane không ở shell")
    if spec["kind"] == "codex":
        sleep(config["lock_wait_s"])
    attempts = config.get("bootstrap_attempts", 3) if spec["kind"] == "codex" else 1
    # Retry dùng chung deadline, không nhân ready_timeout lên ba lần khi mạng lỗi.
    start_deadline = clock() + config["ready_timeout_s"]
    for attempt in range(attempts):
        # Sau backoff phải xác minh lại shell/cwd; không dùng snapshot cũ để start.
        if saved_shell(h, name, spec, workspace, verified_lead=live is not None) != pane:
            raise Blocked(name + ": pane đổi trước start; không mở pane khác")
        remaining = start_deadline - clock()
        if remaining <= 0:
            raise Blocked(name + ": hết thời hạn khởi động/retry; giữ pane để lead kiểm tra")
        try:
            if spec["kind"] == "kiro":
                # Đường đã chạy thật: Herdr agent start chưa rõ có tự thêm chat.
                # saved_shell ở trên đã xác minh pane/cwd; không dùng cd hoặc shell snippet.
                h.call("pane", "run", pane, shlex.join([executable(spec), *resume_args(spec)]),
                       tolerate=True, timeout_s=min(40, remaining))
            else:
                h.call("agent", "start", name, "--kind", spec["kind"], "--pane", pane,
                   "--timeout", str(max(1, int(min(30, remaining) * 1000))), "--", *resume_args(spec),
                   tolerate=True, timeout_s=min(40, remaining))
        except subprocess.TimeoutExpired:
            # start có thể đã mở CLI rồi; kiểm đúng pane, không start trùng.
            log("START_WAIT: " + name + ": Herdr start timeout; kiểm pane đã tạo")
        try:
            wait_ready(h, name, pane, spec, max(0, start_deadline - clock()), save=save, log=log,
                       sleep=sleep, clock=clock)
            break
        except BootstrapNetworkError:
            if attempt + 1 == attempts:
                raise Blocked(name + f": mạng bootstrap chưa sẵn sàng sau {attempts} lần; giữ shell pane={pane}, không tạo pane khác")
            log(f"BOOTSTRAP_RETRY: {name}: pane={pane} attempt={attempt + 2}/{attempts}; chờ mạng, không mở pane khác")
            sleep(min(config.get("bootstrap_retry_s", 10), max(0, start_deadline - clock())))
    register_name(h, name, spec, pane, workspace)
    log(name + ": resume đúng session và cờ, ready")


def restore(h, config, sessions, save, *, start_watchdog=False, log=print):
    workspaces = h.call("workspace", "list")["workspaces"]
    matches = [w for w in workspaces if w.get("label") == config["workspace_label"]]
    if len(matches) > 1:
        raise Blocked("Workspace trùng tên")
    workspace = matches[0]["workspace_id"] if matches else None
    agents = h.call("agent", "list")["agents"]
    selected, blocked, restored = {}, {}, []

    def record_blocked(name, error):
        reason = str(error) if isinstance(error, Blocked) else type(error).__name__
        if reason.startswith(name + ": "):
            reason = reason[len(name) + 2:]
        blocked[name] = reason
        log("BLOCKED: " + name + ": " + reason)

    # Kiểm tất cả danh tính trước khi sửa pane, nhưng lỗi chỉ chặn agent tương ứng.
    failures = (Blocked, OSError, KeyError, ValueError, subprocess.SubprocessError)
    for name, spec in sessions["agents"].items():
        if not spec.get("enabled"):
            continue
        try:
            selected[name] = choose_agent(name, spec, agents, workspace)
            if selected[name] is None:
                if any(a.get("pane_id") == spec["pane"] for a in agents):
                    raise Blocked("saved pane giữ agent khác/thiếu session ID")
                if name == "la-lead" and spec["kind"] == "claude" and any(a.get("pane_id") == "w1:pH" for a in agents):
                    raise Blocked("w1:pH giữ session khác; không phục hồi lead trùng")
        except failures as error:
            record_blocked(name, error)
    if workspace is None:
        result = h.call("workspace", "create", "--cwd", str(ROOT), "--label", config["workspace_label"], "--no-focus")
        workspace = result["workspace"]["workspace_id"]
    sessions["workspace"] = workspace
    for name, spec in sessions["agents"].items():
        if not spec.get("enabled") or name in blocked:
            continue
        try:
            restore_agent(h, name, spec, config, workspace, save, log)
            restored.append(name)
        except failures as error:
            record_blocked(name, error)
    if start_watchdog:
        subprocess.run(["systemctl", "--user", "start", config["watchdog_timer"]], check=True, timeout=15)
    if "la-lead" in restored:
        lead = sessions["agents"]["la-lead"]["pane"]
        message = ("Team-up đã kiểm " + str(len(restored)) + " agent đúng cờ. "
                   + ("BLOCKED: " + ", ".join(blocked) + ". " if blocked else "")
                   + "Đọc status/, handoff/ và ops/team-up.log ở /home/duckcy/work/live-assistant, "
                     "kiểm tra output mới rồi giao việc tiếp.")
        try:
            h.call("agent", "prompt", lead, message)
            log("SUBMITTED: đã gửi lead; còn chờ xác minh output mới/reboot")
        except failures as error:
            record_blocked("la-lead", error)
    else:
        log("NOTIFY: lead chưa ready; không gửi vào pane lead bị chặn")
    if blocked:
        raise Blocked("Khôi phục một phần; BLOCKED: " + ", ".join(blocked))


def check_live(h, config, sessions):
    """Chỉ đọc danh tính ba Kiro. Không lưu/rename/start/prompt/phím/service."""
    workspaces = h.call("workspace", "list")["workspaces"]
    matches = [w["workspace_id"] for w in workspaces if w.get("label") == config["workspace_label"]]
    if len(matches) != 1:
        raise Blocked("check-live: workspace chưa duy nhất")
    agents = h.call("agent", "list")["agents"]
    result = {"mode": "check-live", "ok": True, "agents": {}}
    for name in ("la-lead", "la-voice", "la-frontend"):
        try:
            spec = sessions["agents"][name]
            if spec["kind"] != "kiro" or not spec.get("enabled"):
                raise Blocked("Chưa cấu hình Kiro enabled")
            live = choose_agent(name, spec, agents, matches[0])
            if live is None: raise Blocked("Không thấy agent đã cấu hình")
            pane = live["pane_id"]
            verified = verify_kiro_session(h, pane, spec)
            if not process_flags(h, pane, spec): raise Blocked("Thiếu cờ đã cấu hình")
            result["agents"][name] = {"ok": True, "pane": pane, "cwd": spec["cwd"],
                                      "session_id": verified, "status": live.get("agent_status")}
        except (Blocked, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            result["ok"] = False
            result["agents"][name] = {"ok": False, "reason": str(error) if isinstance(error, Blocked) else type(error).__name__}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=Path(__file__).with_name("team.toml"))
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check-live", action="store_true")
    p.add_argument("--start-watchdog", action="store_true")
    args = p.parse_args()
    config, sessions, path = load_config(args.config)
    if args.check_live:
        if args.start_watchdog:
            raise Blocked("check-live không được bật watchdog")
        if os.environ.get("HERDR_ENV") != "1":
            raise Blocked("check-live cần môi trường Herdr")
        result = check_live(Herdr(), config, sessions)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if not result["ok"]: raise SystemExit(1)
        return
    if not args.apply:
        print(json.dumps({"mode": "plan", "agents": {n: {"pane": a["pane"], "cwd": a["cwd"],
              "argv": [executable(a), *resume_args(a)]} for n, a in sessions["agents"].items() if a.get("enabled")}},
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
            restore(h, config, sessions, save, start_watchdog=args.start_watchdog, log=log)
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
