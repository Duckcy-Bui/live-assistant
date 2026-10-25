"""Reviewer SQLite: DB tạm, không key/mạng; không sửa source peer."""
import ast
from contextlib import closing
from decimal import Decimal
from pathlib import Path
import sqlite3
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from server.brain import t540_guards, t570_entrypoint

ROOT = Path(__file__).resolve().parents[3]
BASE = '62d1e604'
CANDIDATE = '4745fda9ef4f346118be7803cab8bfb9b7e1919a'


def test_production_ast_only_closing_wrapper_and_import():
    for rel in ['server/brain/t540_guards.py', 'server/brain/t570_entrypoint.py']:
        old = ast.parse(subprocess.check_output(['git', 'show', f'{BASE}:{rel}'], cwd=ROOT, text=True))
        expected = ast.parse(subprocess.check_output(['git', 'show', f'{CANDIDATE}:{rel}'], cwd=ROOT, text=True))
        fn = next(n for n in expected.body if isinstance(n, ast.FunctionDef) and n.name == 'ledger_admission')
        expr = next(n for n in fn.body if isinstance(n, ast.With)).items[0]
        assert isinstance(expr.context_expr, ast.Call) and isinstance(expr.context_expr.func, ast.Name)
        assert expr.context_expr.func.id == 'closing' and len(expr.context_expr.args) == 1
        expr.context_expr = expr.context_expr.args[0]
        expected.body = [n for n in expected.body if not (isinstance(n, ast.ImportFrom) and n.module == 'contextlib')]
        assert ast.dump(expected, include_attributes=False) == ast.dump(old, include_attributes=False)
        assert (ROOT / rel).read_bytes() == subprocess.check_output(['git', 'show', f'{CANDIDATE}:{rel}'], cwd=ROOT)


@pytest.mark.parametrize('module', [t540_guards, t570_entrypoint], ids=['t540', 't570'])
def test_real_connection_cannot_write_and_is_closed(module, tmp_path):
    path = tmp_path / 'read #?.sqlite'
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute('CREATE TABLE requests(day TEXT,status TEXT,amount TEXT)')
        conn.execute("INSERT INTO requests VALUES('today','unknown','4')")
    real = sqlite3.connect
    opened = []

    def connect(*args, **kwargs):
        conn = real(*args, **kwargs)
        opened.append(conn)
        return conn

    def day():
        with pytest.raises(sqlite3.OperationalError, match='readonly'):
            opened[0].execute("UPDATE requests SET amount='0'")
        return 'today'

    with patch.object(module.sqlite3, 'connect', side_effect=connect):
        try:
            result = module.ledger_admission(SimpleNamespace(path=path, day=day, cap=Decimal('10')))
            assert result == ((0, Decimal('6')) if module is t540_guards else dict(reserved_count=0, remaining=Decimal('6')))
            with pytest.raises(sqlite3.ProgrammingError, match='closed'):
                opened[0].execute('SELECT 1')
        finally:
            for c in opened:
                c.close()
    with closing(real(path)) as conn:
        assert conn.execute('SELECT amount FROM requests').fetchall() == [('4',)]


@pytest.mark.parametrize('error', [False, True], ids=['commit', 'rollback'])
def test_exact_legacy_with_statement_keeps_transaction_then_closes(error, tmp_path):
    """Thực thi đúng AST with fixture legacy, thay body bằng DML/exception để kiểm thứ tự exit."""
    source = ast.parse((ROOT / 'server/brain/test_observe_budget.py').read_text())
    fn = next(n for n in ast.walk(source) if isinstance(n, ast.AsyncFunctionDef) and n.name == 'test_legacy_requests_unknown_timestamp_are_not_free_hour')
    original = next(n for n in fn.body if isinstance(n, ast.With))
    assert len(original.items) == 2
    assert ast.unparse(original.items[0].context_expr) == 'closing(sqlite3.connect(legacy))'
    assert ast.unparse(original.items[1].context_expr) == 'conn'
    legacy = tmp_path / 'legacy.sqlite'
    with closing(sqlite3.connect(legacy)) as conn, conn:
        conn.execute('CREATE TABLE fixture(value INTEGER)')
    body = "conn.execute('INSERT INTO fixture VALUES(1)')\n"
    if error:
        body += "raise RuntimeError('fixture rollback')\n"
    original.body = ast.parse(body).body
    code = compile(ast.fix_missing_locations(ast.Module(body=[original], type_ignores=[])), '<legacy-review>', 'exec')
    env = {'closing': closing, 'sqlite3': sqlite3, 'legacy': legacy}
    if error:
        with pytest.raises(RuntimeError, match='fixture rollback'):
            exec(code, env)
    else:
        exec(code, env)
    with pytest.raises(sqlite3.ProgrammingError, match='closed'):
        env['conn'].execute('SELECT 1')
    with closing(sqlite3.connect(legacy)) as conn:
        assert conn.execute('SELECT count(*) FROM fixture').fetchone() == (0 if error else 1,)
