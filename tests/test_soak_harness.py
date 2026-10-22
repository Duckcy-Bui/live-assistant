"""Chỉ kiểm cấu hình/gating offline, không nạp Whisper, browser hoặc GPU."""
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest
from bench.soak_server import describe, loopback_only, create_soak_app, ShopGuard, VoiceMetrics, vieneu_config

ROOT = Path(__file__).resolve().parents[1]


def test_plan_cli_does_not_load_whisper():
    result = subprocess.run([sys.executable, '-m', 'bench.soak_server'], cwd=ROOT,
                            capture_output=True, text=True, check=True, timeout=5)
    plan = json.loads(result.stdout)
    assert plan['state'] == 'PREPARED_NOT_RUN'
    assert (plan['voice'], plan['brain'], plan['tts']) == ('real', 'fake', 'fake')
    assert plan['paid_api_calls'] == 0
    assert plan['host'] == '127.0.0.1'


@pytest.mark.parametrize('port', [0, 80, 65536])
def test_bad_port_rejected_before_wiring(port):
    with pytest.raises(ValueError):
        describe(port)


@pytest.mark.parametrize('host', ['api.shopaikey.com', 'huggingface.co', '8.8.8.8', '0.0.0.0', '::'])
def test_block_external_dns_and_connect(host):
    with pytest.raises(PermissionError):
        loopback_only('socket.getaddrinfo', (host, 443))
    with pytest.raises(PermissionError):
        loopback_only('socket.connect', (None, (host, 443)))


@pytest.mark.parametrize('host', ['127.0.0.1', '::1', 'localhost', b'127.0.0.1'])
def test_allow_loopback_and_unix(host):
    loopback_only('socket.getaddrinfo', (host, 8770))
    loopback_only('socket.connect', (None, (host, 8770)))
    loopback_only('socket.connect', (None, '/run/user/1000/bus'))


def test_app_wiring_cannot_select_paid_provider_or_write_control_token():
    from fastapi import FastAPI
    fake_app = FastAPI()
    meta = {'health': None, 'barge_in': True}
    with patch('server.app.wiring.voice_factory', return_value='voice') as vf, \
         patch('server.app.wiring.brain_factory', return_value='brain') as bf, \
         patch('server.app.wiring.voice_meta', return_value=meta), \
         patch('server.app.inhibit.default_inhibit_cmd', return_value=None) as inhibit, \
         patch('server.app.ws.create_app', return_value=fake_app) as app:
        assert create_soak_app() is fake_app
    assert vf.call_args.args == ('real',)
    assert vf.call_args.kwargs['tts_engine'] == 'fake'
    assert bf.call_args.args == ('fake',)
    assert bf.call_args.kwargs['conf']['brain']['policy'] == {'observe': False, 'memory': False}
    cfg = app.call_args.args[0]
    assert cfg.control_token_path is None
    assert cfg.fixtures_dir == ROOT / 'tests/fixtures'
    inhibit.assert_called_once_with('suspend')


def test_vieneu_plan_remains_unrun_and_requires_t440():
    plan = describe(tts_mode='vieneu')
    assert plan['tts'] == 'vieneu_local+shop_guard+piper'
    assert 'T4.40' in plan['requires']
    assert plan['paid_api_calls'] == 0
    assert plan['state'] == 'PREPARED_NOT_RUN'
    with pytest.raises(ValueError):
        describe(tts_mode='openai')


def test_shop_guard_never_returns_audio_or_opens_key_and_can_cancel():
    import asyncio
    async def run():
        calls = {'calls': 0}
        guard = ShopGuard(calls)
        meta = {}
        with patch('builtins.open', side_effect=AssertionError('Không được đọc key')):
            it = guard.synth('câu mẫu', meta)
            task = asyncio.create_task(anext(it))
            await asyncio.sleep(0)
            assert calls['calls'] == 1 and not task.done()
            assert guard.cost_vnd('x', 100) == 0
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            await it.aclose()
        assert meta['model'] == 'offline-guard'
    asyncio.run(run())


def test_voice_metrics_count_engine_with_audio_separately_from_guard_attempt():
    m = VoiceMetrics()
    m.record({'type': 'voice.cost', 'engine': 'openai', 'audio_ms': 0, 'vnd': 0})
    m.record({'type': 'voice.cost', 'engine': 'vieneu_local', 'audio_ms': 100, 'vnd': 0})
    m.record({'type': 'voice.notice', 'code': 'provider_fallback', 'engine': 'piper'})
    m.record({'type': 'voice.error', 'stage': 'tts', 'text': 'không lưu'})
    m.record({'type': 'voice.cost', 'engine': 'openai', 'vnd': 1})
    assert m.tts == {'engines': {'vieneu_local': 1}, 'errors': 1, 'fallbacks': 1, 'nonzero_cost': 1}
    assert 'không lưu' not in str(m.tts)


def test_vieneu_wiring_installs_guard_before_model_load_and_keeps_chain():
    from fastapi import FastAPI
    seen, wrapped = [], []
    conf = {'tts': {'chain': [{'engine': x} for x in ('vieneu_local', 'openai', 'piper')]}}
    def guard(name, factory):
        seen.append(name)
        assert isinstance(factory(None), ShopGuard)
    def voice(*args, **kwargs):
        assert seen == ['openai', 'gemini']
        assert kwargs['tts_engine'] is None  # không bỏ fallback hoặc thay toàn engine bằng fake.
        assert kwargs['conf']['tts']['chain'] == conf['tts']['chain']
        return lambda hooks: wrapped.append(hooks)
    with patch('bench.soak_server.vieneu_config', return_value=conf), \
         patch('server.voice.tts.register', side_effect=guard), \
         patch('server.app.wiring.voice_factory', side_effect=voice), \
         patch('server.app.wiring.brain_factory', return_value=lambda *_: None) as bf, \
         patch('server.app.wiring.voice_meta', return_value={'health': None, 'barge_in': True}), \
         patch('server.app.inhibit.default_inhibit_cmd', return_value=None), \
         patch('server.app.ws.create_app', return_value=FastAPI()) as create:
        app = create_soak_app(tts_mode='vieneu', run_dir=ROOT)
    assert bf.call_args.args == ('fake',)
    assert app.router.routes[0].path == '/soak-metrics'
    import asyncio
    from server.app.session import VoiceHooks
    async def run():
        delivered = []
        async def emit(event):
            delivered.append(event)
        hooks = VoiceHooks(emit, emit, emit, lambda: 1)
        create.call_args.args[1](hooks)
        event = {'type': 'voice.cost', 'engine': 'vieneu_local', 'audio_ms': 200, 'vnd': 0}
        await wrapped[0].emit(event)
        assert delivered == [event]  # proxy không nuốt hoặc sửa event tới brain thật/fake.
        result = await app.router.routes[0].endpoint(None)
        payload = json.loads(result.body)
        assert payload['tts']['engines'] == {'vieneu_local': 1}
        assert payload['guard']['calls'] == 0
    asyncio.run(run())


def test_worker_config_socket_and_wrapper_stay_in_run_directory(tmp_path):
    from types import ModuleType
    root = tmp_path / 'project'
    run = root / 'run'
    run.mkdir(parents=True)
    (root / 'config').mkdir()
    python = root / 'python-fixture'
    python.touch()
    (root / 'config/config.toml').write_text(
        '[[tts.chain]]\nengine="vieneu_local"\nworker_python="' + str(python) +
        '"\n[[tts.chain]]\nengine="openai"\n[[tts.chain]]\nengine="piper"\n')
    with patch('bench.soak_server.ROOT', root), \
         patch.dict(sys.modules, {'server.voice.tts.vieneu_local': ModuleType('server.voice.tts.vieneu_local')}):
        conf = vieneu_config(run)
        assert conf['tts']['chain'][0]['worker_socket'] == str(run / 'vieneu.sock')
        wrapper = Path(conf['tts']['chain'][0]['worker_python'])
        assert wrapper.parent == run and wrapper.stat().st_mode & 0o777 == 0o700
        assert 'soak_worker.py' in wrapper.read_text()
        with pytest.raises(ValueError):
            vieneu_config(tmp_path)
        (root / 'config/config.toml').write_text('[[tts.chain]]\nengine="openai"\n')
        with pytest.raises(ValueError):
            vieneu_config(run)


def test_worker_wrapper_rejects_other_entrypoint_before_running_it():
    result = subprocess.run([sys.executable, str(ROOT / 'bench/soak_worker.py'), '/untrusted.py'],
                            capture_output=True, text=True, timeout=5)
    assert result.returncode != 0
    assert 'chỉ được mở worker VieNeu' in result.stderr
