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


def test_key_path_comes_from_config_and_new_default(tmp_path, monkeypatch):
    """T4.47 (L-42): shop_usage đọc [tts].key_path của config; mặc định là key riêng. Test KHÔNG đọc key thật."""
    from server.voice.config import TtsConfig
    from server.voice.tts import base
    assert TtsConfig().key_path == base.KEY_PATH == '~/.config/shopaikey/live-assistant.key'
    seen = []

    def fake_read(path):
        seen.append(path)
        return SECRET
    monkeypatch.setattr(U, 'read_shop_key', fake_read)
    cfg = tmp_path / 'c.toml'
    cfg.write_text('[tts]\nkey_path = "~/.config/shopaikey/thu.key"\n[[tts.chain]]\nengine = "piper"\n')
    resp = httpx.Response(200, json={'total_usage': 12.5})
    assert U.fetch_usage_cents(client(lambda req: resp), config=cfg) == 12.5
    assert U.fetch_usage_cents(client(lambda req: resp), config=tmp_path / 'khong-co.toml') == 12.5
    assert seen == ['~/.config/shopaikey/thu.key', '~/.config/shopaikey/live-assistant.key']


def test_no_old_shared_key_path_left_in_voice(monkeypatch):
    """T4.47: không còn chỗ nào trong server/voice trỏ key chung cũ; mọi mặc định là hằng số của brain."""
    import re
    from pathlib import Path
    from server.brain.credentials import SHOP_KEY_PATH
    from server.voice import config as C
    from server.voice.spike import tts_probe
    from server.voice.tts import base
    root = Path(C.__file__).resolve().parent
    old = re.compile(r"""~/\.config/shopaikey/key['"]""")
    hits = [str(p.relative_to(root)) for p in sorted(root.rglob('*'))
            if p.is_file() and p.suffix in ('.py', '.toml') and old.search(p.read_text(encoding='utf-8'))]
    assert hits == []
    assert C.SHOP_KEY_PATH == base.KEY_PATH == C.TtsConfig().key_path == SHOP_KEY_PATH
    assert C.load_voice_config(root / 'config.example.toml').tts.key_path == SHOP_KEY_PATH
    seen = []
    monkeypatch.setattr(base, 'read_shop_key', lambda path: seen.append(path) or SECRET)   # không đọc key thật
    assert tts_probe.key() == SECRET and seen == [SHOP_KEY_PATH]          # tts_probe đi qua [tts] của config.toml


def test_diff_note_follows_l43_own_key():
    """T4.76: từ L-43 key là của riêng Live Assistant; ghi chú không còn nói dùng chung với AB Slides."""
    a = {'at': '2026-10-23T04:00:00+07:00', 'vnd': 100.0, 'ledger': None}
    b = {'at': '2026-10-23T04:10:00+07:00', 'vnd': 112.5, 'ledger': None}
    note = U.diff(a, b)['note']
    assert 'AB Slides' not in note and 'L-42' not in note
    assert 'L-43' in note and 'live-assistant.key' in note and 'cả key' in note and 'mọi agent' in note
