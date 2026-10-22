"""Tầng /ws: FastAPI WebSocket theo docs/contracts/websocket.md. Chỉ nghe ở 127.0.0.1."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import secrets
import time
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles

from . import protocol as P
from .session import AppSession, BrainFactory, Conn, VoiceFactory

log = logging.getLogger("la.app")

REPO = Path(__file__).resolve().parents[2]


@dataclass
class AppConfig:
    port: int = 8770
    hello_timeout_s: float = 5.0
    idle_timeout_s: float = 15.0
    session_ttl_s: float = 600.0
    notice_every_s: float = 5.0          # mỗi mã notice tối đa một lần trong khoảng này
    web_dir: Path | None = REPO / "web"
    fixtures_dir: Path | None = REPO / "tests" / "fixtures"
    frame: dict = field(default_factory=lambda: {
        "interval_ms": 1000, "threshold": 0.01, "pixel_delta": 24, "settle_ms": 3000,
        "max_edge": 1280, "jpeg_quality": 0.7})
    extra_origins: tuple[str, ...] = ()  # chỉ dùng cho test

    @property
    def allowed_origins(self) -> set[str]:
        return {f"http://127.0.0.1:{self.port}", *self.extra_origins}


class Hub:
    def __init__(self, cfg: AppConfig, voice_factory: VoiceFactory, brain_factory: BrainFactory):
        self.cfg = cfg
        self.voice_factory = voice_factory
        self.brain_factory = brain_factory
        self.sessions: dict[str, AppSession] = {}
        self.active: Conn | None = None
        self._notice_at: dict[tuple[int, str], float] = {}

    # ---------- vào ----------
    async def handle(self, ws: WebSocket) -> None:
        origin = ws.headers.get("origin")
        await ws.accept()
        if origin not in self.cfg.allowed_origins:
            log.warning("từ chối Origin %r", origin)
            await ws.close(code=P.CLOSE_BAD_ORIGIN, reason="origin")
            return

        hello = await self._read_hello(ws)
        if hello is None:
            return

        await self._gc()
        resume_id = (hello.get("resume") or {}).get("session_id") if isinstance(hello.get("resume"), dict) else None
        session = self.sessions.get(resume_id) if isinstance(resume_id, str) else None
        resumed = session is not None
        if session is None:
            session = AppSession("s_" + secrets.token_hex(8), self.voice_factory, self.brain_factory)
            self.sessions[session.id] = session

        conn = Conn(ws)
        old, self.active = self.active, conn
        if old is not None:
            await old.close(P.CLOSE_REPLACED, "replaced")
        if session.conn is not None and session.conn is not old:
            await session.conn.close(P.CLOSE_REPLACED, "replaced")

        await session.attach(conn, hello)
        conn.send_json({
            "type": "welcome", "proto": P.PROTO, "session_id": session.id, "resumed": resumed,
            **session.brain.welcome_info(),
            "session": "active" if session.active else "stopped",
            "controls": dict(session.controls), "frame": dict(self.cfg.frame),
            "state": "idle" if session.active else "stopped",
        })
        if resumed:
            for m in session.brain.resume_messages():
                conn.send_json(m)
        log.info("kết nối: phiên %s, resumed=%s", session.id, resumed)

        try:
            await self._loop(ws, conn, session)
        finally:
            await conn.finish()
            if self.active is conn:
                self.active = None
            await session.detach(conn)
            log.info("mất kết nối: phiên %s", session.id)

    async def _read_hello(self, ws: WebSocket) -> dict | None:
        try:
            msg = await asyncio.wait_for(ws.receive(), self.cfg.hello_timeout_s)
        except asyncio.TimeoutError:
            await ws.close(code=P.CLOSE_BAD_HELLO, reason="hello timeout")
            return None
        if msg["type"] == "websocket.disconnect":
            return None
        text = msg.get("text")
        try:
            hello = json.loads(text) if text and len(text) <= P.MAX_JSON_BYTES else None
        except json.JSONDecodeError:
            hello = None
        if not isinstance(hello, dict) or hello.get("type") != "hello":
            await ws.close(code=P.CLOSE_BAD_HELLO, reason="expected hello")
            return None
        if hello.get("proto") != P.PROTO:
            await ws.close(code=P.CLOSE_BAD_HELLO, reason=f"proto {hello.get('proto')!r} != {P.PROTO}")
            return None
        return hello

    async def _loop(self, ws: WebSocket, conn: Conn, session: AppSession) -> None:
        while not conn.closed:
            try:
                msg = await asyncio.wait_for(ws.receive(), self.cfg.idle_timeout_s)
            except asyncio.TimeoutError:
                await conn.close(P.CLOSE_TIMEOUT, "idle")
                return
            except RuntimeError:  # đã đóng từ phía mình (vd bị thay bằng kết nối mới)
                return
            if msg["type"] == "websocket.disconnect":
                return
            try:
                if msg.get("bytes") is not None:
                    await self._on_binary(conn, session, msg["bytes"])
                elif msg.get("text") is not None:
                    await self._on_text(conn, session, msg["text"])
            except Exception:
                log.exception("lỗi xử lý message")
                self._notice(conn, "error", "server_error", "Máy chủ gặp lỗi khi xử lý một message.")

    # ---------- binary ----------
    async def _on_binary(self, conn: Conn, session: AppSession, data: bytes) -> None:
        try:
            pkt = P.decode_binary(data)
        except P.PacketError as e:
            self._notice(conn, "warn", e.code, str(e))
            return
        if isinstance(pkt, P.AudioIn):
            await session.on_audio(pkt)
        else:
            session.on_frame(pkt)

    # ---------- JSON ----------
    async def _on_text(self, conn: Conn, session: AppSession, text: str) -> None:
        rx_ms = P.now_ms()
        if len(text.encode()) > P.MAX_JSON_BYTES:
            self._notice(conn, "warn", "too_large", "Message JSON vượt 64 KB, đã bỏ.")
            return
        try:
            msg = json.loads(text)
        except json.JSONDecodeError:
            msg = None
        if not isinstance(msg, dict) or not isinstance(msg.get("type"), str):
            self._notice(conn, "warn", "bad_packet", "Message JSON sai định dạng.")
            return
        t = msg["type"]
        if t == "ping":
            session.on_ping(msg)
            tx_ms = P.now_ms()
            conn.send_json({"type": "pong", "t_ms": msg.get("t_ms"), "server_rx_ms": rx_ms,
                            "server_tx_ms": tx_ms, "server_t_ms": tx_ms})
        elif t == "controls":
            try:
                await session.set_controls(msg.get("vision"), msg.get("listen"), by="page")
            except ValueError as e:
                self._notice(conn, "warn", "bad_packet", f"controls sai: {e}")
        elif t == "tts_state":
            await session.on_tts_state(msg)
        elif t == "interrupt":
            await session.voice.on_client(msg)
            await session.brain.on_client(msg)
        elif t == "session_stop":
            await session.stop_session(msg.get("by") if msg.get("by") in ("button", "hotkey") else "button")
        elif t == "session_start":
            await session.start_session(msg, msg.get("by") if msg.get("by") in ("button", "hotkey") else "button")
        elif t == "text_in":
            body = msg.get("text")
            if not session.active:
                self._notice(conn, "warn", "session_stopped", "Phiên đã dừng. Bấm “Bắt đầu” để tiếp tục.")
            elif not isinstance(body, str) or not body.strip():
                self._notice(conn, "warn", "bad_packet", "text_in rỗng.")
            elif len(body) > P.MAX_TEXT_IN_CHARS:
                self._notice(conn, "warn", "too_large", f"text_in dài quá {P.MAX_TEXT_IN_CHARS} ký tự.")
            else:
                await session.brain.on_client(msg)
        elif t == "profile_set":
            await session.brain.on_client(msg)
        elif t == "frame_unavailable":
            session.on_frame_unavailable(msg.get("id"))
        elif t == "turn_commit":
            await session.on_turn_commit(msg)
        elif t == "frame_unchanged":
            session.on_frame_unchanged(msg)
        elif t == "hello":
            self._notice(conn, "warn", "bad_packet", "hello chỉ gửi một lần đầu kết nối.")
        else:
            log.info("bỏ qua type lạ %r", t)

    # ---------- tiện ích ----------
    def _notice(self, conn: Conn, level: str, code: str, message: str) -> None:
        key = (id(conn), code)
        now = time.monotonic()
        if now - self._notice_at.get(key, -1e9) < self.cfg.notice_every_s:
            return
        self._notice_at[key] = now
        conn.send_json({"type": "notice", "level": level, "code": code, "message": message})

    async def _gc(self) -> None:
        now = time.monotonic()
        for sid, s in list(self.sessions.items()):
            if s.conn is None and s.detached_mono is not None and now - s.detached_mono > self.cfg.session_ttl_s:
                del self.sessions[sid]
                await s.close()

    async def shutdown(self) -> None:
        if self.active is not None:
            await self.active.close(P.CLOSE_GOING_AWAY, "shutdown")
        for s in list(self.sessions.values()):
            await s.close()
        self.sessions.clear()


def create_app(cfg: AppConfig, voice_factory: VoiceFactory, brain_factory: BrainFactory) -> FastAPI:
    hub = Hub(cfg, voice_factory, brain_factory)

    @contextlib.asynccontextmanager
    async def lifespan(_app):
        yield
        await hub.shutdown()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.hub = hub

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        await hub.handle(ws)

    if cfg.fixtures_dir and cfg.fixtures_dir.is_dir():
        app.mount("/fixtures", StaticFiles(directory=cfg.fixtures_dir), name="fixtures")
    if cfg.web_dir and cfg.web_dir.is_dir():
        app.mount("/", StaticFiles(directory=cfg.web_dir, html=True), name="web")
    return app
