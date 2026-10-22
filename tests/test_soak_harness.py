"""Chỉ kiểm cấu hình/gating offline, không nạp Whisper, browser hoặc GPU."""
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest
from bench.soak_server import describe, loopback_only, create_soak_app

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
    meta = {'health': None, 'barge_in': True}
    with patch('server.app.wiring.voice_factory', return_value='voice') as vf, \
         patch('server.app.wiring.brain_factory', return_value='brain') as bf, \
         patch('server.app.wiring.voice_meta', return_value=meta), \
         patch('server.app.inhibit.default_inhibit_cmd', return_value=None) as inhibit, \
         patch('server.app.ws.create_app', return_value='app') as app:
        assert create_soak_app() == 'app'
    assert vf.call_args.args == ('real',)
    assert vf.call_args.kwargs['tts_engine'] == 'fake'
    assert bf.call_args.args == ('fake',)
    assert bf.call_args.kwargs['conf']['brain']['policy'] == {'observe': False, 'memory': False}
    cfg = app.call_args.args[0]
    assert cfg.control_token_path is None
    assert cfg.fixtures_dir == ROOT / 'tests/fixtures'
    inhibit.assert_called_once_with('suspend')
