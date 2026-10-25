"""T5.7: request ASGI giả, token chỉ trong tmp project; không bind cổng/GPU/API."""
import asyncio
from server.app.tests.waits import WAIT_S
from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path
import runpy
from types import SimpleNamespace

import httpx
import pytest

from server.app.control import TOKEN_HEADER, TokenError, ensure_token
from server.app.session import AppSession
from server.app.ws import AppConfig, create_app

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_TOKEN = 'fixture-control-token-only-never-a-real-secret-123'


class VoicePort:
    def __init__(self): self.listening = True
    def set_listening(self, on): self.listening = on
    async def close(self): pass


class BrainPort:
    def __init__(self): self.events = []
    async def on_client(self, msg): self.events.append(msg)
    async def close(self): pass


@asynccontextmanager
async def app_client(tmp_path, *, token_kind='regular'):
    target = tmp_path / 'fixture-token'
    target.write_text(FIXTURE_TOKEN)
    target.chmod(0o600 if token_kind != 'loose' else 0o644)
    path = target
    if token_kind == 'symlink':
        path = tmp_path / 'token-link'
        path.symlink_to(target)
    app = create_app(AppConfig(port=8779, web_dir=None, fixtures_dir=None, control_token_path=path),
                     lambda hooks: VoicePort(), lambda ctx, voice: BrainPort())
    session = AppSession('fixture-control', lambda hooks: VoicePort(), lambda ctx, voice: BrainPort())
    session.controls['vision'] = 'on'
    messages = []
    session.conn = SimpleNamespace(send_json=messages.append)
    app.state.hub.sessions[session.id] = session
    app.state.hub.active = session.conn
    # Trả HTTP500 thay vì exception để bắt được lỗi input đúng tầng endpoint.
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url='http://127.0.0.1:8779') as client:
        yield client, session, messages
    await session.close()


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, WAIT_S))


@pytest.mark.parametrize('headers,content_type', [
    ({'Origin': 'https://attacker.invalid'}, 'application/x-www-form-urlencoded'),
    ({'Origin': 'null'}, 'text/plain'),
    ({'Origin': 'http://127.0.0.1:8779'}, 'application/json'),
    ({'Origin': ''}, 'application/json'),
    ({'Sec-Fetch-Site': 'cross-site'}, 'application/json'),
    ({'Sec-Fetch-Site': 'same-origin'}, 'application/json'),
    ({'Sec-Fetch-Site': 'none'}, 'application/json'),
    ({'Sec-Fetch-Site': ''}, 'application/json'),
])
def test_browser_form_or_fetch_rejected_even_with_valid_fixture_token(tmp_path, headers, content_type):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            response = await client.post('/control', headers={TOKEN_HEADER: FIXTURE_TOKEN,
                    'Content-Type': content_type, **headers}, content=b'target=listen&action=pause')
            assert response.status_code == 403
            assert session.controls['listen'] == 'on' and not messages
            assert FIXTURE_TOKEN not in response.text
    run(scenario())


@pytest.mark.parametrize('host', ['localhost:8779', 'localhost', 'evil.invalid:8779',
    '127.0.0.1.evil.invalid:8779', '127.0.0.1:1', '[::1]:8779', '127.0.0.1', '127.0.0.1:8779.'])
def test_dns_rebinding_or_noncanonical_host_never_controls(tmp_path, host):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            response = await client.post('/control', headers={TOKEN_HEADER: FIXTURE_TOKEN, 'Host': host,
                    'X-Forwarded-Host': '127.0.0.1:8779'}, json={'target': 'listen', 'action': 'pause'})
            assert response.status_code == 403
            assert session.controls['listen'] == 'on' and not messages
    run(scenario())


@pytest.mark.parametrize('token,status', [(None, 401), ('', 401), ('wrong', 403), ('x'*65536, 403)])
def test_missing_wrong_or_long_token_does_not_leak_or_execute(tmp_path, token, status, caplog):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            headers = {TOKEN_HEADER: token} if token is not None else {}
            response = await client.post('/control', headers=headers, json={'target': 'listen', 'action': 'pause'})
            assert response.status_code == status
            assert session.controls['listen'] == 'on' and not messages
            assert FIXTURE_TOKEN not in response.text + caplog.text
            assert 'x'*128 not in response.text + caplog.text
    caplog.set_level(logging.INFO)
    run(scenario())


def test_token_in_query_cookie_or_json_does_not_replace_auth_header(tmp_path):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            response = await client.post('/control?token=' + FIXTURE_TOKEN,
                headers={'Cookie': 'token=' + FIXTURE_TOKEN},
                json={'target': 'listen', 'action': 'pause', 'token': FIXTURE_TOKEN})
            assert response.status_code == 401 and not messages
    run(scenario())


@pytest.mark.parametrize('kind', ['loose', 'symlink'])
def test_unsafe_token_file_disables_control(tmp_path, kind):
    async def scenario():
        async with app_client(tmp_path, token_kind=kind) as (client, session, messages):
            response = await client.post('/control', headers={TOKEN_HEADER: FIXTURE_TOKEN},
                                         json={'target': 'listen', 'action': 'pause'})
            assert response.status_code == 503
            assert session.controls['listen'] == 'on' and not messages
    run(scenario())


def test_server_token_loader_rejects_symlink_even_when_target_is_600(tmp_path):
    target, link = tmp_path/'target', tmp_path/'link'
    target.write_text(FIXTURE_TOKEN); target.chmod(0o600); link.symlink_to(target)
    with pytest.raises(TokenError):
        ensure_token(link)
    assert target.read_text() == FIXTURE_TOKEN


@pytest.mark.parametrize('kind', ['loose', 'symlink'])
def test_la_ctl_rejects_unsafe_token_before_building_http_request(tmp_path, kind):
    token_file = tmp_path/'token'
    token_file.write_text(FIXTURE_TOKEN); token_file.chmod(0o600 if kind == 'symlink' else 0o644)
    if kind == 'symlink':
        link = tmp_path/'link'; link.symlink_to(token_file); token_file = link
    cli = runpy.run_path(str(ROOT/'bin/la-ctl'))
    with pytest.raises((SystemExit, OSError, RuntimeError)):
        cli['doc_token'](token_file)


@pytest.mark.parametrize('body', [None, [], 'listen', 1, True, {}, {'target': 'listen'},
    {'target': 'listen', 'action': 'delete'}, {'target': 'rechoose', 'action': 'pause'},
    {'target': [], 'action': 'pause'}, {'target': {}, 'action': 'pause'},
    {'target': ['listen'], 'action': 'pause'}, {'target': 'listen', 'action': []},
    {'target': 'listen', 'action': {}}, {'target': 'listen', 'action': True}])
def test_bad_json_shapes_are_400_and_have_no_side_effect(tmp_path, body):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            response = await client.post('/control', headers={TOKEN_HEADER: FIXTURE_TOKEN},
                                         content=json.dumps(body).encode())
            assert response.status_code == 400
            assert session.controls['listen'] == 'on' and not messages
    run(scenario())


@pytest.mark.parametrize('raw', [b'{', b'\xff\xfe', b'x'*1025, b'{} trailing', b''])
def test_malformed_or_oversized_body_is_rejected(tmp_path, raw):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            response = await client.post('/control', headers={TOKEN_HEADER: FIXTURE_TOKEN}, content=raw)
            assert response.status_code == 400 and not messages
    run(scenario())


def test_burst_bad_requests_isolated_and_valid_control_still_works(tmp_path):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            responses = await asyncio.gather(*(client.post('/control',
                headers={TOKEN_HEADER: 'wrong'}, json={'target': 'listen', 'action': 'toggle'}) for _ in range(128)))
            assert all(r.status_code == 403 for r in responses)
            assert session.controls['listen'] == 'on' and not messages
            response = await client.post('/control', headers={TOKEN_HEADER: FIXTURE_TOKEN},
                                         json={'target': 'listen', 'action': 'pause'})
            assert response.status_code == 200 and session.controls['listen'] == 'paused'
    run(scenario())


def test_authorized_burst_of_toggle_has_consistent_final_state(tmp_path):
    async def scenario():
        async with app_client(tmp_path) as (client, session, messages):
            responses = await asyncio.gather(*(client.post('/control',
                headers={TOKEN_HEADER: FIXTURE_TOKEN}, json={'target': 'listen', 'action': 'toggle'}) for _ in range(64)))
            assert all(r.status_code == 200 for r in responses)
            assert session.controls['listen'] == 'on'
            assert len([m for m in messages if m.get('type') == 'controls']) == 64
    run(scenario())
