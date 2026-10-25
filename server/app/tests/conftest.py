"""Chạy máy chủ thật (uvicorn) trong thread, với voice/brain giả. Client là thư viện websockets."""
import asyncio
import contextlib
import json
import math
import socket
import threading
from array import array

import pytest
import uvicorn
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from server.app import protocol as P
from server.app.fakes import fake_factories
from server.app.ws import AppConfig, create_app
from .waits import WAIT_S

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 2000
# T4.87: ngưỡng idle cho test chạy module thật (VAD/STT/brain thật): như máy chủ thật (15 s), vì client test không
# ping nền. Các test khác giữ 3 s để kiểm idle nhanh.
IDLE_THAT = 15.0


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def run_server(speed: float = 20.0, think_s: float = 0.05, end_of_turn_ms: int = 700, voice_factory=None,
               brain_factory=None, observe: bool = False, memory: bool = False, **cfg):
    port = _free_port()
    vf, bf = fake_factories(speed=speed, think_s=think_s, end_of_turn_ms=end_of_turn_ms, observe=observe, memory=memory)
    vf, bf = voice_factory or vf, brain_factory or bf
    conf = AppConfig(port=port, **{"hello_timeout_s": 1.0, "idle_timeout_s": 3.0, **cfg})
    app = create_app(conf, vf, bf)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning",
                                           ws_max_size=P.MAX_FRAME_BYTES + 1024, ws_ping_interval=None))
    ready = threading.Event()
    original_startup = server.startup
    async def startup(*args, **kwargs):
        await original_startup(*args, **kwargs)
        if server.started:
            ready.set()
    server.startup = startup
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    try:
        assert ready.wait(WAIT_S), "server không khởi động"
        yield port, app
    finally:
        server.should_exit = True
        th.join(WAIT_S)
        assert not th.is_alive(), "server test chưa dừng"


@pytest.fixture
def server():
    with run_server() as s:
        yield s


def pcm(ms: int, loud: bool) -> bytes:
    n = 16 * ms
    if not loud:
        return b"\x00\x00" * n
    return array("h", (int(0.3 * 32767 * math.sin(2 * math.pi * 300 * i / 16000)) for i in range(n))).tobytes()


class Page:
    """Client giả lập trang: ghi lại mọi message nhận được."""

    def __init__(self, ws):
        self.ws = ws
        self.got: list = []
        self.audio_seq = 0
        self.frame_seq = 0

    async def send(self, msg: dict):
        await self.ws.send(json.dumps(msg))

    async def hello(self, **kw) -> dict:
        msg = {"type": "hello", "proto": 1, "client": "test",
               "controls": {"vision": "on", "listen": "on"},
               "sharing": {"active": True, "width": 1920, "height": 1080, "surface": "window"}, **kw}
        await self.send(msg)
        return await self.until(lambda m: isinstance(m, dict) and m.get("type") == "welcome")

    async def recv(self, timeout: float = WAIT_S):
        raw = await asyncio.wait_for(self.ws.recv(), timeout)
        m = json.loads(raw) if isinstance(raw, str) else P.decode_tts(raw)
        self.got.append(m)
        return m

    async def until(self, pred, timeout: float = WAIT_S):
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            left = deadline - asyncio.get_running_loop().time()
            if left <= 0:
                raise AssertionError(f"hết {timeout}s chưa thấy message mong đợi; đã nhận: {self.types()[-15:]}")
            m = await self.recv(left)
            if pred(m):
                return m

    async def until_type(self, t: str, timeout: float = WAIT_S, **match):
        return await self.until(lambda m: isinstance(m, dict) and m.get("type") == t
                                and all(m.get(k) == v for k, v in match.items()), timeout)

    async def pcm16(self, data: bytes, realtime: bool = False):
        """Gửi PCM s16 16 kHz có sẵn (vd từ fixture), t_ms tăng 20 ms mỗi gói; realtime: mỗi gói cách 20 ms."""
        self.audio_t = max(getattr(self, "audio_t", 0.0), P.now_ms())
        for i in range(0, len(data) - len(data) % 2, 640):
            chunk = data[i:i + 640]
            if len(chunk) < 320:
                chunk += b"\x00" * (320 - len(chunk))
            await self.ws.send(P.encode_audio_in(self.audio_seq, chunk, self.audio_t))
            self.audio_seq += 1
            self.audio_t += 20
            if realtime:
                await asyncio.sleep(max(0.0, (self.audio_t - P.now_ms()) / 1000))

    async def audio(self, ms: int, loud: bool):
        # Gửi liền một lúc, nhưng t_ms tăng 20 ms mỗi gói như đồng hồ âm thanh của trang thật.
        data = pcm(ms, loud)
        self.audio_t = max(getattr(self, "audio_t", 0.0), P.now_ms())
        for i in range(0, len(data), 640):
            await self.ws.send(P.encode_audio_in(self.audio_seq, data[i:i + 640], self.audio_t))
            self.audio_seq += 1
            self.audio_t += 20

    async def frame(self, reason: int, req_id: int = 0):
        await self.ws.send(P.encode_frame_in(self.frame_seq, JPEG, 1280, 800, reason, req_id))
        self.frame_seq += 1

    def types(self):
        return [m.get("type") if isinstance(m, dict) else f"TTS_OUT t{m.turn}s{m.seg}" for m in self.got]


@contextlib.asynccontextmanager
async def page(port: int, origin: str | None = "default"):
    o = f"http://127.0.0.1:{port}" if origin == "default" else origin
    async with connect(f"ws://127.0.0.1:{port}/ws", origin=o, max_size=4 * 1024 * 1024) as ws:
        yield Page(ws)


async def close_code(p: Page, timeout: float = WAIT_S) -> int:
    try:
        while True:
            await p.recv(timeout)
    except ConnectionClosed as e:
        return e.rcvd.code if e.rcvd else 1006
