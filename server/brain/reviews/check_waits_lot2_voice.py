"""Đối chiếu AST riêng và probe các nhánh chưa có trong probe frontend; chỉ RAM/CPU."""
import ast
import asyncio
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
BASE = 'ed66f9a68791806069065f2bed69b677bdc9a919'
CANDIDATE = '8d5c9f5cc4b7b499cd2568954574ee37577aa2ca'
FILES = tuple('server/brain/test_' + n + '.py' for n in (
    'commands', 'cancel_cost', 'observe', 'money_pipeline', 't570_entrypoint'))


def assertion_map(tree):
    class Visitor(ast.NodeVisitor):
        def __init__(self): self.path = []; self.result = {}
        def visit_ClassDef(self, node):
            self.path.append(node.name); self.generic_visit(node); self.path.pop()
        def visit_FunctionDef(self, node):
            self.path.append(node.name)
            if node.name.startswith('test_'):
                self.result['.'.join(self.path)] = [ast.dump(n) for n in ast.walk(node)
                    if isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and
                    isinstance(n.func, ast.Attribute) and n.func.attr.startswith('assert'))]
            self.generic_visit(node); self.path.pop()
        visit_AsyncFunctionDef = visit_FunctionDef
    visitor = Visitor(); visitor.visit(tree); return visitor.result


def static():
    rows = []
    changed = subprocess.check_output(['git', 'diff', '--name-only', BASE, CANDIDATE], cwd=ROOT, text=True).splitlines()
    assert set(changed) == set(FILES)
    for path in FILES:
        previous = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT, text=True)
        raw = (ROOT / path).read_text()
        old, new = ast.parse(previous), ast.parse(raw)
        before, after = assertion_map(old), assertion_map(new)
        assert before == after, path
        def policies(t):
            return Counter(ast.dump(n) for n in ast.walk(t) if isinstance(n, ast.Call)
                           and ast.unparse(n.func) in ('Policy', 'SessionPolicy', 'ObservePolicy', 'replace'))
        assert policies(old) == policies(new), path
        def sleeps(t):
            return Counter(ast.dump(n) for n in ast.walk(t) if isinstance(n, ast.Call)
                           and ast.unparse(n.func) == 'asyncio.sleep')
        a, b = sleeps(old), sleeps(new)
        if path.endswith('test_cancel_cost.py'):
            removed = ast.dump(ast.parse('asyncio.sleep(.001)', mode='eval').body)
            a.subtract({removed: 1}); a += Counter()
        assert a == b, path
        rows.append(dict(path=path, test_methods=len(before), assertions=sum(map(len, before.values())),
                         policy_calls=sum(policies(new).values()), sha256=hashlib.sha256(raw.encode()).hexdigest()))
    assert sum(r['assertions'] for r in rows) == 445
    assert sum(r['test_methods'] for r in rows) == 84
    return rows


async def probes():
    from server.brain import test_commands as fixture
    from server.brain.test_cancel_cost import ControlledSSE
    results = []
    body = ControlledSSE()
    closed = asyncio.create_task(body.closed_event.wait())
    try:
        await asyncio.sleep(0)
        assert not closed.done() and not body.closed
        body.waiting.set(); body.release.set()
        assert not body.closed_event.is_set(), 'release/reader-start không được giả thành close'
        await body.aclose()
        await closed
        assert body.closed and body.closed_event.is_set()
        results.append('sse_close_signal_after_closed_not_reader_or_release')
    finally:
        closed.cancel(); await asyncio.gather(closed, return_exceptions=True)

    loop = asyncio.get_running_loop()
    for branch in ('draft', 'tts'):
        failed = loop.create_future(); failed.set_exception(RuntimeError('review_' + branch))
        case = NS(brain=NS(control_task=None, draft=NS(task=failed) if branch == 'draft' else None),
                  voice=NS(streams=[NS(tts=failed)] if branch == 'tts' else []))
        try:
            await fixture.CommandTests.drain(case)
        except RuntimeError as error:
            assert str(error) == 'review_' + branch
        else:
            raise AssertionError('helper nuốt lỗi ' + branch)
        results.append('drain_propagates_completed_' + branch + '_error')

    async def watchdog(name, call):
        with patch.object(fixture.fixtures, 'FIXTURE_TIMEOUT_S', .03):
            async with asyncio.timeout(1) as outer:
                try:
                    await call()
                except TimeoutError:
                    assert not outer.expired(), 'chỉ outer guard phát hiện treo, candidate thiếu watchdog'
                else:
                    raise AssertionError('không có watchdog ' + name)
        results.append(name)

    entered = asyncio.Event(); gate = loop.create_future(); calls = []
    async def receive(event): calls.append(event['type'])
    async def hold_drain(): entered.set(); await gate
    case = NS(brain=NS(on_voice_event=receive), voice=NS(epoch=1), partial=lambda **_: {}, drain=hold_drain)
    try:
        await watchdog('command_watchdog_covers_drain', lambda: fixture.CommandTests.command(case, 'fixture'))
        assert entered.is_set() and calls == ['user.speech_start', 'user.utterance']
    finally:
        gate.cancel(); await asyncio.gather(gate, return_exceptions=True)

    gate = loop.create_future(); emitted = []
    async def emit(event): emitted.append(event)
    case = NS(app=NS(voice=NS(session=NS(epoch=1), _emit=emit)), brain=NS(draft=NS(task=gate)))
    try:
        await watchdog('app_final_watchdog_covers_draft_without_cancelling_child',
                       lambda: fixture.AppCommandTests.final(case, 'fixture', 1))
        assert emitted and not gate.cancelled()
    finally:
        gate.cancel(); await asyncio.gather(gate, return_exceptions=True)
    assert len(results) == 5
    return results


def main():
    out = Path(sys.argv[1]).resolve()
    assert not out.exists()
    blocked = []
    private = (ROOT / 'data', Path('/home/duckcy/work/live-assistant/data'), Path.home() / '.config/shopaikey')
    def audit(event, args):
        if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.path.abspath(os.fsdecode(args[0])))
            if any(path == p or path.is_relative_to(p) for p in private):
                blocked.append('private'); raise RuntimeError('review private-file guard')
        if event in ('socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto', 'socket.sendmsg'):
            blocked.append(event); raise RuntimeError('review no-network guard')
    sys.addaudithook(audit); sys.path.insert(0, str(ROOT))
    result = dict(base=BASE, candidate=CANDIDATE, ast=static(), probes=asyncio.run(probes()),
                  blocked_attempts=blocked, audit_scope='Python process; git subprocess source read only')
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
