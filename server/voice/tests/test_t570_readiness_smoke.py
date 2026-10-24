"""Startup/close readiness0đ qua fake; cấm model/GPU/API trong các test này."""
import asyncio
from copy import deepcopy
from functools import wraps
from pathlib import Path
import socket
import runpy
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from server.brain.config import load_config
from server.brain.test_t570_guards import healthy_fixture
from server.voice.spike import t570_readiness_gpu as smoke
from server.voice.spike.t570_ready_guard import forbidden

ROOT = Path(__file__).resolve().parents[3]


def cpu_async(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        return asyncio.run(fn(*args, **kwargs))
    return run


@cpu_async
async def test_smoke_two_arms_real_contract_and_close(tmp_path):
    seen = []
    config = load_config(ROOT/'config/config.toml')
    before = deepcopy(config.as_dict())
    async def prepare(effective, reader, runtime):
        assert effective.tts['chain'][0]['fallback'] is None
        assert effective.tts['hedge_first_s'] == effective.tts['hedge_rest_s'] == []
        assert all(getattr(effective.session_policy, k) is False and effective.brain['policy'][k] is False
                   for k in ('observe', 'memory', 'voice_commands'))
        with pytest.raises(AssertionError, match='readiness_key_forbidden'): reader()
        async def close(): seen.append('close'); return {'stopped': True}
        return SimpleNamespace(health=lambda: healthy_fixture(), close=close)
    state = {}
    result = await smoke.readiness(config, tmp_path, state, prepare=prepare, probe=lambda: [123])
    assert result['state'] == 'READY_SMOKE_ONLY'
    assert [x['arm'] for x in result['checks']] == ['A', 'B']
    assert result['denied_events'] == 0 and seen == ['close']
    assert config.as_dict() == before


@cpu_async
@pytest.mark.parametrize('failure', ['health', 'gpu', 'close_false', 'close_error'])
async def test_smoke_failure_closes_owned_handle_and_never_accepts(tmp_path, failure):
    closed = []
    def health():
        h = healthy_fixture()
        if failure == 'health': h['status'] = 'degraded'
        return h
    async def prepare(*args):
        async def close():
            closed.append(1)
            if failure == 'close_error': raise RuntimeError('private do not serialize')
            return {'stopped': failure != 'close_false'}
        return SimpleNamespace(health=health, close=close)
    state = await smoke.readiness(load_config(ROOT/'config/config.toml'), tmp_path, {},
        prepare=prepare, probe=lambda: [999] if failure == 'gpu' else [123])
    assert state['state'].startswith('BLOCKED')
    assert closed == [1]
    assert 'private do not serialize' not in repr(state)


@cpu_async
async def test_cancel_twice_during_startup_still_closes_late_handle(tmp_path):
    began, finish = asyncio.Event(), asyncio.Event()
    closed = []
    async def prepare(*args):
        began.set(); await finish.wait()
        async def close(): closed.append(1); return {'stopped': True}
        return SimpleNamespace(health=lambda: healthy_fixture(), close=close)
    task = asyncio.create_task(smoke.readiness(load_config(ROOT/'config/config.toml'), tmp_path, {},
        prepare=prepare, probe=lambda: []))
    await began.wait()
    task.cancel(); await asyncio.sleep(0)
    task.cancel(); await asyncio.sleep(0)
    assert not task.done() and closed == []
    finish.set()
    state = await task
    assert closed == [1] and state['cancelled'] is True
    assert state['state'] != 'READY_SMOKE_ONLY'


@cpu_async
async def test_cancel_twice_during_close_still_waits_for_close(tmp_path):
    began, finish = asyncio.Event(), asyncio.Event()
    async def prepare(*args):
        async def close(): began.set(); await finish.wait(); return {'stopped': True}
        return SimpleNamespace(health=lambda: healthy_fixture(), close=close)
    task = asyncio.create_task(smoke.readiness(load_config(ROOT/'config/config.toml'), tmp_path, {},
        prepare=prepare, probe=lambda: [123]))
    await began.wait()
    task.cancel(); await asyncio.sleep(0)
    task.cancel(); await asyncio.sleep(0)
    assert not task.done()
    finish.set()
    state = await task
    assert state['close']['stopped'] is True and state['state'] == 'BLOCKED_CLOSE_OR_CANCEL'


def test_go_or_revision_failure_before_any_gpu_probe():
    with patch.object(smoke.subprocess, 'check_output', return_value='revision\n'), \
         patch.object(smoke, 'gpu_pids', side_effect=AssertionError('GPU forbidden')):
        with pytest.raises(ValueError):
            smoke.main(['--go-ref', 'lead-ref', '--expected-revision', 'revision'])
        with pytest.raises(ValueError):
            smoke.main(['--run-readiness', '--go-ref', 'lead-ref', '--expected-revision', 'wrong'])


@pytest.mark.parametrize('pids,clear,expected', [([], True, 0), ([123], True, 2), ([], False, 2)])
def test_post_exit_verify_clean_only_queries_metadata(pids, clear, expected):
    with patch.object(smoke.subprocess, 'check_output', return_value='revision\n'), \
         patch.object(smoke, 'gpu_pids', return_value=pids), \
         patch.object(smoke, 'ports_clear', return_value=clear):
        assert smoke.main(['--verify-clean', '--go-ref', 'lead-ref',
                           '--expected-revision', 'revision']) == expected


def test_guard_blocks_external_network_key_and_database_but_allows_private_unix(tmp_path):
    inet = SimpleNamespace(family=socket.AF_INET)
    unix = SimpleNamespace(family=socket.AF_UNIX)
    assert forbidden('socket.__new__', (None, socket.AF_INET, socket.SOCK_STREAM, 0), tmp_path)
    assert forbidden('socket.connect', (inet, ('127.0.0.1', 80)), tmp_path)
    assert forbidden('socket.getaddrinfo', ('example.invalid', 80), tmp_path)
    assert forbidden('sqlite3.connect', ('anything',), tmp_path)
    assert forbidden('open', (str(Path.home()/'.config/shopaikey/live-assistant.key'),), tmp_path)
    assert forbidden('socket.bind', (unix, '/tmp/other-runtime.sock'), tmp_path)
    assert not forbidden('socket.bind', (unix, str(tmp_path/'vieneu.sock')), tmp_path)
    assert not forbidden('socket.connect', (unix, str(tmp_path/'vieneu.sock')), tmp_path)


def test_worker_sitecustomize_installs_guard_before_worker_imports(tmp_path, monkeypatch):
    monkeypatch.setenv('LA_T570_READY_RUNTIME', str(tmp_path))
    with patch('server.voice.spike.t570_ready_guard.install') as install:
        runpy.run_path(str(ROOT/'server/voice/spike/t570_ready_site/sitecustomize.py'))
    install.assert_called_once_with(str(tmp_path))


def test_worker_sitecustomize_failure_exits_instead_of_running_unguarded(tmp_path, monkeypatch):
    monkeypatch.setenv('LA_T570_READY_RUNTIME', str(tmp_path))
    with patch('server.voice.spike.t570_ready_guard.install', side_effect=RuntimeError), \
         patch('os._exit', side_effect=SystemExit(78)) as exit_process:
        with pytest.raises(SystemExit, match='78'):
            runpy.run_path(str(ROOT/'server/voice/spike/t570_ready_site/sitecustomize.py'))
    exit_process.assert_called_once_with(78)


@cpu_async
async def test_late_audit_violation_blocks_even_if_strict_health_passes(tmp_path):
    async def prepare(*args):
        async def close():
            (tmp_path/'denied-123.log').write_text('socket.getaddrinfo\n')
            return {'stopped': True}
        return SimpleNamespace(health=lambda: healthy_fixture(), close=close)
    state = await smoke.readiness(load_config(ROOT/'config/config.toml'), tmp_path, {},
        prepare=prepare, probe=lambda: [123])
    assert state['state'] == 'BLOCKED_AUDIT_OR_SOCKET' and state['denied_events'] == 1
