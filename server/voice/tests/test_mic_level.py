"""T5.49: đọc mức thu micro (chỉ đọc, không đổi), dùng chung cho wer_session và app. Không chạm micro thật."""
import subprocess
from types import SimpleNamespace

import pytest

from server.voice import mic_level as M


@pytest.mark.parametrize('raw,want', [
    ('Volume: 0.50', (0.5, False)), ('Volume: 1.00', (1.0, False)), ('Volume: 0.50 [MUTED]', (0.5, True)),
    ('Volume: .5', (0.5, False)), ('', (None, None)), (None, (None, None)), ('rác', (None, None)),
])
def test_parse_wpctl(raw, want):
    assert M.parse_wpctl(raw) == want


def _run(stdout='', code=0, exc=None, seen=None):
    def run(cmd, **kw):
        if seen is not None:
            seen.append((cmd, kw))
        if exc:
            raise exc
        return SimpleNamespace(stdout=stdout, returncode=code)
    return run


def test_read_only_get_volume_with_timeout():
    seen = []
    lv = M.read_capture_level(run=_run('Volume: 1.00\n', seen=seen))
    assert seen[0][0] == ['wpctl', 'get-volume', '@DEFAULT_AUDIO_SOURCE@'] and seen[0][1]['timeout'] == 2.0
    assert not any('set-volume' in c for c, _ in seen)                     # không bao giờ đổi mức
    assert lv['volume'] == 1.0 and lv['ok'] is False and lv['expected'] == 0.5
    assert M.warning_text(lv).startswith('Mức thu micro đang là 100%, quy định là 50%')


@pytest.mark.parametrize('kw,ok', [({'stdout': 'Volume: 0.50'}, True), ({'stdout': 'Volume: 0.51'}, True),
                                   ({'stdout': 'Volume: 0.60'}, False), ({'stdout': 'Volume: 0.50 [MUTED]'}, False)])
def test_ok_band(kw, ok):
    assert M.read_capture_level(run=_run(**kw))['ok'] is ok


@pytest.mark.parametrize('kw', [{'exc': FileNotFoundError()}, {'exc': subprocess.TimeoutExpired('wpctl', 2)},
                                {'stdout': 'Volume: 1.00', 'code': 1}, {'stdout': ''}])
def test_unreadable_gives_none(kw):
    lv = M.read_capture_level(run=_run(**kw))
    assert lv['volume'] is None and lv['ok'] is None and M.warning_text(lv) is None


def test_bridge_capture_level_hook(monkeypatch):
    from server.voice.bridge import VoiceBridge
    b = VoiceBridge.__new__(VoiceBridge)                                     # hook không dùng trạng thái phiên
    monkeypatch.setattr(M.subprocess, 'run', _run('Volume: 1.00'))
    assert b.capture_level() == {'volume': 1.0, 'muted': False, 'target': '@DEFAULT_AUDIO_SOURCE@',
                                 'expected': 0.5, 'ok': False}
    monkeypatch.setattr(M.subprocess, 'run', _run(exc=FileNotFoundError()))
    assert b.capture_level() is None


def test_nonzero_exit_ignores_stdout_even_if_it_looks_valid():
    """Review la-lead: rc≠0 thì không dùng stdout, kể cả khi trông như mức thu hợp lệ."""
    lv = M.read_capture_level(run=_run('Volume: 0.50', code=1))
    assert lv['volume'] is None and lv['raw'] is None and lv['ok'] is None
