"""Chạy bộ QA/fake trên root chỉ định, xuất báo cáo; không nghiệm thu live."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

OFFLINE_GUARD = r'''
import os, sys
_keys = {os.path.realpath(os.path.expanduser(path)) for path in (
    "~/.config/shopaikey/key", "~/.config/shopaikey/live-assistant.key")}
def _guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)) and os.path.realpath(os.fsdecode(args[0])) in _keys:
        raise RuntimeError("offline_check_forbids_real_key")
    if event in {"socket.connect", "socket.bind", "socket.sendto"}:
        address = args[-1]
        if not isinstance(address, tuple) or address[0] not in {"127.0.0.1", "::1"}:
            raise RuntimeError("offline_check_requires_loopback")
    if event == "socket.getaddrinfo" and args[0] not in {"127.0.0.1", "::1", "localhost", None}:
        raise RuntimeError("offline_check_forbids_external_dns")
sys.addaudithook(_guard)
'''


def git(root, *args):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=5)
    return result.stdout.strip() if result.returncode == 0 else None


def checks(root, scratch, qa_root=None):
    qa_root = qa_root or root
    # Dùng bench mới của QA, nhưng module server bắt buộc thuộc cây được kiểm.
    # Không để pythonpath trong pytest.ini kéo runtime sang worktree QA.
    code = OFFLINE_GUARD + f'''
sys.path.insert(0, {str(qa_root)!r})
import bench
sys.path.insert(0, {str(root)!r})
from pathlib import Path
import importlib
for name in ('server.app.session', 'server.brain.session'):
    module = importlib.import_module(name)
    assert Path(module.__file__).resolve().is_relative_to(Path({str(root)!r})), 'wrong_runtime_tree'
import pytest
raise SystemExit(pytest.main(sys.argv[1:]))
'''
    base = [sys.executable, "-c", code, "-q", "-p", "no:cacheprovider", "-o", "pythonpath=" + str(root)]
    return [
        ("qa_offline", qa_root / "tests/pytest.ini", base + ["-c", str(qa_root / "tests/pytest.ini"), str(qa_root / "tests"), "--basetemp=" + str(scratch / "qa")]),
        ("app_fake_websocket", root / "server/app/tests/test_ws.py", base + [str(root / "server/app/tests"), "--basetemp=" + str(scratch / "app")]),
        ("brain_runtime_mock", root / "server/brain/test_runtime.py", base + [str(root / "server/brain/test_runtime.py"), "--basetemp=" + str(scratch / "brain")]),
        ("brain_session_mock", root / "server/brain/test_session.py", base + [str(root / "server/brain/test_session.py"), "--basetemp=" + str(scratch / "session")]),
        ("brain_config_mock", root / "server/brain/test_config.py", base + [str(root / "server/brain/test_config.py"), "--basetemp=" + str(scratch / "config")]),
        ("brain_app_adapter_mock", root / "server/brain/test_app_adapter.py", base + [str(root / "server/brain/test_app_adapter.py"), "--basetemp=" + str(scratch / "adapter")]),
        ("click_dsp_mock", qa_root / "bench/calibration/dsp.test.mjs", ["node", "--test", str(qa_root / "bench/calibration/dsp.test.mjs")]),
    ]


def run(root, output, qa_root=None):
    root, output = root.resolve(), output.resolve()
    qa_root = qa_root.resolve() if qa_root else root
    output.parent.mkdir(parents=True, exist_ok=True)
    scratch = output.parent / ".checks-work"
    scratch.mkdir(exist_ok=True)
    before = git(root, "rev-parse", "HEAD")
    trees = {name: git(root, "rev-parse", "HEAD:" + name) for name in
             ("tests", "bench", "server/app", "server/brain", "server/voice", "config", "profiles")}
    report = dict(schema_version=1, recorded_at=subprocess.check_output(["date", "-Is"], text=True).strip(),
                  root=str(root), source_head_before=before, source_trees_before=trees,
                  source_dirty_before=bool(git(root, "status", "--porcelain", "--", "tests", "bench", "server/app", "server/brain")),
                  mode="offline_and_local_fake", acceptance="UNASSESSED", api_calls=0,
                  qa_root=str(qa_root), qa_head=git(qa_root, "rev-parse", "HEAD"),
                  qa_dirty=bool(git(qa_root, "status", "--porcelain", "--", "tests", "bench")),
                  python_executable=sys.executable, python_version=sys.version.split()[0],
                  python_test_guard="loopback_only_and_no_real_key_read", checks=[])
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(scratch))
    for name, required, command in checks(root, scratch, qa_root):
        if not required.exists():
            report["checks"].append(dict(name=name, status="UNRUN", reason="component_not_in_tested_tree"))
            continue
        try:
            process = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, timeout=120)
            # Không ghi raw log/traceback: có thể chứa nội dung fixture hoặc path cá nhân.
            text = process.stdout + process.stderr
            counts = {}
            for count, label in re.findall(r"\b(\d+) (passed|failed|skipped|errors?)\b", text):
                counts[label] = int(count)
            if name == "click_dsp_mock":
                for label, count in re.findall(r"(?:ℹ|#) (tests|pass|fail) (\d+)", text):
                    counts[label] = int(count)
            failed_cases = []
            for line in text.splitlines():
                match = re.match(r"FAILED ([A-Za-z0-9_./:-]+)", line)
                if match:
                    failed_cases.append(match[1])  # Không giữ param payload / assertion value.
            report["checks"].append(dict(name=name, status="PASS" if process.returncode == 0 else "FAIL",
                                         exit_code=process.returncode, counts=counts, failed_cases=failed_cases))
        except (OSError, subprocess.TimeoutExpired):
            report["checks"].append(dict(name=name, status="FAIL", reason="runner_unavailable_or_timeout"))
    report["source_head_after"] = git(root, "rev-parse", "HEAD")
    report["source_trees_changed"] = [name for name, tree in trees.items() if git(root, "rev-parse", "HEAD:" + name) != tree]
    report["source_stable"] = not report["source_trees_changed"]
    report["g2_acceptance"] = {code: "UNRUN" for code in ("G2-01", "G2-02", "G2-03", "G2-04", "G2-05")}
    report["limitations"] = ["fake_provider_not_model_quality", "no_browser_or_device_proof", "no_10_minute_owner_session",
                             "no_shop_usage_reconciliation", "voice_port_and_page_port_are_fakes",
                             "optional_real_voice_dependencies_may_be_skipped"]
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"report": str(output), "checks": report["checks"], "acceptance": "UNASSESSED"}, ensure_ascii=False))
    return 1 if not report["source_stable"] or any(c["status"] == "FAIL" for c in report["checks"]) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--qa-root", type=Path, help="Bộ test/bench QA nếu chưa được gộp; runtime vẫn từ --root")
    args = parser.parse_args()
    raise SystemExit(run(args.root, args.output, args.qa_root))


if __name__ == "__main__":
    main()
