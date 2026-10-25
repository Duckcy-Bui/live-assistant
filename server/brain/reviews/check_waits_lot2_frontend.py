"""Lô 2: kiểm body/assertion/policy và completion/watchdog, chỉ fixture CPU."""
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
BASE = 'ed66f9a68791806069065f2bed69b677bdc9a919'
FILES = tuple('server/brain/test_'+name+'.py' for name in (
    'cancel_cost', 'commands', 'observe', 'money_pipeline', 't570_entrypoint'))


def guard(arg):
    return (isinstance(arg, ast.Constant) and isinstance(arg.value, (int, float))
            and not isinstance(arg.value, bool) and 0 < arg.value <= 3) or ast.unparse(arg) in {
                'FIXTURE_TIMEOUT_S', 'fixtures.FIXTURE_TIMEOUT_S'}


class GuardArgs(ast.NodeTransformer):
    def visit_Call(self, node):
        self.generic_visit(node)
        if ast.unparse(node.func) == 'asyncio.wait_for' and len(node.args) == 2 and guard(node.args[1]):
            node.args[1] = ast.Constant('fixture_watchdog')
        return node


class HelperShape(ast.NodeTransformer):
    def visit_AsyncWith(self, node):
        self.generic_visit(node)
        if ast.unparse(node.items[0].context_expr) == 'asyncio.timeout(fixtures.FIXTURE_TIMEOUT_S)':
            return node.body
        return node
    def visit_Await(self, node):
        self.generic_visit(node)
        while isinstance(node.value, ast.Call) and ast.unparse(node.value.func) in {'asyncio.wait_for', 'asyncio.shield'}:
            node.value = node.value.args[0]
        return node


def source_checks():
    rows = []
    for file in FILES:
        old = ast.parse(subprocess.check_output(['git', 'show', BASE+':'+file], cwd=ROOT, text=True))
        new = ast.parse((ROOT/file).read_text())
        def tests(tree):
            result = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')}
            assert len(result) == sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_') for n in ast.walk(tree))
            return result
        before, after = tests(old), tests(new)
        assert before.keys() == after.keys()
        assertions = 0
        for name, node in before.items():
            previous = copy.deepcopy(node)
            current = copy.deepcopy(after[name])
            if name == 'test_capacity_evicts_oldest_not_new_foreground':
                loops = [n for n in previous.body if isinstance(n, ast.For) and ast.unparse(n.iter) == 'range(100)']
                assert len(loops) == 1
                expected = ast.parse('for _ in range(100):\n if bodies[0].closed: break\n await asyncio.sleep(.001)').body[0]
                assert ast.dump(loops[0]) == ast.dump(expected)
                previous.body[previous.body.index(loops[0])] = ast.parse('await asyncio.wait_for(bodies[0].closed_event.wait(), FIXTURE_TIMEOUT_S)').body[0]
            assert ast.dump(GuardArgs().visit(previous)) == ast.dump(GuardArgs().visit(current)), name
            assertions += sum(isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith('assert')) for n in ast.walk(node))
        def policies(tree):
            return sorted(ast.dump(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) in {'Policy', 'SessionPolicy', 'ObservePolicy', 'replace'})
        assert policies(old) == policies(new), file
        def sleeps(tree):
            result = []
            for fn in ast.walk(tree):
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name != 'test_capacity_evicts_oldest_not_new_foreground':
                    result.extend((fn.name, ast.dump(n)) for n in ast.walk(fn) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'asyncio.sleep')
            return sorted(result)
        assert sleeps(old) == sleeps(new), file
        if file.endswith('test_commands.py'):
            for class_name, method_name in [('CommandTests', 'command'), ('CommandTests', 'drain'), ('AppCommandTests', 'final')]:
                def method(tree):
                    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
                    return next(n for n in cls.body if isinstance(n, ast.AsyncFunctionDef) and n.name == method_name)
                current = method(new)
                assert any(isinstance(n, ast.AsyncWith) and ast.unparse(n.items[0].context_expr) == 'asyncio.timeout(fixtures.FIXTURE_TIMEOUT_S)' for n in ast.walk(current))
                assert ast.dump(HelperShape().visit(copy.deepcopy(method(old)))) == ast.dump(HelperShape().visit(copy.deepcopy(current))), method_name
        if file.endswith('test_cancel_cost.py'):
            previous = next(n for n in old.body if isinstance(n, ast.ClassDef) and n.name == 'ControlledSSE')
            current = copy.deepcopy(next(n for n in new.body if isinstance(n, ast.ClassDef) and n.name == 'ControlledSSE'))
            init = next(n for n in current.body if isinstance(n, ast.FunctionDef) and n.name == '__init__')
            assert ast.unparse(init.body.pop()) == 'self.closed_event = asyncio.Event()'
            close = next(n for n in current.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'aclose')
            assert ast.unparse(close.body.pop()) == 'self.closed_event.set()'
            assert ast.dump(previous) == ast.dump(current), 'SSE fixture changed beyond close signal'
        if file.endswith('test_t570_entrypoint.py'):
            previous = next(n for n in old.body if isinstance(n, ast.ClassDef) and n.name == 'MemorySocket')
            current = next(n for n in new.body if isinstance(n, ast.ClassDef) and n.name == 'MemorySocket')
            assert ast.dump(GuardArgs().visit(copy.deepcopy(previous))) == ast.dump(GuardArgs().visit(copy.deepcopy(current)))
        short = sum(isinstance(n, ast.Call) and ast.unparse(n.func) == 'asyncio.wait_for' and len(n.args) == 2 and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, (int, float)) and 0 < n.args[1].value <= 3 for n in ast.walk(old))
        rows.append(dict(file=file, tests=len(before), assertions=assertions, old_short_guards=short,
                         sha256=hashlib.sha256((ROOT/file).read_bytes()).hexdigest()))
    changed = subprocess.check_output(['git', 'diff', BASE, '--name-only'], cwd=ROOT, text=True).splitlines()
    assert all(p in FILES or p.startswith('server/brain/reviews/') for p in changed), changed
    return rows


async def probes():
    from server.brain import test_commands as fixture
    loop = asyncio.get_running_loop()
    results = []
    class Gate(asyncio.Future):
        def __init__(self): super().__init__(); self.awaited = asyncio.Event()
        def add_done_callback(self, fn, *, context=None):
            self.awaited.set(); return super().add_done_callback(fn, context=context)
    control, draft, tts = Gate(), Gate(), Gate()
    case = NS(brain=NS(control_task=control, draft=NS(task=draft)), voice=NS(streams=[NS(tts=tts)]))
    work = asyncio.create_task(fixture.CommandTests.drain(case))
    try:
        for gate in (control, draft, tts):
            await asyncio.wait_for(gate.awaited.wait(), 1)
            assert not work.done()
            gate.set_result(None)
        await asyncio.wait_for(work, 1)
        results.append('drain_waits_control_draft_and_tts')
    finally:
        for task in (work, control, draft, tts): task.cancel()
        await asyncio.gather(work, control, draft, tts, return_exceptions=True)
    failed = loop.create_future(); failed.set_exception(RuntimeError('fixture_control_failed'))
    try:
        await fixture.CommandTests.drain(NS(brain=NS(control_task=failed, draft=None), voice=NS(streams=[])))
    except RuntimeError as error:
        assert str(error) == 'fixture_control_failed'; results.append('completed_control_error_propagates')
    else: raise AssertionError('completed control error swallowed')

    async def timeout_probe(name, run):
        with patch.object(fixture.fixtures, 'FIXTURE_TIMEOUT_S', .03):
            async with asyncio.timeout(1) as outer:
                try: await run()
                except TimeoutError:
                    assert not outer.expired(); results.append(name)
                else: raise AssertionError('missing fixture watchdog: '+name)

    tts = loop.create_future()
    try:
        case = NS(brain=NS(control_task=None, draft=None), voice=NS(streams=[NS(tts=tts)]))
        await timeout_probe('drain_outer_covers_tts', lambda: fixture.CommandTests.drain(case))
        assert not tts.cancelled()
    finally: tts.cancel()
    for stage in ('user.speech_start', 'user.utterance'):
        entered = asyncio.Event()
        async def receive(event):
            if event['type'] == stage:
                entered.set(); await asyncio.Event().wait()
        async def empty(): pass
        case = NS(brain=NS(on_voice_event=receive), voice=NS(epoch=1), partial=lambda **kw: {}, drain=empty)
        await timeout_probe('command_outer_covers_'+stage, lambda: fixture.CommandTests.command(case, 'fixture'))
        assert entered.is_set()
    entered = asyncio.Event()
    async def emit(_): entered.set(); await asyncio.Event().wait()
    case = NS(app=NS(voice=NS(session=NS(epoch=1), _emit=emit)), brain=NS(draft=None))
    await timeout_probe('app_final_outer_covers_emit', lambda: fixture.AppCommandTests.final(case, 'fixture', 1))
    assert entered.is_set() and len(results) == 6
    return results


def main():
    output = Path(sys.argv[1]).resolve(); assert not output.exists()
    private = (Path.home()/'.config/shopaikey', Path('/home/duckcy/work/live-assistant/data'), ROOT/'data')
    blocked = []
    def audit(event, args):
        if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.path.abspath(os.fsdecode(args[0])))
            if any(path == p or path.is_relative_to(p) for p in private):
                blocked.append('private_file'); raise RuntimeError('private fixture path')
        if event in {'socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto', 'socket.sendmsg'}:
            blocked.append(event); raise RuntimeError('probe no socket')
    sys.addaudithook(audit); sys.path.insert(0, str(ROOT))
    rows = source_checks()
    result = dict(base=BASE, files=rows, tests_preserved=sum(r['tests'] for r in rows),
                  assertions_preserved=sum(r['assertions'] for r in rows), probes=asyncio.run(probes()),
                  blocked_attempts=blocked, audit_scope='This Python process, not child git')
    with output.open('x') as f: json.dump(result, f, ensure_ascii=False, indent=2); f.write('\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__': main()
