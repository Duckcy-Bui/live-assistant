"""Probe fixture observe: giữ test body, chờ completion/lỗi và watchdog ngoài.

Không tạo BrainEngine/kho/phiên; dynamic probe chỉ dùng Future và Event.
"""
import ast
import asyncio
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
BASE = "1a9356cdc1b2cbbb6927caca0e2b69c2361dd84d"
FILE = "server/brain/test_observe.py"
EOF_FILE = "server/brain/test_probe_t540.py"
EOF_TEST = "test_cancelled_delivery_waits_for_physical_eof_before_usage_or_cleanup"
TARGETS = {"test_no_observe_while_turn_pending_or_engine_busy_or_draft",
           "test_no_stuck_inference_from_live_assistant_page_interaction"}


def source_checks():
    old = ast.parse(subprocess.check_output(["git", "show", BASE+":"+FILE], cwd=ROOT, text=True))
    new = ast.parse((ROOT/FILE).read_text())
    def tests(tree):
        return {node.name: node for node in ast.walk(tree)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")}
    before, after = tests(old), tests(new)
    assert before.keys() == after.keys()
    count = 0
    for name, node in before.items():
        current = copy.deepcopy(after[name])
        if name in TARGETS:
            assert ast.unparse(current.body[0]) == "self.engine.timers = ManualTimers()"
            current.body.pop(0)
        assert ast.dump(node) == ast.dump(current), name
        count += sum(isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                     and n.func.attr.startswith("assert")) for n in ast.walk(node))
    eof_old = ast.parse(subprocess.check_output(["git", "show", BASE+":"+EOF_FILE], cwd=ROOT, text=True))
    eof_new = ast.parse((ROOT/EOF_FILE).read_text())
    old_tests, new_tests = tests(eof_old), tests(eof_new)
    assert old_tests.keys() == new_tests.keys()
    eof_assertions = 0
    class NormalizeOldWaits(ast.NodeTransformer):
        def visit_Await(self, node):
            call = node.value
            if isinstance(call, ast.Call) and ast.unparse(call.func) == "asyncio.wait_for" and len(call.args) == 2 and ast.unparse(call.args[1]) == "3":
                inner = ast.unparse(call.args[0])
                assert inner in {"reading.wait()", "task"}
                return ast.parse("await "+("asyncio.shield(task)" if inner == "task" else inner)).body[0].value
            return self.generic_visit(node)
    for name, node in old_tests.items():
        current = copy.deepcopy(new_tests[name])
        baseline = copy.deepcopy(node)
        if name == EOF_TEST:
            wrapper = current.body.pop()
            assert isinstance(wrapper, ast.Try) and not wrapper.handlers and not wrapper.orelse
            outer = wrapper.body[0]
            assert isinstance(outer, ast.AsyncWith) and ast.unparse(outer.items[0].context_expr) == "asyncio.timeout(FIXTURE_TIMEOUT_S)"
            expected = ast.parse("eof.set()\nawait asyncio.wait_for(asyncio.shield(task), FIXTURE_TIMEOUT_S)").body
            assert [ast.dump(n) for n in wrapper.finalbody] == [ast.dump(n) for n in expected]
            current.body.extend(outer.body + wrapper.body[1:])
            baseline = NormalizeOldWaits().visit(baseline)
        assert ast.dump(baseline) == ast.dump(current), name
        eof_assertions += sum(isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                              and n.func.attr.startswith("assert")) for n in ast.walk(node))
    # Mọi code sản phẩm/timer/policy bên ngoài hai file test phải nguyên so nền.
    changed = subprocess.check_output(["git", "diff", BASE, "--name-only"], cwd=ROOT, text=True).splitlines()
    assert all(p in {FILE, EOF_FILE} or p.startswith("server/brain/reviews/") for p in changed), changed
    return {"base": BASE, "file": FILE, "tests_preserved": len(before), "assertions_preserved": count,
            "only_added_test_steps": sorted(TARGETS), "source_sha256": hashlib.sha256((ROOT/FILE).read_bytes()).hexdigest(),
            "eof_file": EOF_FILE, "eof_tests_preserved": len(old_tests), "eof_assertions_preserved": eof_assertions,
            "eof_source_sha256": hashlib.sha256((ROOT/EOF_FILE).read_bytes()).hexdigest()}


async def probes():
    from server.brain import test_observe as fixture
    loop = asyncio.get_running_loop()
    results = []

    class Gate(asyncio.Future):
        def __init__(self):
            super().__init__(); self.awaited = asyncio.Event()
        def add_done_callback(self, callback, *, context=None):
            self.awaited.set()
            return super().add_done_callback(callback, context=context)

    observer, tts = Gate(), Gate()
    case = NS(obs=NS(task=observer), voice=NS(streams=[NS(tts=tts)]))
    work = asyncio.create_task(fixture.ObserveTests.finish(case))
    try:
        await asyncio.wait_for(observer.awaited.wait(), 1)
        assert not work.done()
        observer.set_result(None)
        await asyncio.wait_for(tts.awaited.wait(), 1)
        assert not work.done(), "finish đã bỏ chờ TTS"
        tts.set_result(None)
        await asyncio.wait_for(work, 1)
        results.append("waits_observer_then_tts_completion")
    finally:
        work.cancel(); observer.cancel(); tts.cancel()
        await asyncio.gather(work, observer, tts, return_exceptions=True)

    failed = loop.create_future(); failed.set_exception(RuntimeError("fixture_observe_failed"))
    try:
        await fixture.ObserveTests.finish(NS(obs=NS(task=failed), voice=NS(streams=[])))
    except RuntimeError as error:
        assert str(error) == "fixture_observe_failed"
        results.append("completed_task_error_is_not_swallowed")
    else:
        raise AssertionError("finish đã bỏ lỗi task hoàn thành")

    for stage in ("observer", "tts"):
        gate = loop.create_future()
        case = NS(obs=NS(task=gate if stage == "observer" else None),
                  voice=NS(streams=[] if stage == "observer" else [NS(tts=gate)]))
        try:
            with patch.object(fixture.fixtures, "FIXTURE_TIMEOUT_S", .03):
                async with asyncio.timeout(1) as outer:
                    try:
                        await fixture.ObserveTests.finish(case)
                    except TimeoutError:
                        assert not outer.expired() and not gate.cancelled()
                        results.append("outer_watchdog_covers_"+stage)
                    else:
                        raise AssertionError("watchdog không bắt fixture treo: "+stage)
        finally:
            gate.cancel()
    assert len(results) == 4
    return results


def main():
    output = Path(sys.argv[1]).resolve()
    assert not output.exists()
    blocked = []
    private = (Path.home()/".config/shopaikey", Path("/home/duckcy/work/live-assistant/data"), ROOT/"data")
    def audit(event, args):
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.path.abspath(os.fsdecode(args[0])))
            if any(path == p or path.is_relative_to(p) for p in private):
                blocked.append("private_file"); raise RuntimeError("probe_private_file")
        if event in {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto", "socket.sendmsg"}:
            blocked.append(event); raise RuntimeError("probe_no_socket")
    sys.addaudithook(audit)
    sys.path.insert(0, str(ROOT))
    result = source_checks()
    result.update(probes=asyncio.run(probes()), blocked_attempts=blocked,
                  audit_scope="Current Python process; child git is not audited")
    with output.open("x") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2); handle.write("\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
