"""Đối chiếu source/pin test-only, không chạy provider hoặc test dài."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(sys.argv[1]).resolve()
assert ROOT.name=='laqa-late-fixture-762d531'
BASE='f603d768ab1660cc5f319a9312c3ff6ac87a0cf4'
HEAD='762d531d41530192f2b9f619a91d2c20a925de17'
assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()==HEAD
changed=subprocess.check_output(['git','-C',str(ROOT),'diff','--name-only',BASE,HEAD],text=True).splitlines()
assert all(p.startswith('server/brain/reviews/') or p in ('server/brain/test_late_headers.py','server/brain/test_late_header_fixture.py') for p in changed)
path='server/brain/test_late_headers.py'
old=ast.parse(subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':'+path],text=True))
new=ast.parse((ROOT/path).read_text())


def tests(tree):
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='LateHeadersTests')
    return {n.name:n for n in cls.body if isinstance(n,ast.AsyncFunctionDef) and n.name.startswith('test_')}


a,b=tests(old),tests(new)
assert set(a)==set(b) and len(a)==11
for name in a:
    # Toàn bộ assert nghiệp vụ cũ giữ nguyên; chỉ scheduling fixture thay đổi.
    assertions=lambda node:[ast.dump(n,include_attributes=False) for n in ast.walk(node) if isinstance(n,ast.Assert) or isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr.startswith('assert')]
    assert assertions(a[name])==assertions(b[name])
    assert any(isinstance(d,ast.Name) and d.id=='bounded_fixture' for d in b[name].decorator_list)
e=ROOT/'server/brain/reviews/late-header-fixture/evidence.json'
d=json.loads(e.read_text())
for rel,expected in d['artifacts'].items():
    assert hashlib.sha256((e.parent/rel).read_bytes()).hexdigest()==expected
for rel,expected in d['source_sha256'].items():
    assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==expected
print(json.dumps(dict(status='PASS',peer=HEAD,base=BASE,changed_files=len(changed),
    unchanged_test_assertions=11,bounded_original_tests=11,
    owner_artifact_hashes_checked=len(d['artifacts']),source_hashes_checked=len(d['source_sha256']),
    production_changed=False),indent=2,sort_keys=True))
