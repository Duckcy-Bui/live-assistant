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
_key = os.path.realpath(os.path.expanduser("~/.config/shopaikey/key"))
def _guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)) and os.path.realpath(os.fsdecode(args[0])) == _key:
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


def checks(root, scratch):
    code = OFFLINE_GUARD + "\nimport pytest; raise SystemExit(pytest.main(sys.argv[1:]))\n"
    base = [sys.executable, "-c", code, "-q", "-p", "no:cacheprovider"]
    return [
        ("qa_offline", root / "tests/pytest.ini", base + ["-c", str(root / "tests/pytest.ini"), str(root / "tests"), "--basetemp=" + str(scratch / "qa")]),
        ("app_fake_websocket", root / "server/app/tests/test_ws.py", base + [str(root / "server/app/tests"), "--basetemp=" + str(scratch / "app")]),
        ("brain_runtime_mock", root / "server/brain/test_runtime.py", base + [str(root / "server/brain/test_runtime.py"), "--basetemp=" + str(scratch / "brain")]),
        ("click_dsp_mock", root / "bench/calibration/dsp.test.mjs", ["node", "--test", str(root / "bench/calibration/dsp.test.mjs")]),
    ]


def run(root, output):
    root, output = root.resolve(), output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    scratch = output.parent / ".checks-work"
    scratch.mkdir(exist_ok=True)
    before = git(root, "rev-parse", "HEAD")
    trees = {name: git(root, "rev-parse", "HEAD:" + name) for name in ("tests", "bench", "server/app", "server/brain")}
    report = dict(schema_version=1, recorded_at=subprocess.check_output(["date", "-Is"], text=True).strip(),
                  root=str(root), source_head_before=before, source_trees_before=trees,
                  source_dirty_before=bool(git(root, "status", "--porcelain", "--", "tests", "bench", "server/app", "server/brain")),
                  mode="offline_and_local_fake", acceptance="UNASSESSED", api_calls=0,
                  python_test_guard="loopback_only_and_no_real_key_read", checks=[])
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for name, required, command in checks(root, scratch):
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
            report["checks"].append(dict(name=name, status="PASS" if process.returncode == 0 else "FAIL",
                                         exit_code=process.returncode, counts=counts))
        except (OSError, subprocess.TimeoutExpired):
            report["checks"].append(dict(name=name, status="FAIL", reason="runner_unavailable_or_timeout"))
    report["source_head_after"] = git(root, "rev-parse", "HEAD")
    report["source_trees_changed"] = [name for name, tree in trees.items() if git(root, "rev-parse", "HEAD:" + name) != tree]
    report["g2_acceptance"] = {code: "UNRUN" for code in ("G2-01", "G2-02", "G2-03", "G2-04", "G2-05")}
    report["limitations"] = ["fake_provider_not_model_quality", "no_browser_or_device_proof", "no_10_minute_owner_session",
                             "no_shop_usage_reconciliation", "PRE_orchestrator_requires_runtime_tests"]
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"report": str(output), "checks": report["checks"], "acceptance": "UNASSESSED"}, ensure_ascii=False))
    return 1 if any(c["status"] == "FAIL" for c in report["checks"]) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.root, args.output))


if __name__ == "__main__":
    main()
