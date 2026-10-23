"""Máy chủ riêng của harness; chỉ start khi caller đã có slot/GO hợp lệ.

Không gọi launcher/service, không kill tiến trình, không tự tải voice/model.
Factory app/voice do caller cấp sau preflight; test dùng ASGI/server giả.
"""
import asyncio
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import secrets
import httpx

from .runner_t570 import drain_clean


class AdmissionGate:
    def __init__(self, app, token):
        self.app, self.token = app, token
        self.accepting = True

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'lifespan':
            return await self.app(scope, receive, send)
        headers = dict(scope.get('headers', []))
        authorized = secrets.compare_digest(headers.get(b'x-t570-token', b''), self.token.encode())
        if scope['type'] == 'http':
            authorized = (authorized and scope.get('method') == 'GET' and
                          scope.get('path') in {'/ready', '/health'})
        if not authorized or (scope['type'] == 'websocket' and not self.accepting):
            if scope['type'] == 'websocket':
                await send({'type':'websocket.close', 'code':1008})
            else:
                await send({'type':'http.response.start', 'status':403, 'headers':[]})
                await send({'type':'http.response.body', 'body':b''})
            return

        async def filtered_receive():
            while True:
                event = await receive()
                if self.accepting or event['type'] != 'websocket.receive':
                    return event
                # Không đóng WS đang drain: ACK/khung trả lời request còn được nhận.
                data = event.get('bytes')
                if data and data[0] == 2:  # protocol.KIND_FRAME_IN
                    return event
                try:
                    msg = json.loads(event.get('text') or '{}')
                except (ValueError, TypeError):
                    continue
                if isinstance(msg, dict) and msg.get('type') in {
                        'tts_state', 'ping', 'frame_meta', 'frame_unchanged'}:
                    return event
                # text_in, AUDIO_IN, force_commit, interrupt, session_stop… bị bỏ.
                # Không gọi set_listening(False)/on_close ở đây: chúng hủy stream.
        await self.app(scope, filtered_receive, send)


def uvicorn_server(app, port):
    import uvicorn
    class OwnedServer(uvicorn.Server):
        @contextmanager
        def capture_signals(self):
            # Harness quản lý vòng đời, không chiếm SIGINT/SIGTERM của caller.
            yield
    return OwnedServer(uvicorn.Config(app, host='127.0.0.1', port=port,
        log_level='warning', ws_max_size=2 * 1024 * 1024 + 1024, ws_ping_interval=None))


class HarnessController:
    def __init__(self, *, slot, app_factory, driver, server_factory=uvicorn_server):
        self.slot, self.app_factory, self.driver = slot, app_factory, driver
        self.server_factory = server_factory
        self.token = secrets.token_hex(32)  # chỉ trong RAM, không report/URL
        self.server = self.task = self.gate = None
        self.shutdown_mono = None

    async def start(self, *, plan_sha256, timeout_s=30):
        self.slot.require()
        if self.task is not None or plan_sha256 != self.slot.record['plan_sha256']:
            raise ValueError('controller_plan_or_state')
        self.gate = AdmissionGate(self.app_factory(), self.token)
        self.server = self.server_factory(self.gate, self.slot.record['port'])
        self.task = asyncio.create_task(self.server.serve())
        deadline = asyncio.get_running_loop().time() + timeout_s
        while not self.server.started:
            if self.task.done():
                # Đọc exception nhưng không in payload của lỗi startup.
                if not self.task.cancelled(): self.task.exception()
                raise ValueError('harness_start_failed')
            if asyncio.get_running_loop().time() >= deadline:
                self.gate.accepting = False
                raise ValueError('harness_start_pending')
            await asyncio.sleep(.01)
        try:
            self.slot.require()
        except Exception:
            self.gate.accepting = False
            raise
        return {'host':'127.0.0.1', 'port':self.slot.record['port']}

    async def stop_new_turns(self):
        if self.gate is None:
            raise ValueError('harness_not_started')
        self.gate.accepting = False

    async def readiness_get(self, path, *, transport=None):
        if path not in {'/ready','/health'}:
            raise ValueError('readiness_path_invalid')
        self.slot.require()
        async with httpx.AsyncClient(transport=transport,timeout=5,trust_env=False,follow_redirects=False) as client:
            async with client.stream('GET',f'http://127.0.0.1:{self.slot.record["port"]}{path}',
                    headers={'X-T570-Token':self.token}) as response:
                body=b''
                async for part in response.aiter_bytes():
                    body+=part
                    if len(body)>65536: raise ValueError('readiness_body_too_large')
                return response.status_code, json.loads(body)

    async def shutdown(self, timeout_s=30):
        if self.task is None or self.gate.accepting:
            raise ValueError('shutdown_before_stop_admission')
        # Kiểm lại ngay trước đóng: finalizer snapshot cũ không đủ.
        clean = await self.driver.drain()
        if not drain_clean(clean):
            return {'stopped':False, 'reason':'pending_or_reserved'}
        self.server.should_exit = True
        try:
            await asyncio.wait_for(asyncio.shield(self.task), timeout_s)
        except asyncio.TimeoutError:
            return {'stopped':False, 'reason':'shutdown_pending'}
        if self.task.cancelled():
            return {'stopped':False, 'reason':'shutdown_cancelled'}
        self.shutdown_mono = asyncio.get_running_loop().time()
        return {'stopped':True}

    async def wait_until(self, offset):
        if self.shutdown_mono is None:
            raise ValueError('settle_before_shutdown')
        await asyncio.sleep(max(0, self.shutdown_mono + offset - asyncio.get_running_loop().time()))


def private_qa_api(path, *, controller, connect):
    """Module QA riêng, không đổi PORT/connect của bench.live_selftest đã import.

    Chỉ connect đúng endpoint của controller và header token trong RAM. Không
    dùng token qua query/history. Hàm không mở socket khi import/build adapter.
    """
    spec = importlib.util.spec_from_file_location('_t570_qa_' + secrets.token_hex(8), Path(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PORT = controller.slot.record['port']
    uri = f'ws://127.0.0.1:{module.PORT}/ws'
    origin = f'http://127.0.0.1:{module.PORT}'
    def guarded_connect(url, **kwargs):
        controller.slot.require()
        if (controller.gate is None or not controller.gate.accepting or url != uri or
                kwargs.get('origin') != origin or 'additional_headers' in kwargs):
            raise ValueError('harness_endpoint_or_admission')
        return connect(url, **kwargs, additional_headers={'X-T570-Token':controller.token})
    module.connect = guarded_connect
    return module
