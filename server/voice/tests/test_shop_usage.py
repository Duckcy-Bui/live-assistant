"""T4.21: công cụ chụp usage của shop. Offline hoàn toàn (MockTransport), không gọi API thật."""
import json
import sqlite3

import httpx
import pytest

from server.voice.spike import shop_usage as U

SECRET = 'sk-test-KHONG-DUOC-LO'


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_snapshot_one_get_and_no_key_in_output(tmp_path, capsys):
    calls = []

    def handler(req):
        calls.append((req.method, req.url.path, req.headers['authorization']))
        return httpx.Response(200, json={'object': 'list', 'total_usage': 2297.471})
    snap = U.snapshot(client(handler), key_provider=lambda: SECRET, ledger_path=None)
    assert calls == [('GET', '/v1/dashboard/billing/usage', 'Bearer ' + SECRET)]
    assert snap['total_usage_cents'] == 2297.471
    assert snap['vnd'] == pytest.approx(2297.471 / 100 * 3250)
    assert 'T' in snap['at'] and ('+' in snap['at'] or snap['at'].endswith('Z'))
    assert SECRET not in json.dumps(snap)


@pytest.mark.parametrize('resp,msg', [
    (httpx.Response(401, json={'error': 'x'}), 'HTTP 401'),
    (httpx.Response(200, json={'object': 'list'}), 'total_usage'),
])
def test_errors_never_contain_key(resp, msg):
    with pytest.raises(RuntimeError, match=msg) as ei:
        U.fetch_usage_cents(client(lambda req: resp), key_provider=lambda: SECRET)
    assert SECRET not in str(ei.value)


def make_ledger(path, rows):
    con = sqlite3.connect(path)
    con.execute('CREATE TABLE requests (id TEXT PRIMARY KEY, day TEXT NOT NULL, reserved TEXT NOT NULL, '
                'amount TEXT NOT NULL, status TEXT NOT NULL, bucket TEXT)')
    con.executemany('insert into requests values (?,?,?,?,?,?)', rows)
    con.commit()
    con.close()


def test_ledger_snapshot_by_status(tmp_path):
    p = tmp_path / 'l.sqlite3'
    make_ledger(p, [('a', 'D', '5', '4.5', 'estimated', None), ('b', 'D', '9', '9', 'unknown', None),
                    ('c', 'D', '3', '2.5', 'final', None), ('z', 'other', '1', '1', 'final', None)])
    s = U.ledger_snapshot(p, day='D')
    assert s['total_vnd'] == 16.0 and s['unknown_vnd'] == 9.0
    assert s['by_status']['estimated'] == {'count': 1, 'vnd': 4.5}


def test_diff_with_numbers_and_files(tmp_path):
    a = {'at': 't0', 'vnd': 100.0, 'ledger': None}
    b = {'at': 't1', 'vnd': 200.0, 'ledger': None}
    r = U.diff(a, b, '1000', '1105')
    assert r['shop_delta_vnd'] == 100 and r['ledger_delta_vnd'] == 105 and r['diff_pct'] == 5.0
    assert r['within_10pct'] is True
    fb, fa = tmp_path / 'b.json', tmp_path / 'a.json'
    fb.write_text(json.dumps({'total_vnd': 1000, 'unknown_vnd': 50}))
    fa.write_text(json.dumps({'total_vnd': 1150, 'unknown_vnd': 110}))
    r = U.diff(a, b, str(fb), str(fa))
    assert r['ledger_delta_vnd'] == 150 and r['within_10pct'] is False
    assert r['ledger_unknown_delta_vnd'] == 60 and r['ledger_known_delta_vnd'] == 90
    assert r['shop_minus_known_vnd'] == 10 and r['unknown_billed_ratio'] == pytest.approx(10 / 60, abs=1e-3)


def test_diff_uses_embedded_ledger_and_by_status():
    la = {'day': 'D', 'by_status': {'estimated': {'count': 2, 'vnd': 10}}, 'total_vnd': 10, 'unknown_vnd': 0}
    lb = {'day': 'D', 'by_status': {'estimated': {'count': 5, 'vnd': 22}, 'unknown': {'count': 1, 'vnd': 8}},
          'total_vnd': 30, 'unknown_vnd': 8}
    r = U.diff({'at': 't0', 'vnd': 0, 'ledger': la}, {'at': 't1', 'vnd': 21, 'ledger': lb})
    assert r['ledger_delta_vnd'] == 20 and r['ledger_unknown_delta_vnd'] == 8
    assert r['ledger_delta_by_status'] == {'estimated': {'count': 3, 'vnd': 12}, 'unknown': {'count': 1, 'vnd': 8}}


def test_cli_diff(tmp_path, capsys):
    (tmp_path / 'a.json').write_text(json.dumps({'at': 't0', 'vnd': 10, 'ledger': None}))
    (tmp_path / 'b.json').write_text(json.dumps({'at': 't1', 'vnd': 30, 'ledger': None}))
    assert U.main(['--diff', str(tmp_path / 'a.json'), str(tmp_path / 'b.json'),
                   '--ledger-before', '0', '--ledger-after', '21']) == 0
    out = json.loads(capsys.readouterr().out)
    assert out['shop_delta_vnd'] == 20 and out['within_10pct'] is True
