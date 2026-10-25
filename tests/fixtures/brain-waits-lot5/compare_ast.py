"""QA độc lập: assertion/giá trị policy và phạm vi đổi mã, không nhập production."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

BASE = '2ba116c993235b0201458caf37318e11ad914e0e'
PIN = '91a55f086922b0bb973c3486159582d710ab2166'
FILES = ['server/brain/test_' + x + '.py' for x in
         ('after_text_deadline', 'fallback', 'runtime', 'session', 't570_full_schedule')]


def tree(rev, path):
    return ast.parse(subprocess.check_output(['git', 'show', f'{rev}:{path}']))


def expressions(t, predicate):
    return Counter(ast.dump(n, include_attributes=False) for n in ast.walk(t) if predicate(n))


def assertion(n):
    return isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and
        isinstance(n.func, ast.Attribute) and (n.func.attr.startswith('assert') or n.func.attr == 'fail'))


def policy(n):
    return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {'replace', 'Policy', 'SessionPolicy'}


rows = []
for path in FILES:
    a, b = tree(BASE, path), tree(PIN, path)
    assert expressions(a, assertion) == expressions(b, assertion), path
    assert expressions(a, policy) == expressions(b, policy), path
    comment = path not in {'server/brain/test_runtime.py', 'server/brain/test_session.py'}
    if comment:
        assert ast.dump(a) == ast.dump(b), path
    rows.append(dict(path=path, assertions=sum(expressions(b, assertion).values()),
                     policy_calls=sum(expressions(b, policy).values()), comment_only=comment))
changed = subprocess.check_output(['git', 'diff', '--name-only', BASE, PIN], text=True).splitlines()
assert all(p in FILES or p.startswith('server/brain/reviews/') for p in changed), changed
result = dict(base=BASE, pin=PIN, rows=rows, assertion_count=sum(r['assertions'] for r in rows),
              production_changed=False, fixture_only=True)
Path(sys.argv[1]).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False))
