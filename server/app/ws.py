"""Tầng /ws: FastAPI WebSocket theo docs/contracts/websocket.md. Chỉ nghe ở 127.0.0.1."""
from __future__ import annotations

import asyncio
import contextlib
import inspect
import json
import logging
import secrets
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import protocol as P
from .control import TokenError, check_request, ensure_token, parse_command
from .inhibit import Inhibitor, default_inhibit_cmd
from .health_log import HealthLog, boot_id, git_commit
from .health_report import trial_page_state
from .trial_log import TrialLog, record_from_msg as trial_record
from .turn_log import TurnLog
from .settings import CAU_CAI_DAT_SAI, KHOA, SettingsStore, kiem_gia_tri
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
        "max_edge": 1280, "jpeg_quality": 0.9})    # T4.73: [app].max_edge; T4.39: [app].jpeg_quality
    extra_origins: tuple[str, ...] = ()  # chỉ dùng cho test
    health: Callable[[], dict] | None = None   # tình trạng voice (server/voice/health.py); None = luôn sẵn sàng
    health_poll_s: float = 5.0
    features: dict = field(default_factory=lambda: {"barge_in": True})
    privacy: dict = field(default_factory=lambda: {"llm": None, "tts": None, "tts_mode": None})   # nơi nhận dữ liệu thật
    control_token_path: Path | None = None   # T5.4: file token cho POST /control; None = tắt endpoint
    inhibit_cmd: list[str] | None = None     # T5.17 (L-34): lệnh chặn ngủ/khoá khi có phiên bật; None = không chặn
    inhibit_mode: str | None = None          # "suspend" | "idle+suspend"; chỉ để báo trang (keep_awake.mode)
    # T5.24: lệnh chặn theo chế độ khi đổi lúc chạy; test thay bằng lệnh giả để không chặn ngủ máy thật
    inhibit_cmd_for: Callable[[str], list[str] | None] = default_inhibit_cmd
    settings_path: Path | None = None        # data/settings.json; None = không lưu (test)
    turn_log_dir: Path | None = None         # T5.50: data/logs (turns-<ngày>.jsonl); None = không ghi (test)
    health_log_dir: Path | None = None       # T5.56: data/logs (health-<ngày>.jsonl); None = không ghi (test)
    # L-61 (thiết kế la-voice docs/spike/android-stt-usb.md): khởi động /stt cổng riêng (8771) trong CÙNG tiến trình,
    # dùng chung Whisper. Hàm async trả hàm dừng (sync hoặc async). None = tắt (mặc định, [app.usb_stt].enabled = false).
    usb_stt_start: Callable[[], Awaitable[Any]] | None = None
    usb_stt_port: int | None = None
    health_heartbeat_s: float = 60.0         # T5.61: nhịp heartbeat trong health log
    trial_log_dir: Path | None = None        # T5.65: data/logs (trial-<ngày>.jsonl); None = tắt nhật ký dùng thử
    settings_defaults: dict = field(default_factory=lambda: {"tts_voice": None, "voice_commands": False, "light_model": None})

    @property
    def allowed_origins(self) -> set[str]:
        return {f"http://127.0.0.1:{self.port}", *self.extra_origins}


def csp(port: int) -> str:
    """Trang chỉ tải từ chính máy chủ này; WebSocket chỉ tới /ws của nó."""
    return ("default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self'; img-src 'self' blob:; "
            f"media-src 'self' blob: mediastream:; connect-src 'self' ws://127.0.0.1:{port}; "
            "font-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class Hub:
    def __init__(self, cfg: AppConfig, voice_factory: VoiceFactory, brain_factory: BrainFactory):
        self.cfg = cfg
        self.voice_factory = voice_factory
        self.brain_factory = brain_factory
        self.sessions: dict[str, AppSession] = {}
        self.active: Conn | None = None
        self._notice_at: dict[tuple[int, str], float] = {}
        self.last_health: dict = {"type": "health", "ready": True, "status": "ready", "problems": []}
        self.inhibitor = Inhibitor(cfg.inhibit_cmd)
        self._ka_last: dict | None = None
        # T5.24: mặc định = config.toml; data/settings.json ghi đè. Áp chế độ chặn ngủ đã lưu ngay khi khởi động.
        self.mac_dinh = {"tts_voice": None, "voice_commands": False, "light_model": None, **cfg.settings_defaults,
                         "inhibit": cfg.inhibit_mode or False}
        self.settings = SettingsStore(cfg.settings_path)
        self.turn_log = TurnLog(cfg.turn_log_dir) if cfg.turn_log_dir is not None else None
        self.health_log = (HealthLog(cfg.health_log_dir, cfg.health_heartbeat_s)
                           if cfg.health_log_dir is not None else None)
        self.trial_log = TrialLog(cfg.trial_log_dir) if cfg.trial_log_dir is not None else None
        self._trial_rid: OrderedDict[str, dict] = OrderedDict()   # T5.65: 200 request_id gần nhất (chống ghi trùng)
        self.started_mono = time.monotonic()
        self._hb_mono = self.started_mono
        self.settings.load()
        if "inhibit" in self.settings.values:
            mode = self.settings.values["inhibit"]
            self.inhibitor.cmd = cfg.inhibit_cmd_for(mode) if mode else None
            cfg.inhibit_mode = mode or None

    def keep_awake(self) -> dict:
        """websocket.md 4.16: trạng thái giữ máy thức đã xác nhận (tiến trình chặn còn sống)."""
        ho_tro = self.inhibitor.cmd is not None
        return {"active": self.inhibitor.active, "mode": self.cfg.inhibit_mode if ho_tro else None, "supported": ho_tro}

    def health(self, event: str, **fields) -> None:
        """T5.56: sự kiện sức khoẻ mức máy chủ (health-<ngày>.jsonl)."""
        if self.health_log is not None:
            self.health_log.event(event, **fields)

    def heartbeat(self, now: float | None = None) -> bool:
        """T5.61: một dòng `heartbeat` mỗi health_heartbeat_s giây (gọi từ vòng poll_health)."""
        now = time.monotonic() if now is None else now
        if self.health_log is None or now - self._hb_mono < self.cfg.health_heartbeat_s:
            return False
        self._hb_mono = now
        self.health("heartbeat", uptime_s=round(now - self.started_mono, 1),
                    sessions_active=sum(1 for s in self.sessions.values() if s.active),
                    ws_connected=self.active is not None)
        return True

    async def update_inhibit(self, *, push: bool = True, force: bool = False) -> None:
        """L-34: còn phiên nào đang bật (kể cả đang chờ nối lại trong session_ttl_s) thì chặn ngủ/khoá.
        Đổi trạng thái (hoặc force sau session_start/stop) thì đẩy `keep_awake` cho trang đã nhận welcome."""
        truoc = self.inhibitor.active
        if any(s.active for s in self.sessions.values()):
            await self.inhibitor.acquire()
        else:
            await self.inhibitor.release()
        if self.inhibitor.active != truoc:
            self.health("inhibit_on" if self.inhibitor.active else "inhibit_off", mode=self.cfg.inhibit_mode)
        ka = self.keep_awake()
        force = force and ka["supported"]          # không hỗ trợ: trang đã biết từ welcome, khỏi báo lại
        if push and (force or ka != self._ka_last) and self.active is not None and self.active.welcomed:
            self.active.send_json({"type": "keep_awake", **ka})
        self._ka_last = ka

    # ---------- cài đặt (T5.24, websocket.md 4.17) ----------
    def settings_values(self) -> dict:
        return {**self.mac_dinh, **self.settings.values}

    @staticmethod
    def voice_catalog(session: AppSession) -> list[dict] | None:
        """Danh sách giọng do voice cung cấp (`voice_catalog()`, la-voice 7a389ee). id = tên giọng của gói (có dấu).
        Voice chưa hỗ trợ hoặc chuỗi không có VieNeu (trả []) thì None: trang ẩn ô chọn giọng."""
        fn = getattr(session.voice, "voice_catalog", None)
        if not callable(fn):
            return None
        try:
            ds = fn()
        except Exception as e:  # voice lỗi thì coi như chưa có danh sách
            log.warning("voice_catalog lỗi: %s", type(e).__name__)
            return None
        ds = [{"id": g["id"], "name": g["name"]} for g in list(ds or [])[:50]
              if isinstance(g, dict) and isinstance(g.get("id"), str) and isinstance(g.get("name"), str)]
        return ds or None

    @staticmethod
    def model_catalog(session: AppSession) -> list[dict] | None:
        """T4.88 / L-48: model lượt thường do brain cung cấp (`model_catalog()`, websocket.md 4.17). Tiền ước tính mỗi
        lượt là số của brain (theo bảng giá shop), trang không tự tính. Brain chưa có hook thì None: trang ẩn ô chọn."""
        fn = getattr(session.brain, "model_catalog", None)
        if not callable(fn):
            return None
        try:
            ds = fn()
        except Exception as e:  # brain lỗi thì coi như chưa có danh sách
            log.warning("model_catalog lỗi: %s", type(e).__name__)
            return None
        so = lambda x: x if isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0 else None
        ds = [{"id": m["id"], "name": m["name"], "available": m.get("available") is True,
               "reason": m.get("reason") if isinstance(m.get("reason"), str) else None,
               "est_vnd_per_turn": so(m.get("est_vnd_per_turn"))}
              for m in list(ds or [])[:10]
              if isinstance(m, dict) and isinstance(m.get("id"), str) and isinstance(m.get("name"), str)]
        return ds or None

    def settings_info(self, session: AppSession) -> dict:
        return {"revision": self.settings.revision, "values": self.settings_values(), "defaults": dict(self.mac_dinh),
                "overridden": sorted(self.settings.values), "voices": self.voice_catalog(session),
                "models": self.model_catalog(session),
                "inhibit_supported": self.cfg.inhibit_cmd_for("suspend") is not None,
                "applied": dict(session.settings_applied), "load_error": self.settings.load_error}

    async def apply_to_session(self, session: AppSession, keys) -> None:
        """Đưa giọng đọc / lệnh nói tới voice / brain qua hook tuỳ chọn `apply_settings(dict) -> các khoá đã áp`.
        Chưa có hook thì giữ "pending": đã lưu nhưng chưa có tác dụng (không giả là đã áp)."""
        vals = self.settings_values()
        for ten, khoa in (("voice", "tts_voice"), ("brain", "voice_commands"), ("brain", "light_model")):
            if khoa not in keys:
                continue
            fn = getattr(getattr(session, ten), "apply_settings", None)
            if not callable(fn):
                session.settings_applied[khoa] = "pending"
                continue
            try:
                r = fn({khoa: vals[khoa]})
                if inspect.isawaitable(r):
                    r = await r
                session.settings_applied[khoa] = "now" if r and khoa in r else "pending"
            except Exception as e:
                log.warning("apply_settings(%s) lỗi: %s", khoa, type(e).__name__)
                session.settings_applied[khoa] = "error"

    async def on_settings_set(self, conn: Conn, session: AppSession, msg: dict) -> None:
        rid = msg.get("request_id")
        if not isinstance(rid, str) or not 0 < len(rid) <= 64:
            self._notice(conn, "warn", "bad_packet", chi_tiet="settings_set thiếu request_id hợp lệ")
            return

        def tra(ok: bool, code: str | None = None, message: str | None = None) -> None:
            conn.send_json({"type": "settings_result", "request_id": rid, "ok": ok, "code": code, "message": message,
                            "settings": self.settings_info(session)})

        changes = msg.get("changes")
        if not isinstance(changes, dict) or not changes:
            return tra(False, "invalid", CAU_CAI_DAT_SAI)
        giong = self.voice_catalog(session)
        models = self.model_catalog(session)
        for k, v in changes.items():
            if k not in KHOA:
                return tra(False, "invalid", CAU_CAI_DAT_SAI)
            if k == "tts_voice" and v is not None and giong is None:
                return tra(False, "unsupported", "Chưa có danh sách giọng để chọn.")
            if k == "light_model" and v is not None and models is None:
                return tra(False, "unsupported", "Chưa có danh sách model để chọn.")
            loi = kiem_gia_tri(k, v, giong, models)
            if loi:
                return tra(False, "invalid", loi)
        if msg.get("expected_revision") != self.settings.revision:
            return tra(False, "conflict", "Cài đặt đã thay đổi ở nơi khác. Đã tải giá trị mới; kiểm tra rồi lưu lại.")
        moi = dict(self.settings.values)
        for k, v in changes.items():
            if v is None or v == self.mac_dinh.get(k):
                moi.pop(k, None)          # về mặc định của config.toml
            else:
                moi[k] = v
        try:
            self.settings.save(moi)
        except OSError as e:
            log.warning("Không lưu được cài đặt: %s", type(e).__name__)
            return tra(False, "io_error", "Chưa lưu được cài đặt.")
        if "inhibit" in changes:
            mode = self.settings_values()["inhibit"]
            await self.inhibitor.doi_lenh(self.cfg.inhibit_cmd_for(mode) if mode else None)
            self.cfg.inhibit_mode = mode or None
            await self.update_inhibit(force=True)
        await self.apply_to_session(session, changes.keys())
        tra(True)

    # ---------- nhật ký dùng thử (T5.65, websocket.md 4.19) ----------
    async def on_trial_event(self, conn: Conn, session: AppSession, msg: dict) -> None:
        """Chủ dự án bấm trong khung "Nhật ký dùng thử": ghi trial-<ngày>.jsonl rồi trả trạng thái mới."""
        rid = msg.get("request_id")
        if not isinstance(rid, str) or not 0 < len(rid) <= 64:
            self._notice(conn, "warn", "bad_packet", chi_tiet="trial_event thiếu request_id hợp lệ")
            return
        if self.trial_log is None:
            conn.send_json({"type": "trial_result", "request_id": rid, "ok": False, "code": "unsupported",
                            "message": "Máy chủ chưa bật nhật ký dùng thử.", "state": None})
            return
        # Cùng request_id gửi lại (vd hai tab, gửi lại sau khi nối lại): trả lại kết quả cũ, không ghi thêm dòng.
        da_co = self._trial_rid.get(rid)
        if da_co is None:
            rec, loi = trial_record(msg)
            ok, code = False, "invalid"
            if rec is not None:
                # Ngữ cảnh máy chủ biết lúc bấm (không phải chữ người dùng): hồ sơ việc, nhìn bật/tắt, phiên bật/dừng.
                pf = getattr(session.brain, "profile", None)
                pf = pf.get("id") if isinstance(pf, dict) else getattr(pf, "id", None)
                ok = self.trial_log.event({**rec, "profile": pf if isinstance(pf, str) else None,
                                           "vision": session.controls.get("vision"),
                                           "session_active": session.active}, session.id)
                code, loi = (None, None) if ok else ("write_failed", "máy chủ không ghi được tệp nhật ký trong máy")
            da_co = {"ok": ok, "code": code, "message": loi}
            self._trial_rid[rid] = da_co
            while len(self._trial_rid) > 200:
                self._trial_rid.popitem(last=False)
            lap = False
        else:
            lap = True
        conn.send_json({"type": "trial_result", "request_id": rid, **da_co, "duplicate": lap,
                        "state": await asyncio.to_thread(trial_page_state, self.cfg.trial_log_dir)})

    def health_full(self) -> dict:
        if self.cfg.health is None:
            return {"ready": True, "status": "ready", "problems": []}
        try:
            return self.cfg.health()
        except Exception as e:  # health hỏng thì báo lỗi, không làm sập máy chủ
            return {"ready": False, "status": "error", "problems": [f"health: {type(e).__name__}"]}

    async def poll_health(self) -> None:
        """Đẩy `health` xuống trang khi tình trạng voice đổi (sẵn sàng / hạn chế / lỗi)."""
        while True:
            try:
                h = await asyncio.to_thread(self.health_full)
                msg = {"type": "health", "ready": bool(h.get("ready")), "status": h.get("status"),
                       "problems": list(h.get("problems") or [])}
                if msg != self.last_health:
                    self.last_health = msg
                    if self.active is not None:
                        self.active.send_json(msg)
                await self._gc()
                self.heartbeat()
            except Exception as e:  # T5.56: một vòng lỗi không được dừng hẳn vòng theo dõi (dùng nhiều ngày liền)
                log.exception("lỗi vòng health")
                self.health("app_error", where="health_poll", error=type(e).__name__)
            await asyncio.sleep(self.cfg.health_poll_s)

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
            session = AppSession("s_" + secrets.token_hex(8), self.voice_factory, self.brain_factory,
                                 half_duplex_default=not self.cfg.features.get("barge_in", True))
            session.on_active_change = self.update_inhibit
            session.turn_log = self.turn_log
            session.health_log = self.health_log
            self.sessions[session.id] = session
            await self.apply_to_session(session, self.settings.values.keys())   # T5.24: chỉ khoá đã ghi đè

        conn = Conn(ws)
        old, self.active = self.active, conn
        if old is not None:
            await old.close(P.CLOSE_REPLACED, "replaced")
        if session.conn is not None and session.conn is not old:
            await session.conn.close(P.CLOSE_REPLACED, "replaced")

        await session.attach(conn, hello)
        # T5.56: kết nối mới / nối lại phiên cũ (resume_expired: trang xin nối lại nhưng phiên đã hết hạn)
        session.health("ws_reconnect" if resumed else "ws_connect", session_active=session.active,
                       **({} if resumed or not resume_id else {"reason": "resume_expired"}))
        if session.active:
            if resumed and session._active_since is not None:
                session.health("session_resume")
            else:
                session.mark_active("hello")
        elif session._active_since is not None:   # trang tải lại báo đã dừng: phiên đang bật coi như kết thúc
            session.health("session_stop", by="page_reload", active_s=session.active_seconds())
            session._active_since = None
        await self.update_inhibit(push=False)
        conn.send_json({
            "type": "welcome", "proto": P.PROTO, "session_id": session.id, "resumed": resumed,
            **session.brain.welcome_info(),
            "session": "active" if session.active else "stopped",
            "health": {k: v for k, v in self.last_health.items() if k != "type"},
            "features": {**self.cfg.features, **session.features()}, "privacy": dict(self.cfg.privacy),
            "audio_device": {"headphones": session.headphones, "half_duplex": session.half_duplex},
            "controls": dict(session.controls), "frame": dict(self.cfg.frame),
            "state": "idle" if session.active else "stopped",
            "keep_awake": self.keep_awake(),
            "settings": self.settings_info(session),
            "trial": await asyncio.to_thread(trial_page_state, self.cfg.trial_log_dir),   # T5.65; None = tắt
        })
        conn.welcomed = True
        if resumed:
            for m in session.brain.resume_messages():
                conn.send_json(session.history_with_acceptance(m))
        log.info("kết nối: phiên %s, resumed=%s", session.id, resumed)

        t_noi = time.monotonic()
        try:
            await self._loop(ws, conn, session)
        finally:
            await conn.finish()
            if self.active is conn:
                self.active = None
            await session.detach(conn)
            session.health("ws_disconnect", reason=conn.close_reason or "error", code=conn.close_code,
                           connected_s=round(time.monotonic() - t_noi, 1))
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
                if conn.close_reason is None:
                    conn.close_reason, conn.close_code = "client", msg.get("code")
                return
            try:
                if msg.get("bytes") is not None:
                    await self._on_binary(conn, session, msg["bytes"])
                elif msg.get("text") is not None:
                    await self._on_text(conn, session, msg["text"])
            except Exception as e:
                log.exception("lỗi xử lý message")
                self._notice(conn, "error", "server_error")
                session.health("app_error", where="message", error=type(e).__name__)

    # ---------- binary ----------
    async def _on_binary(self, conn: Conn, session: AppSession, data: bytes) -> None:
        try:
            pkt = P.decode_binary(data)
        except P.PacketError as e:
            self._notice(conn, "warn", e.code, chi_tiet=str(e))
            return
        if isinstance(pkt, P.AudioIn):
            await session.on_audio(pkt)
        else:
            session.on_frame(pkt)

    # ---------- JSON ----------
    async def _on_text(self, conn: Conn, session: AppSession, text: str) -> None:
        rx_ms = P.now_ms()
        if len(text.encode()) > P.MAX_JSON_BYTES:
            self._notice(conn, "warn", "too_large", chi_tiet="JSON vượt 64 KB")
            return
        try:
            msg = json.loads(text)
        except json.JSONDecodeError:
            msg = None
        if not isinstance(msg, dict) or not isinstance(msg.get("type"), str):
            self._notice(conn, "warn", "bad_packet", chi_tiet="JSON sai định dạng")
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
                self._notice(conn, "warn", "bad_packet", chi_tiet=f"controls sai: {e}")
        elif t == "tts_state":
            await session.on_tts_state(msg)
        elif t == "tts_stop_timing":
            if not await session.on_tts_stop_timing(msg):
                self._notice(conn, "warn", "bad_packet", chi_tiet="tts_stop_timing sai định dạng")
        elif t == "interrupt":
            await session.voice.on_client(msg)
            await session.brain.on_client(msg)
        elif t == "session_stop":
            await session.stop_session(msg.get("by") if msg.get("by") in ("button", "hotkey") else "button")
            await self.update_inhibit(force=True)
        elif t == "session_start":
            await session.start_session(msg, msg.get("by") if msg.get("by") in ("button", "hotkey") else "button")
            await self.update_inhibit(force=True)
        elif t == "text_in":
            body = msg.get("text")
            if not session.active:
                self._notice(conn, "warn", "session_stopped", "Phiên đã dừng. Bấm “Bắt đầu” để tiếp tục.")
            elif not isinstance(body, str) or not body.strip():
                self._notice(conn, "warn", "bad_packet", "Chưa có câu hỏi để gửi.")
            elif len(body) > P.MAX_TEXT_IN_CHARS:
                self._notice(conn, "warn", "too_large", f"Câu hỏi quá dài. Giới hạn {P.MAX_TEXT_IN_CHARS} ký tự.")
            else:
                await session.brain.on_client(msg)
        elif t == "profile_set":
            await session.brain.on_client(msg)
        elif t == "frame_unavailable":
            session.on_frame_unavailable(msg.get("id"))
        elif t == "memory_request":
            if not await session.on_memory(msg):
                self._notice(conn, "warn", "bad_packet", chi_tiet="memory_request thiếu request_id hợp lệ")
        elif t == "card_mark":
            if not await session.on_card_mark(msg):
                self._notice(conn, "warn", "bad_packet", chi_tiet="card_mark thiếu request_id hợp lệ")
        elif t == "tts_preview":
            if not await session.on_tts_preview(msg):
                self._notice(conn, "warn", "bad_packet", chi_tiet="tts_preview thiếu request_id hợp lệ")
        elif t == "frame_meta":
            session.on_frame_meta(msg)
        elif t in ("observe_set", "observe_candidate", "observe_invalidate"):
            if not await session.on_observe(msg):
                self._notice(conn, "warn", "bad_packet", chi_tiet=f"{t} sai định dạng")
        elif t == "audio_device":
            await session.set_audio_device(msg)
        elif t == "settings_set":
            await self.on_settings_set(conn, session, msg)
        elif t == "trial_event":
            await self.on_trial_event(conn, session, msg)
        elif t == "turn_commit":
            await session.on_turn_commit(msg)
        elif t == "frame_unchanged":
            session.on_frame_unchanged(msg)
        elif t == "hello":
            self._notice(conn, "warn", "bad_packet", chi_tiet="hello gửi lần hai")
        else:
            log.info("bỏ qua type lạ %r", t)

    # ---------- tiện ích ----------
    # ui-copy mục 16: câu người dùng thấy; chi tiết giao thức chỉ ghi log để chẩn đoán.
    CAU_NOTICE = {
        "bad_packet": "Dữ liệu gửi chưa hợp lệ. Thử lại thao tác vừa rồi.",
        "too_large": "Dữ liệu gửi quá lớn nên đã bỏ. Thử lại với nội dung ngắn hơn.",
        "server_error": "Máy chủ chưa xử lý được yêu cầu. Bạn có thể thử lại sau.",
    }

    def _notice(self, conn: Conn, level: str, code: str, message: str | None = None, *, chi_tiet: str | None = None) -> None:
        if chi_tiet:
            log.info("notice %s: %s", code, chi_tiet)
        message = message or self.CAU_NOTICE.get(code) or chi_tiet or code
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
                s.health("session_expired", was_active=s.active, active_s=s.active_seconds())
                await s.close()
        await self.update_inhibit()

    async def control(self, target: str, action: str | None) -> tuple[int, dict]:
        """Lệnh từ phím tắt (bin/la-ctl) → controls by "shortcut", giống nút trên trang (T5.4)."""
        session = next((s for s in self.sessions.values() if s.conn is not None and s.conn is self.active), None)
        if session is None:
            return 409, {"ok": False, "error": "Chưa có trang Live Assistant nào đang mở."}
        if not session.active:
            return 409, {"ok": False, "error": "Phiên đã dừng. Bấm “Bắt đầu” trên trang."}
        if target == "rechoose":
            # getDisplayMedia cần thao tác của người dùng: chỉ nhắc trên trang.
            await session.send({"type": "rechoose_request", "by": "shortcut"})
            return 200, {"ok": True, "controls": dict(session.controls)}
        cur = session.controls[target]
        if target == "vision" and cur == "off":
            return 409, {"ok": False, "error": "Chưa chia sẻ cửa sổ."}
        new = {"pause": "paused", "resume": "on"}.get(action) or ("paused" if cur == "on" else "on")
        await session.set_controls(**{target: new}, by="shortcut")
        return 200, {"ok": True, "controls": dict(session.controls)}

    async def shutdown(self) -> None:
        if self.active is not None:
            await self.active.close(P.CLOSE_GOING_AWAY, "shutdown")
        for s in list(self.sessions.values()):
            await s.close()
        self.sessions.clear()
        await self.inhibitor.release()


def create_app(cfg: AppConfig, voice_factory: VoiceFactory, brain_factory: BrainFactory) -> FastAPI:
    hub = Hub(cfg, voice_factory, brain_factory)
    hub.usb_stt_on = False                   # L-61: /stt qua cáp đang mở; /health báo on/off (không kèm token)

    @contextlib.asynccontextmanager
    async def lifespan(_app):
        _app.state.loop = asyncio.get_running_loop()
        if hub.health_log is not None:
            hub.health("server_start", commit=await asyncio.to_thread(git_commit, REPO), port=cfg.port,
                       boot_id=boot_id(), heartbeat_s=cfg.health_heartbeat_s)
        poller = asyncio.create_task(hub.poll_health())
        dung_usb = None
        # Dọn trong finally: lifespan thoát bằng ngoại lệ (huỷ task, lỗi) vẫn dừng /stt, đặt lại cờ và tắt hub
        # (P2 la-brain dd0aae3 trên 5f0c6da).
        try:
            if cfg.usb_stt_start is not None:
                # Lỗi /stt (cổng bận, Whisper chưa sẵn) không làm hỏng máy chủ chính; chỉ ghi tên lỗi, không ghi chi tiết.
                try:
                    dung_usb = await cfg.usb_stt_start()
                    hub.usb_stt_on = True
                    hub.health("usb_stt_start", port=cfg.usb_stt_port)
                except Exception as e:
                    log.warning("không mở được /stt qua cáp: %s", type(e).__name__)
                    hub.health("usb_stt_error", stage="start", error=type(e).__name__)
            yield
        finally:
            hub.usb_stt_on = False
            if dung_usb is not None:
                try:
                    r = dung_usb()
                    if inspect.isawaitable(r):
                        await r
                    hub.health("usb_stt_stop")
                except Exception as e:
                    hub.health("usb_stt_error", stage="stop", error=type(e).__name__)
            poller.cancel()
            await hub.shutdown()
            hub.health("server_stop", uptime_s=round(time.monotonic() - hub.started_mono, 1))

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.hub = hub

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        await hub.handle(ws)

    @app.get("/health")
    async def health_ep():
        return JSONResponse({**await asyncio.to_thread(hub.health_full), "usb_stt": "on" if hub.usb_stt_on else "off"})

    @app.get("/ready")
    async def ready_ep():
        """200 khi voice đã nạp và làm nóng (kể cả 'degraded'); 503 khi chưa. bin/live-assistant chờ ở đây."""
        h = await asyncio.to_thread(hub.health_full)
        return JSONResponse({"ready": bool(h.get("ready")), "status": h.get("status"), "problems": h.get("problems", [])},
                            status_code=200 if h.get("ready") else 503)

    token = None
    if cfg.control_token_path is not None:
        try:
            token = ensure_token(cfg.control_token_path)
        except (TokenError, OSError) as e:
            log.warning("Tắt điều khiển phím tắt: %s", e)   # lỗi không chứa token

    @app.post("/control")
    async def control_ep(request: Request):
        deny = check_request(request.headers, token, cfg.port)
        if deny is not None:
            log.warning("Từ chối /control: %s", deny[1])
            return JSONResponse({"ok": False, "error": deny[1]}, status_code=deny[0])
        raw = await request.body()
        try:
            cmd = parse_command(json.loads(raw)) if len(raw) <= 1024 else None
        except ValueError:
            cmd = None
        if cmd is None:
            return JSONResponse({"ok": False, "error": "Lệnh không hợp lệ."}, status_code=400)
        log.info("/control: %s %s", cmd[0], cmd[1] or "")
        code, body = await hub.control(*cmd)
        return JSONResponse(body, status_code=code)

    policy = csp(cfg.port)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers["Content-Security-Policy"] = policy
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    if cfg.fixtures_dir and cfg.fixtures_dir.is_dir():
        app.mount("/fixtures", StaticFiles(directory=cfg.fixtures_dir), name="fixtures")
    if cfg.web_dir and cfg.web_dir.is_dir():
        app.mount("/", StaticFiles(directory=cfg.web_dir, html=True), name="web")
    return app
