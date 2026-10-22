"""Phiên ứng dụng: giữ trạng thái qua các lần kết nối lại, nối voice ↔ brain ↔ trang.

Một `AppSession` sống tới khi hết hạn (mặc định 10 phút sau khi mất kết nối). Nó giữ:
- `controls` (nhìn / nghe), khung hình mới nhất (chỉ trong RAM), bộ đếm lượt;
- một phiên voice và một phiên brain, tạo qua factory để thay được bằng bản giả.
Mọi thứ gửi xuống trang đi qua `send()` / `_send_audio()`, chuyển tới kết nối hiện tại hoặc bỏ nếu đang mất kết nối.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Protocol

from . import protocol as P

log = logging.getLogger("la.app")


# ---------- Cổng nối voice và brain ----------

@dataclass
class VoiceHooks:
    """Những gì tầng /ws đưa cho module voice (khớp chữ ký VoiceSession trong voice.md, thêm `next_turn`)."""
    emit: Callable[[Any], Awaitable[None]]            # VoiceEvent → tầng /ws → brain
    send_audio: Callable[[Any], Awaitable[None]]      # AudioOut (turn, seg, rate, pcm) → TTS_OUT
    send_control: Callable[[dict], Awaitable[None]]   # JSON → trang
    next_turn: Callable[[], int]                      # cấp số lượt dùng chung với brain


class VoiceLike(Protocol):
    async def feed_mic(self, pcm16: bytes) -> None: ...
    def set_listening(self, on: bool) -> None: ...
    def set_stt_prompt(self, prompt: str | None) -> None: ...
    def speak(self, turn_id: int) -> Any: ...
    async def on_client(self, msg: dict) -> None: ...
    async def close(self) -> None: ...


class BrainLike(Protocol):
    def welcome_info(self) -> dict: ...                # {"profile": {...}, "profiles": [...]}
    def resume_messages(self) -> list[dict]: ...       # gửi sau welcome khi resumed: history, cost
    async def on_voice_event(self, ev: Any) -> None: ...
    async def on_client(self, msg: dict) -> None: ...  # text_in, profile_set, interrupt, session_stop, session_start
    async def on_disconnect(self) -> None: ...         # huỷ lượt đang chạy
    async def close(self) -> None: ...


VoiceFactory = Callable[[VoiceHooks], VoiceLike]
BrainFactory = Callable[["AppSession", VoiceLike], BrainLike]


def event_type(ev: Any) -> str:
    """VoiceEvent có thể là dict hoặc object có thuộc tính `type`."""
    return ev.get("type", "") if isinstance(ev, dict) else getattr(ev, "type", "")


# ---------- Khung hình ----------

@dataclass(frozen=True)
class Frame:
    jpeg: bytes
    width: int
    height: int
    t_ms: float
    reason: int
    req_id: int
    received_mono: float


# ---------- Kết nối ----------

class Conn:
    """Một kết nối WebSocket. Mọi lần gửi đi qua một hàng đợi và một task ghi duy nhất để giữ thứ tự."""

    def __init__(self, ws):
        self.ws = ws
        self.q: asyncio.Queue = asyncio.Queue()
        self.tts_seq = 0
        self.closed = False
        self.sent_json = 0
        self.sent_bytes = 0
        self.writer = asyncio.create_task(self._write())

    def send_json(self, msg: dict) -> None:
        if not self.closed:
            self.q.put_nowait(json.dumps(msg, ensure_ascii=False))

    def send_tts(self, turn: int, seg: int, rate: int, pcm: bytes) -> None:
        if self.closed:
            return
        pkt = P.encode_tts(self.tts_seq, turn, seg, rate, pcm)
        self.tts_seq = (self.tts_seq + 1) & 0xFFFFFFFF
        self.q.put_nowait(pkt)

    async def _write(self) -> None:
        try:
            while True:
                item = await self.q.get()
                if item is None:
                    return
                if isinstance(item, str):
                    await self.ws.send_text(item)
                    self.sent_json += 1
                else:
                    await self.ws.send_bytes(item)
                    self.sent_bytes += len(item)
        except Exception as e:  # kết nối đã đứt
            log.info("ngừng ghi: %s", type(e).__name__)
        finally:
            self.closed = True

    async def close(self, code: int, reason: str = "") -> None:
        if self.closed:
            return
        self.closed = True
        self.q.put_nowait(None)
        try:
            await asyncio.wait_for(self.writer, 1.0)
        except (asyncio.TimeoutError, Exception):
            self.writer.cancel()
        try:
            await self.ws.close(code=code, reason=reason)
        except Exception:
            pass

    async def finish(self) -> None:
        self.closed = True
        self.q.put_nowait(None)
        try:
            await asyncio.wait_for(self.writer, 1.0)
        except (asyncio.TimeoutError, Exception):
            self.writer.cancel()


# ---------- Phiên ----------

@dataclass
class SessionStats:
    audio_packets: int = 0
    audio_dropped_paused: int = 0
    dropped_stopped: int = 0
    frames: int = 0
    frames_dropped_vision: int = 0
    dropped_while_detached: int = 0


class AppSession:
    def __init__(self, session_id: str, voice_factory: VoiceFactory, brain_factory: BrainFactory):
        self.id = session_id
        self.controls = {"vision": "off", "listen": "on"}
        self.active = True               # False khi đã dừng phiên (L-10, session_stop)
        self.sharing: dict | None = None
        self.conn: Conn | None = None
        self.detached_mono: float | None = None
        self.stats = SessionStats()
        self._frame: Frame | None = None
        self._turn = 0
        self._req = 0
        self._pending: dict[int, asyncio.Future] = {}
        self._tasks: set[asyncio.Task] = set()
        self.voice = voice_factory(VoiceHooks(
            emit=self._on_voice_event, send_audio=self._send_audio,
            send_control=self.send, next_turn=self.next_turn))
        self.brain = brain_factory(self, self.voice)

    # --- dùng chung cho voice/brain ---
    def next_turn(self) -> int:
        self._turn = (self._turn + 1) & 0xFFFFFFFF
        return self._turn

    async def send(self, msg: dict) -> None:
        if self.conn is not None:
            self.conn.send_json(msg)
        else:
            self.stats.dropped_while_detached += 1

    async def _send_audio(self, a: Any) -> None:
        if self.conn is None:
            self.stats.dropped_while_detached += 1
            return
        turn = getattr(a, "turn", None)
        if turn is None:
            turn = getattr(a, "turn_id")
        self.conn.send_tts(turn, a.seg, a.rate, a.pcm)

    def latest_frame(self) -> Frame | None:
        return self._frame

    async def request_frame(self, reason: str = "user_spoke", timeout: float = 1.0) -> Frame | None:
        """Gửi frame_request và chờ khung trả lời. Không có khung (tạm dừng, chưa chia sẻ, quá hạn) thì trả None."""
        if not self.active or self.controls["vision"] != "on" or self.conn is None:
            return None
        self._req = (self._req % 0xFFFFFFFF) + 1
        rid = self._req
        fut = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut
        await self.send({"type": "frame_request", "id": rid, "reason": reason})
        try:
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            return None
        finally:
            self._pending.pop(rid, None)

    def request_frame_nowait(self, reason: str = "user_spoke") -> None:
        t = asyncio.create_task(self.request_frame(reason, timeout=3.0))
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)

    async def set_controls(self, vision: str | None = None, listen: str | None = None, by: str = "server") -> None:
        if vision is not None and vision not in P.VISION_STATES:
            raise ValueError(f"vision={vision!r}")
        if listen is not None and listen not in P.LISTEN_STATES:
            raise ValueError(f"listen={listen!r}")
        if listen is not None and listen != self.controls["listen"]:
            self.controls["listen"] = listen
            if self.active:
                self.voice.set_listening(listen == "on")
        if vision is not None:
            self.controls["vision"] = vision
            if vision != "on":
                self._drop_frames()
        await self.send({"type": "controls", **self.controls, "by": by})

    async def stop_session(self, by: str = "server") -> None:
        """Dừng phiên (L-10): dừng nghe, nhìn, phát; chặn gọi mới. Chỉ session_start mới bật lại."""
        self.active = False
        self.voice.set_listening(False)
        self._drop_frames()
        await self.brain.on_client({"type": "session_stop", "by": by})
        await self.send({"type": "session_stop", "by": by})
        await self.send({"type": "state", "state": "stopped", "turn": None, "t_ms": P.now_ms()})

    async def start_session(self, msg: dict, by: str = "button") -> None:
        self.active = True
        self._apply_page_state(msg)
        await self.brain.on_client({"type": "session_start", "by": by})
        await self.send({"type": "session_start", "by": by})
        await self.send({"type": "controls", **self.controls, "by": by})
        await self.send({"type": "state", "state": "idle", "turn": None, "t_ms": P.now_ms()})

    def _apply_page_state(self, msg: dict) -> None:
        """Lấy controls/sharing từ hello hoặc session_start; trang biết thật thiết bị đang ra sao."""
        sharing = msg.get("sharing") if isinstance(msg.get("sharing"), dict) else None
        self.sharing = sharing
        c = msg.get("controls") if isinstance(msg.get("controls"), dict) else {}
        vision = c.get("vision") if c.get("vision") in P.VISION_STATES else "off"
        if not (sharing and sharing.get("active")):
            vision = "off"
        listen = c.get("listen") if c.get("listen") in P.LISTEN_STATES else "on"
        self.controls = {"vision": vision, "listen": listen}
        if vision != "on":
            self._drop_frames()
        self.voice.set_listening(self.active and listen == "on")

    # --- vòng đời kết nối ---
    async def attach(self, conn: Conn, hello: dict) -> None:
        self.conn = conn
        self.detached_mono = None
        self.active = hello.get("session", "active") != "stopped"
        self._apply_page_state(hello)

    async def detach(self, conn: Conn) -> None:
        if self.conn is not conn:
            return
        self.conn = None
        self.detached_mono = time.monotonic()
        self._drop_frames()
        self.voice.set_listening(False)
        await self.brain.on_disconnect()

    async def close(self) -> None:
        for t in list(self._tasks):
            t.cancel()
        self._drop_frames()
        await self.brain.close()
        await self.voice.close()

    # --- dữ liệu từ trang ---
    async def on_audio(self, a: P.AudioIn) -> None:
        if not self.active:
            self.stats.dropped_stopped += 1
            return
        if self.controls["listen"] != "on":
            self.stats.audio_dropped_paused += 1
            return
        self.stats.audio_packets += 1
        await self.voice.feed_mic(a.pcm)

    def on_frame(self, f: P.FrameIn) -> None:
        if not self.active:
            self.stats.dropped_stopped += 1
            return
        if self.controls["vision"] != "on":
            self.stats.frames_dropped_vision += 1
            return
        self.stats.frames += 1
        self._frame = Frame(f.jpeg, f.width, f.height, f.t_ms, f.reason, f.req_id, time.monotonic())
        fut = self._pending.get(f.req_id) if f.req_id else None
        if fut and not fut.done():
            fut.set_result(self._frame)

    def on_frame_unavailable(self, rid: Any) -> None:
        fut = self._pending.get(rid) if isinstance(rid, int) else None
        if fut and not fut.done():
            fut.set_result(None)

    # --- nội bộ ---
    def _drop_frames(self) -> None:
        self._frame = None
        for fut in self._pending.values():
            if not fut.done():
                fut.set_result(None)

    async def _on_voice_event(self, ev: Any) -> None:
        # L-03: voice chỉ phát sự kiện; tầng /ws xin khung mới lúc người dùng bắt đầu nói.
        if not self.active:
            return
        if event_type(ev) == "user.speech_start":
            self.request_frame_nowait("user_spoke")
        await self.brain.on_voice_event(ev)
