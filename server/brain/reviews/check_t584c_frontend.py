"""Review độc lập T5.84c: AST assertion/policy và probe helper; không sửa peer.

Không tạo BrainEngine/AppSession/kho dữ liệu; dynamic probe chỉ dùng Future,
Event và timer fixture. Output mới ngoài cây mã do caller chọn.
"""
import ast
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
CANDIDATE = "141c9212bb5cb8f417b89adcf30f2f8757c2dc20"
BASE = "7e4c3cc0e5ebc07ae2a1dc44078c8d64416e0d71"
FILES = ("server/brain/test_session.py", "server/brain/test_memory_runtime.py",
         "server/brain/test_fallback_metadata.py")


def source_checks():
    def assertions(text):
        result = []
        for fn in ast.walk(ast.parse(text)):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name.startswith("test_"):
                for n in ast.walk(fn):
                    if isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith("assert")):
                        result.append((fn.name, ast.dump(n, include_attributes=False)))
        return result
    def policy_calls(text):
        return [ast.dump(n, include_attributes=False) for n in ast.walk(ast.parse(text))
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id in {"Policy", "SessionPolicy", "replace"}]
    rows = []
    for file in FILES:
        old = subprocess.check_output(["git", "show", BASE+":"+file], cwd=ROOT, text=True)
        peer = subprocess.check_output(["git", "show", CANDIDATE+":"+file], cwd=ROOT, text=True)
        current = (ROOT/file).read_text()
        before, after = assertions(old), assertions(current)
        assert before == after and current == peer
        assert policy_calls(old) == policy_calls(current)
        rows.append(dict(file=file, assertions=len(after), policy_calls_unchanged=True,
                         ast_sha256=hashlib.sha256(json.dumps(after).encode()).hexdigest()))
    assert [x["assertions"] for x in rows] == [94, 86, 38]
    changed = subprocess.check_output(["git", "diff", CANDIDATE+"^", CANDIDATE, "--name-only"], cwd=ROOT, text=True).splitlines()
    assert all(p in FILES or p.startswith("server/brain/reviews/") for p in changed)
    return rows


async def probes():
    # Chỉ import định nghĩa fixture, không gọi setUp hoặc runtime factory.
    from server.brain import test_session as fixture
    from server.brain.testing_timers import ManualTimers
    results = []
    loop = asyncio.get_running_loop()

    class TtsGate(asyncio.Future):
        def add_done_callback(self, fn, *, context=None):
            awaited.set()
            return super().add_done_callback(fn, context=context)

    awaited = asyncio.Event()
    tts = TtsGate()
    generation = loop.create_future()
    end = asyncio.Event(); end.set()
    case = fixture.SessionTests()
    case.engine = NS(poisoned=False)
    case.brain = NS(draft=NS(result=object(), error=None, task=generation,
                            speech=NS(end_called=end, ended=True, tts=tts)))
    ready = asyncio.create_task(case.draft_ready())
    try:
        await asyncio.wait_for(awaited.wait(), 1)
        assert not ready.done(), "helper đã bỏ chờ TTS"
        tts.set_result(None)
        await asyncio.wait_for(ready, 1)
        assert not generation.done(), "helper phải trả trước promote, không await cả generation"
        results.append("helper_waits_tts_without_waiting_for_promote")
    finally:
        ready.cancel(); generation.cancel(); tts.cancel()
        await asyncio.gather(ready, generation, tts, return_exceptions=True)

    failed = loop.create_future(); failed.set_exception(RuntimeError("fixture_generation_failed"))
    case.brain = NS(draft=NS(result=None, error="fixture_generation_failed", task=failed,
                            speech=NS(end_called=asyncio.Event(), ended=False, tts=None)))
    try:
        await asyncio.wait_for(case.draft_ready(), 1)
    except AssertionError:
        results.append("generation_error_before_end_is_not_success")
    else:
        raise AssertionError("generation lỗi đã bị coi là thành công")
    finally:
        failed.exception()

    entered = asyncio.Event()
    async def blocked_final(_event):
        entered.set()
        await asyncio.Event().wait()
    case.brain = NS(on_voice_event=blocked_final)
    with patch.object(fixture, "FIXTURE_TIMEOUT_S", .03):
        async with asyncio.timeout(1) as outer:
            try:
                await case.final({"turn": 1, "revision": 1})
            except TimeoutError:
                assert entered.is_set() and not outer.expired()
                results.append("final_outer_fixture_timeout_covers_on_voice_event")
            else:
                raise AssertionError("final không bị chặn bởi timeout fixture")

    timers = ManualTimers()
    started = asyncio.Event()
    async def timed():
        async with timers.timeout(1):
            started.set()
            await asyncio.Event().wait()
    task = asyncio.create_task(timed())
    try:
        await asyncio.wait_for(started.wait(), 1)
        timers.advance(.99); await asyncio.sleep(0)
        assert not task.done(), "timer hết hạn trước deadline"
        timers.advance(.01)
        try:
            await asyncio.wait_for(asyncio.shield(task), 1)
        except TimeoutError:
            assert task.done() and isinstance(task.exception(), TimeoutError)
            results.append("manual_timer_expires_at_original_deadline")
        else:
            raise AssertionError("timer không hết hạn tại deadline")
    finally:
        task.cancel(); await asyncio.gather(task, return_exceptions=True)
    assert len(results) == 4
    return results


def main():
    output = Path(sys.argv[1]).resolve()
    assert not output.exists()
    blocked = []
    private = (Path.home()/".config/shopaikey", Path("/home/duckcy/work/live-assistant/data"), ROOT/"data")
    def audit(event, args):
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            p = Path(os.path.abspath(os.fsdecode(args[0])))
            if any(p == q or p.is_relative_to(q) for q in private):
                blocked.append("private_file"); raise RuntimeError("review_private_file")
        if event in {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto", "socket.sendmsg"}:
            blocked.append(event); raise RuntimeError("review_no_socket")
    sys.addaudithook(audit)
    rows = source_checks()
    sys.path.insert(0, str(ROOT))
    dynamic = asyncio.run(probes())
    result = dict(candidate=CANDIDATE, base=BASE, assertion_total=sum(r["assertions"] for r in rows),
                  files=rows, probes=dynamic, audit_blocked_attempts=blocked,
                  scope="AST + Future/Event/timer fixture; audit in this process, not child git")
    with output.open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2); f.write("\n")
    print(json.dumps({"assertion_total": result["assertion_total"], "probes": dynamic}, ensure_ascii=False))


if __name__ == "__main__":
    main()
