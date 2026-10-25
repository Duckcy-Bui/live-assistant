"""Reader admission phải đóng SQLite ngay cả khi đọc/đổi số tiền lỗi; DB tạm."""
from contextlib import closing, contextmanager
from decimal import Decimal, InvalidOperation
import sqlite3
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from server.brain import t540_guards, t570_entrypoint


@pytest.fixture(params=[t540_guards, t570_entrypoint], ids=['t540', 't570'])
def admission_module(request):
    return request.param


@pytest.fixture
def ledger(tmp_path):
    # Ký tự cần escape để kiểm tra URI đọc, không vô tình tạo đường DB khác.
    path = tmp_path / 'ledger #?.sqlite3'
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute('CREATE TABLE requests(day TEXT, status TEXT, amount TEXT)')
        conn.executemany('INSERT INTO requests VALUES (?, ?, ?)', [
            ('today', 'reserved', '12.50'),
            ('today', 'estimated', '3.25'),
            ('today', 'unknown', '4.00'),
            ('yesterday', 'reserved', '7'),
        ])
    return SimpleNamespace(path=path, cap=Decimal('100'), day=lambda: 'today')


@contextmanager
def tracked_connections(module, fail_query=None):
    real_connect = sqlite3.connect
    opened = []
    query_error = sqlite3.OperationalError('fixture query failure')

    class TrackedConnection(sqlite3.Connection):
        close_calls = 0

        def close(self):
            self.close_calls += 1
            return super().close()

        def execute(self, sql, *args, **kwargs):
            if fail_query is not None and sql.startswith(fail_query):
                raise query_error
            return super().execute(sql, *args, **kwargs)

    def connect(*args, **kwargs):
        conn = real_connect(*args, **kwargs, factory=TrackedConnection)
        opened.append(conn)
        return conn

    with patch.object(module.sqlite3, 'connect', side_effect=connect) as mocked:
        try:
            yield mocked, opened, query_error
        finally:
            # Dọn cả khi chạy đối chứng trên bản cũ thiếu close; không nhờ GC.
            for conn in opened:
                sqlite3.Connection.close(conn)


def assert_closed(opened):
    assert len(opened) == 1
    assert opened[0].close_calls == 1
    with pytest.raises(sqlite3.ProgrammingError, match='closed'):
        opened[0].execute('SELECT 1')


def assert_readonly_uri(mocked, ledger):
    mocked.assert_called_once_with(ledger.path.resolve().as_uri() + '?mode=ro', uri=True)


def test_admission_closes_before_return_and_keeps_accounting(admission_module, ledger):
    with tracked_connections(admission_module) as (mocked, opened, _):
        result = admission_module.ledger_admission(ledger)
        if admission_module is t540_guards:
            assert result == (2, Decimal('80.25'))
        else:
            assert result == dict(reserved_count=2, remaining=Decimal('80.25'))
        assert_readonly_uri(mocked, ledger)
        assert_closed(opened)


@pytest.mark.parametrize('query', ['SELECT count', 'SELECT amount'], ids=['first', 'second'])
def test_admission_closes_on_query_error(admission_module, ledger, query):
    with tracked_connections(admission_module, query) as (mocked, opened, error):
        with pytest.raises(sqlite3.OperationalError) as raised:
            admission_module.ledger_admission(ledger)
        assert raised.value is error
        assert_readonly_uri(mocked, ledger)
        assert_closed(opened)


def test_admission_closes_when_day_callback_raises(admission_module, ledger):
    error = RuntimeError('fixture day failure')

    def fail_day():
        raise error

    ledger.day = fail_day
    with tracked_connections(admission_module) as (mocked, opened, _):
        with pytest.raises(RuntimeError) as raised:
            admission_module.ledger_admission(ledger)
        assert raised.value is error
        assert_readonly_uri(mocked, ledger)
        assert_closed(opened)


def test_admission_closes_before_invalid_amount_is_converted(admission_module, ledger):
    with closing(sqlite3.connect(ledger.path)) as conn, conn:
        conn.execute("UPDATE requests SET amount='invalid' WHERE status='unknown'")
    with tracked_connections(admission_module) as (mocked, opened, _):
        with pytest.raises(InvalidOperation):
            admission_module.ledger_admission(ledger)
        assert_readonly_uri(mocked, ledger)
        assert_closed(opened)


def test_admission_missing_readonly_db_does_not_create_file(admission_module, ledger):
    ledger.path = ledger.path.with_name('missing #?.sqlite3')
    with tracked_connections(admission_module) as (mocked, opened, _):
        with pytest.raises(sqlite3.OperationalError):
            admission_module.ledger_admission(ledger)
        assert_readonly_uri(mocked, ledger)
        assert opened == []
        assert not ledger.path.exists()
