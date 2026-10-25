"""Lô4: chứng minh toàn AST chỉ khác năm watchdog và bốn import hằng fixture.

Không import test, không chạy API/model/SQLite; git chỉ đọc nguồn base cố định.
"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
BASE = '2ba116c993235b0201458caf37318e11ad914e0e'
TARGETS = {
    'test_app_adapter.py': ('asyncio.wait_for', 'asyncio.shield(brain.draft.task)', 2),
    'test_approval_nonblocking.py': ('subprocess.run', None, 3),
    'test_t570_pipeline.py': ('asyncio.wait_for', 'session.brain.draft.task', 2),
    'test_t570_provider_policy.py': ('asyncio.wait_for', 'brain.draft.task', 2),
    'test_vision_context.py': ('asyncio.wait_for', 'entered.wait()', 3),
}
PROTECTED = tuple('test_' + n + '.py' for n in (
    'observe', 'probe_t540', 'commands', 'cancel_cost', 'money_pipeline', 't570_entrypoint',
    'finish_reason', 't4100_review', 'observe_cursor', 'tts_request_metadata', 't570_stop'))


class Normalize(ast.NodeTransformer):
    def __init__(self, name, updated):
        self.name, self.updated, self.guards, self.imports = name, updated, [], 0

    def visit_ImportFrom(self, node):
        if self.updated and node.module and node.module.endswith('test_session'):
            before = len(node.names)
            node.names = [n for n in node.names if n.name != 'FIXTURE_TIMEOUT_S']
            self.imports += before - len(node.names)
            return node if node.names else None
        return node

    def visit_Call(self, node):
        self.generic_visit(node)
        func, subject, old = TARGETS[self.name]
        if ast.unparse(node.func) != func:
            return node
        if func == 'asyncio.wait_for':
            if not node.args or ast.unparse(node.args[0]) != subject:
                return node
            assert len(node.args) == 2 and not node.keywords
            actual = node.args[1]
        else:
            kw, = [k for k in node.keywords if k.arg == 'timeout']
            actual = kw.value
        expected = ('f.FIXTURE_TIMEOUT_S' if self.name == 'test_vision_context.py' else 'FIXTURE_TIMEOUT_S') if self.updated else str(old)
        assert ast.unparse(actual) == expected, (self.name, ast.unparse(actual), expected)
        self.guards.append(dict(line=node.lineno, old_seconds=old, new_expression=expected))
        if func == 'asyncio.wait_for':
            node.args[1] = ast.Constant('fixture_watchdog')
        else:
            kw.value = ast.Constant('fixture_watchdog')
        return node


def assertions(tree):
    return [ast.dump(n) for n in ast.walk(tree) if isinstance(n, ast.Assert) or
            (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith('assert'))]


def main():
    rows = []
    for name in TARGETS:
        path = 'server/brain/' + name
        raw = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
        current = (ROOT / path).read_bytes()
        old, new = ast.parse(raw), ast.parse(current)
        assert assertions(old) == assertions(new), name
        before, after = Normalize(name, False), Normalize(name, True)
        left, right = before.visit(copy.deepcopy(old)), after.visit(copy.deepcopy(new))
        assert len(before.guards) == len(after.guards) == 1
        assert after.imports == (0 if name == 'test_vision_context.py' else 1)
        assert ast.dump(left) == ast.dump(right), 'non-watchdog AST changed: ' + name
        child_assertions = 0
        if name == 'test_approval_nonblocking.py':
            child = next(n.value.value for n in old.body if isinstance(n, ast.Assign) and
                         any(isinstance(t, ast.Name) and t.id == 'CHILD' for t in n.targets))
            child_assertions = len(assertions(ast.parse(child)))
        rows.append(dict(path=path, assertions=len(assertions(old)), child_assertions=child_assertions,
                         tests=sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_') for n in ast.walk(old)),
                         guards=after.guards, sha256=hashlib.sha256(current).hexdigest()))
    protected = {}
    for name in PROTECTED:
        path = 'server/brain/' + name
        raw = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
        assert (ROOT / path).read_bytes() == raw, 'protected file changed: ' + name
        protected[path] = hashlib.sha256(raw).hexdigest()
    const = ast.parse((ROOT / 'server/brain/test_session.py').read_text())
    assignment, = [n for n in const.body if isinstance(n, ast.Assign) and
                   any(isinstance(t, ast.Name) and t.id == 'FIXTURE_TIMEOUT_S' for t in n.targets)]
    assert isinstance(assignment.value, ast.Constant) and assignment.value.value == 10
    changed = subprocess.check_output(['git', 'diff', BASE, '--name-only'], cwd=ROOT, text=True).splitlines()
    assert set(p for p in changed if not p.startswith('server/brain/reviews/')) == {'server/brain/' + n for n in TARGETS}
    result = dict(base=BASE, files=rows, total_assertions=sum(r['assertions'] for r in rows),
                  child_assertions=sum(r['child_assertions'] for r in rows),
                  total_test_methods=sum(r['tests'] for r in rows), full_ast_equal_after_five_watchdog_normalization=True,
                  fixture_timeout_seconds=10, protected_files=protected, changed_test_files=5)
    with Path(sys.argv[1]).open('x') as output:
        output.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
