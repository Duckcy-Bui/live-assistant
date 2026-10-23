"""Phiên ứng dụng: giữ trạng thái qua các lần kết nối lại, nối voice ↔ brain ↔ trang.

Một `AppSession` sống tới khi hết hạn (mặc định 10 phút sau khi mất kết nối). Nó giữ:
- `controls` (nhìn / nghe), khung mới nhất (chỉ trong RAM), bộ đếm lượt, đồng hồ quy đổi trang → máy chủ;
- một phiên voice và một phiên brain, tạo qua factory để thay được bằng bản giả.
Mọi thứ gửi xuống trang đi qua `send()` / `_send_audio()`, chuyển tới kết nối hiện tại hoặc bỏ nếu đang mất kết nối.
Giao diện với voice/brain: docs/contracts/websocket.md mục 11.
"""
from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import time
from collections import OrderedDict, deque
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Protocol

from . import protocol as P
from .card_mark import CardMarks
from .health_log import HealthLog
from .turn_log import LOGGED_TYPES as TURN_LOG_TYPES, TurnLog

log = logging.getLogger("la.app")
SILENT_METHODS = ("onended", "not_playing", "timeout")   # T5.48, web/player.js
MIC_LEVEL_EXPECTED = 0.5        # L-20: mức thu micro 50%
MIC_LEVEL_TOLERANCE = 0.02      # như voice mic_level (la-voice 37e1da4): |volume − 0,5| ≤ 0,02 là đúng mức


def mic_level_msg(r: Any) -> dict | None:
    """T5.49: tin `mic_level` cho trang từ kết quả hook voice `capture_level()` ({volume, muted, target, …}).
    `ok` tự tính lại theo cùng ngưỡng với voice. Số này là của nguồn thu MẶC ĐỊNH (wpctl @DEFAULT_AUDIO_SOURCE@).
    Không đọc được (None, sai kiểu, số lạ) thì None: trang không nhắc gì."""
    if not isinstance(r, dict):
        return None
    v = r.get("volume")
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or not 0 <= v <= 10:
        return None
    muted = r.get("muted") if isinstance(r.get("muted"), bool) else None
    vol = round(float(v), 2)
    return {"type": "mic_level", "volume": vol, "muted": muted, "expected": MIC_LEVEL_EXPECTED,
            "ok": abs(float(v) - MIC_LEVEL_EXPECTED) <= MIC_LEVEL_TOLERANCE + 1e-9 and muted is not True}


# ---------- Cổng nối voice và brain ----------

@dataclass
class VoiceHooks:
    """Những gì tầng /ws đưa cho module voice (khớp chữ ký VoiceSession trong voice.md, thêm `next_turn`)."""
    emit: Callable[[Any], Awaitable[None]]            # VoiceEvent → tầng /ws → brain
    send_audio: Callable[[Any], Awaitable[None]]      # AudioOut (turn, seg, rate, pcm) → TTS_OUT
    send_control: Callable[[dict], Awaitable[None]]   # JSON → trang
    next_turn: Callable[[], int]                      # cấp số lượt dùng chung với brain


class VoiceLike(Protocol):
    async def feed_mic(self, pcm16: bytes, t_ms: float | None = None) -> None: ...
    def set_listening(self, on: bool) -> None: ...
    def set_stt_prompt(self, prompt: str | None) -> Any: ...
    def speak(self, turn_id: int) -> Any: ...
    async def on_client(self, msg: dict) -> None: ...
    async def close(self) -> None: ...


class BrainLike(Protocol):
    def welcome_info(self) -> dict: ...                # {"profile": {...}, "profiles": [...]}
    def resume_messages(self) -> list[dict]: ...       # gửi sau welcome khi resumed: history, cost
    async def on_voice_event(self, ev: Any) -> None: ...
    async def on_client(self, msg: dict) -> None: ...  # text_in, profile_set, interrupt, session_stop/start, controls
    async def on_disconnect(self) -> None: ...         # huỷ lượt đang chạy
    async def close(self) -> None: ...


VoiceFactory = Callable[[VoiceHooks], VoiceLike]
BrainFactory = Callable[["AppSession", VoiceLike], BrainLike]


# ui-copy mục 16 / T5.25: chỉ nêu engine đã xác nhận; câu Piper chỉ khi engine=piper.
TEN_GIONG_DU_PHONG = {"openai": "OpenAI", "gemini": "Gemini"}


def cau_tts_fallback(engine: Any) -> str:
    if engine == "piper":
        return "Đang dùng giọng Piper trong máy. Chất giọng có thể khác."
    ten = TEN_GIONG_DU_PHONG.get(engine)
    return f"Đang dùng giọng đọc dự phòng {ten}. Chất giọng có thể khác." if ten else \
        "Đang dùng giọng đọc dự phòng. Chất giọng có thể khác."


def event_type(ev: Any) -> str:
    """VoiceEvent có thể là dict hoặc object có thuộc tính `type`."""
    return ev.get("type", "") if isinstance(ev, dict) else getattr(ev, "type", "")


# ---------- Đồng hồ (L-14) ----------

class ClockSync:
    """offset = đồng hồ máy chủ − đồng hồ trang (ms), theo mẫu có rtt nhỏ nhất trong 20 mẫu gần nhất."""

    def __init__(self, keep: int = 20):
        self.samples: deque[tuple[float, float]] = deque(maxlen=keep)   # (rtt_ms, offset_ms)
        self.offset_ms = 0.0
        self.rtt_ms: float | None = None

    def add(self, clock: Any) -> bool:
        if not isinstance(clock, dict):
            return False
        off, rtt = clock.get("offset_ms"), clock.get("rtt_ms")
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in (off, rtt)) or not 0 <= rtt < 5000:
            return False
        self.samples.append((float(rtt), float(off)))
        self.rtt_ms, self.offset_ms = min(self.samples)
        return True

    def to_server(self, t_page: Any) -> float | None:
        if not isinstance(t_page, (int, float)) or not math.isfinite(t_page):
            return None
        return float(t_page) + self.offset_ms


# ---------- Khung hình ----------

@dataclass
class Frame:
    jpeg: bytes
    width: int
    height: int
    seq: int
    reason: int
    req_id: int
    captured_ms: float | None      # lúc trang vẽ khung, đã quy về đồng hồ máy chủ
    received_mono: float
    last_confirmed_mono: float     # lần cuối biết khung còn đúng: lúc nhận, hoặc lúc frame_unchanged hợp lệ
    epoch: int                     # "kỷ nguyên nhìn"; tăng mỗi lần khung bị xoá
    observe: dict | None = None    # T5.6: số liệu tự quan sát của lần trả lời frame_request gần nhất, chỉ khi khớp


OBS_KEYS = ("source_epoch", "baseline_id", "revision")
OBS_META = OBS_KEYS + ("change_bp", "tile_max_bp", "stable_ms", "visual_idle_ms", "visible", "frame_seq")
# T5.86 (brain.md mục 8): mức đổi so với neo (ảnh đã đưa vào LLM của bộ ba hiện tại). Sai dạng → cả ba None.
OBS_CANDIDATE = ("candidate_ref", "candidate_change_bp", "candidate_tile_max_bp")
CANDIDATE_REF_KEYS = ("seq", "source_epoch", "baseline_id", "revision")


_ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
# T5.93 "Nghe thử": câu mẫu cố định (ui-copy mục 26, la-po 4070074). App luôn đọc câu này, bỏ qua `text` trang gửi, để
# kênh nghe thử không thành đường đọc chữ tuỳ ý.
TTS_PREVIEW_TEXT = "Xin chào. Đây là giọng đọc bạn đang nghe thử."
PROFILE_IDS = ("code", "nestwidget", "viet-tai-lieu", "chung")
# brain.md mục 10 / websocket.md 4.15 v2: một cổng memory_request; tầng /ws chỉ kiểm phong bì.
MEMORY_OPS = ("list", "get", "set_enabled", "draft_new", "summarize", "save", "discard", "delete_preview",
              "delete", "recall")


def _memory_envelope_invalid(msg: dict) -> str | None:
    """Lý do phong bì sai, hoặc None. Nội dung chi tiết do brain kiểm."""
    if msg.get("op") not in MEMORY_OPS:
        return "op không hợp lệ"
    if msg.get("profile_id") not in PROFILE_IDS:
        return "profile_id không hợp lệ"
    return None


def _so_nguyen(x, lo: int = 0, hi: int | None = None) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= lo and (hi is None or x <= hi)


def _obs_candidate(msg: dict) -> dict:
    """T5.86: candidate_ref đúng bốn khoá số nguyên không âm (không nhận bool); hai bp số nguyên 0..10000. Thiếu hoặc
    sai dạng bất kỳ → cả ba None (giữ các metadata còn lại)."""
    ref, ch, tile = msg.get("candidate_ref"), msg.get("candidate_change_bp"), msg.get("candidate_tile_max_bp")
    ok = (isinstance(ref, dict) and set(ref) == set(CANDIDATE_REF_KEYS) and all(_so_nguyen(ref[k]) for k in ref)
          and _so_nguyen(ch, 0, 10000) and _so_nguyen(tile, 0, 10000))
    if not ok:
        return dict.fromkeys(OBS_CANDIDATE)
    return {"candidate_ref": {k: ref[k] for k in CANDIDATE_REF_KEYS}, "candidate_change_bp": ch,
            "candidate_tile_max_bp": tile}


def _obs_meta(msg: dict) -> dict | None:
    """Lấy metadata quan sát hợp lệ (websocket.md 4.14); thiếu bộ ba thì None."""
    if not all(isinstance(msg.get(k), int) and not isinstance(msg.get(k), bool) for k in OBS_KEYS):
        return None
    return {**{k: msg.get(k) for k in OBS_META}, **_obs_candidate(msg)}


# ---------- Kết nối ----------

class Conn:
    """Một kết nối WebSocket. Mọi lần gửi đi qua một hàng đợi và một task ghi duy nhất để giữ thứ tự."""

    def __init__(self, ws, on_tts_sent: Callable[[int, float], None] | None = None):
        self.ws = ws
        self.q: asyncio.Queue = asyncio.Queue()
        self.tts_seq = 0
        self.closed = False
        self.sent_json = 0
        self.sent_bytes = 0
        self.on_tts_sent = on_tts_sent
        self.welcomed = False      # Hub chỉ đẩy tin trạng thái (keep_awake) sau welcome
        self.close_reason: str | None = None   # T5.56: idle, replaced, shutdown, client, …
        self.close_code: int | None = None
        self.writer = asyncio.create_task(self._write())

    def send_json(self, msg: dict) -> None:
        if not self.closed:
            self.q.put_nowait(json.dumps(msg, ensure_ascii=False))

    def send_tts(self, turn: int, seg: int, rate: int, pcm: bytes) -> None:
        if self.closed:
            return
        pkt = P.encode_tts(self.tts_seq, turn, seg, rate, pcm)
        self.tts_seq = (self.tts_seq + 1) & 0xFFFFFFFF
        self.q.put_nowait((pkt, turn))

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
                    pkt, turn = item
                    # T4.87: lấy mốc TRƯỚC khi giao byte cho socket. Lấy sau `await` thì client (cùng máy) có thể
                    # nhận gói và báo tts_state start trước khi task này chạy tiếp → playback_start < tts_first_byte.
                    t_ms = P.now_ms()
                    await self.ws.send_bytes(pkt)
                    self.sent_bytes += len(pkt)
                    if self.on_tts_sent:
                        self.on_tts_sent(turn, t_ms)
        except Exception as e:  # kết nối đã đứt
            log.info("ngừng ghi: %s", type(e).__name__)
        finally:
            self.closed = True

    async def close(self, code: int, reason: str = "") -> None:
        if self.closed:
            return
        if self.close_reason is None:   # T5.56: lý do đóng cho health log (idle, replaced, shutdown…)
            self.close_reason, self.close_code = reason or "server", code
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
    frames_unchanged_ok: int = 0
    frames_unchanged_rejected: int = 0
    dropped_while_detached: int = 0


class AppSession:
    MAX_TURNS_KEPT = 64

    def __init__(self, session_id: str, voice_factory: VoiceFactory, brain_factory: BrainFactory,
                 half_duplex_default: bool = False):
        self.id = session_id
        # T5.2: loa → half-duplex theo cấu hình (L-09); trang báo đang dùng tai nghe → full-duplex.
        self.half_duplex_default = half_duplex_default
        self.headphones = False
        self.controls = {"vision": "off", "listen": "on"}
        self.active = True               # False khi đã dừng phiên (L-10, session_stop)
        self.sharing: dict | None = None
        self.conn: Conn | None = None
        self.detached_mono: float | None = None
        self.stats = SessionStats()
        self.clock = ClockSync()
        self._frame: Frame | None = None
        self._epoch = 0
        self._turn = 0
        self._req = 0
        self._pending: dict[int, asyncio.Future] = {}
        self._req_obs: dict[int, dict] = {}     # id frame_request → bộ ba brain yêu cầu (có thể rỗng)
        self._req_reason: dict[int, str] = {}   # id frame_request → reason
        self._req_turn: dict[int, int] = {}     # T5.76: id frame_request → lượt (tham số turn, không có thì lượt mới nhất)
        self._turn_req: OrderedDict[int, int] = OrderedDict()   # lượt → id frame_request user_spoke gần nhất
        # T5.76: các lần trang trả lời frame_request lý do user_spoke: khung mới (FRAME_IN) hay khung cũ được xác nhận
        # (frame_unchanged). Dùng để ghi frame_fresh/frame_age_ms vào log từng lượt.
        self._frame_replies: deque[dict] = deque(maxlen=50)
        self._meta_for: dict[int, dict] = {}    # id frame_request → frame_meta vừa nhận, chờ FRAME_IN
        # T5.86: một chỗ cho frame_meta {req_id: 0} đi trước FRAME_IN tự gửi; bất kỳ FRAME_IN nào cũng xoá chỗ này.
        self._meta_tu_gui: dict | None = None
        self._tasks: set[asyncio.Task] = set()
        self._utt_turn: OrderedDict[Any, int] = OrderedDict()
        self._timing: OrderedDict[int, dict] = OrderedDict()
        self.voice = voice_factory(VoiceHooks(
            emit=self._on_voice_event, send_audio=self._send_audio,
            send_control=self.send, next_turn=self.next_turn))
        self.brain = brain_factory(self, self.voice)
        self.turn_log: TurnLog | None = None   # T5.50: Hub gán khi có [app].turn_log_dir
        self.health_log: HealthLog | None = None   # T5.56: Hub gán khi có [app].health_log_dir
        self._active_since: float | None = None    # monotonic lúc phiên bật (T5.56: thời gian phiên)
        self._budget_logged: set[tuple[str, str]] = set()   # (code, ngày) đã ghi health
        self.settings_applied: dict = {}     # T5.24: khoá cài đặt → "now" | "pending" | "error" (Hub ghi)
        self.cards = CardMarks()             # T5.83: đánh dấu thẻ G2 (arm một lần, chụp lúc user.speech_start)

    # --- dùng chung cho voice/brain ---
    def next_turn(self) -> int:
        self._turn = (self._turn + 1) & 0xFFFFFFFF
        return self._turn

    async def send(self, msg: dict) -> None:
        if self.conn is not None:
            self.conn.send_json(msg)
        else:
            self.stats.dropped_while_detached += 1
        # T5.56: mức tiền ngày (notice của brain), mỗi mức một lần mỗi ngày.
        if msg.get("type") == "notice" and msg.get("code") in ("budget_80", "budget_100"):
            key = (msg["code"], time.strftime("%Y-%m-%d"))
            if key not in self._budget_logged:
                self._budget_logged.add(key)
                self.health(msg["code"])
        # T5.50: log từng lượt cho QA, sau khi đã giao tin cho trang; ghi lỗi không ném ra ngoài.
        if self.turn_log is not None and msg.get("type") in TURN_LOG_TYPES:
            last = msg.get("last")
            turn = msg.get("turn") if msg.get("type") == "assistant_done" else \
                last.get("turn") if isinstance(last, dict) else None
            tt = self.turn_timing(turn) if isinstance(turn, int) else None
            if tt is not None and msg.get("type") == "assistant_done":
                tt = {**tt, **self._frame_info(turn)}
            # T5.83: nhãn thẻ đã chụp lúc speech_start của lượt (cost muộn vẫn lấy bản chụp đó); null = UNMARKED.
            self.turn_log.write(self.id, msg, tt, self.cards.acceptance_for(turn))

    async def _send_audio(self, a: Any) -> None:
        if self.conn is None:
            self.stats.dropped_while_detached += 1
            return
        turn = getattr(a, "turn", None)
        if turn is None:
            turn = getattr(a, "turn_id")
        # T5.93 (review la-brain M1): voice hủy mẫu trong set_listening(False) mà stop_session/detach gọi (la-voice
        # 23556fb). Lớp chặn thêm ở đây: âm của lượt Nghe thử chỉ đi tới đúng kết nối đã yêu cầu, khi phiên còn chạy.
        if turn is not None and turn == getattr(self, "_preview_turn", None) and (
                not self.active or self.conn is not getattr(self, "_preview_conn", None)):
            self.stats.dropped_preview = getattr(self.stats, "dropped_preview", 0) + 1
            return
        self.conn.send_tts(turn, a.seg, a.rate, a.pcm)

    def _note_frame_reply(self, rid: int, fresh: bool, f: Frame) -> None:
        if self._req_reason.get(rid) != "user_spoke":
            return
        now_ms, now = P.now_ms(), time.monotonic()
        # Tuổi khung tính từ lúc trang chụp (captured_ms, đã quy giờ máy chủ); thiếu thì từ lúc máy chủ nhận.
        goc = f.captured_ms if isinstance(f.captured_ms, (int, float)) else now_ms - (now - f.received_mono) * 1000
        self._frame_replies.append({"at_ms": now_ms, "fresh": fresh, "turn": self._req_turn.get(rid), "rid": rid,
                                    "frame_ms": goc})

    def _frame_info(self, turn: int) -> dict:
        """T5.76 (review la-voice): khung của lượt = lần trả lời user_spoke CUỐI CÙNG được gắn với đúng lượt đó trước
        assistant_done: bản final, hoặc bản soạn được promote khi lượt chốt bằng im lặng (bản soạn sau cùng). Lần xin
        lúc speech_start của lượt sau gắn với lượt sau, nên nói chen không làm lệch lượt. frame_fresh: trang gửi khung
        mới (true) hay xác nhận khung cũ (false); frame_age_ms: lúc trả lời − lúc trang chụp khung. Không có thì null."""
        # Chỉ lần trả lời của LẦN XIN CUỐI của lượt: lần xin cuối hết giờ (brain không có ảnh) thì null, không lấy
        # khung của lần xin trước đó (vd lúc speech_start) — review la-voice.
        cuoi = self._turn_req.get(turn)
        r = next((x for x in reversed(self._frame_replies) if x["turn"] == turn and x["rid"] == cuoi), None)
        if r is None:
            return {"frame_fresh": None, "frame_age_ms": None}
        return {"frame_fresh": r["fresh"], "frame_age_ms": round(r["at_ms"] - r["frame_ms"], 1)}

    def turn_timing(self, turn: int) -> dict:
        """Mốc L-14 mà tầng /ws biết về một lượt (đồng hồ máy chủ)."""
        return dict(self._timing.get(turn, {}))

    def _mark(self, turn: Any, key: str, value: Any, first: bool = True) -> None:
        if not isinstance(turn, int):
            return
        t = self._timing.setdefault(turn, {})
        if first and key in t:
            return
        t[key] = value
        while len(self._timing) > self.MAX_TURNS_KEPT:
            self._timing.popitem(last=False)

    def _on_tts_sent(self, turn: int, t_ms: float | None = None) -> None:
        self._mark(turn, "tts_first_byte_ms", P.now_ms() if t_ms is None else t_ms)

    def latest_frame(self) -> Frame | None:
        return self._frame

    async def request_frame(self, reason: str = "user_spoke", timeout: float = 1.0, *,
                            source_epoch: int | None = None, baseline_id: int | None = None,
                            revision: int | None = None, turn: int | None = None) -> Frame | None:
        """Gửi frame_request và chờ: khung mới, hoặc khung cache được frame_unchanged xác nhận; không có thì None.
        Có bộ ba quan sát (T5.6) thì Frame.observe chỉ được gắn khi metadata trang trả khớp bộ ba đó."""
        if not self.active or self.controls["vision"] != "on" or self.conn is None:
            return None
        self._req = (self._req % 0xFFFFFFFF) + 1
        rid = self._req
        fut = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut
        want = {k: v for k, v in (("source_epoch", source_epoch), ("baseline_id", baseline_id),
                                  ("revision", revision)) if v is not None}
        self._req_obs[rid] = want
        self._req_reason[rid] = reason
        # Lượt được cấp ngay lúc user.speech_start (next_turn), nên bản soạn và bản final của lượt N xin khung khi
        # self._turn đã là N; brain có thể truyền turn rõ ràng.
        self._req_turn[rid] = turn if isinstance(turn, int) and not isinstance(turn, bool) else self._turn
        if reason == "user_spoke":
            self._turn_req[self._req_turn[rid]] = rid
            self._turn_req.move_to_end(self._req_turn[rid])
            while len(self._turn_req) > self.MAX_TURNS_KEPT:
                self._turn_req.popitem(last=False)
        await self.send({"type": "frame_request", "id": rid, "reason": reason, **want})
        try:
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            return None
        finally:
            self._pending.pop(rid, None)
            self._req_obs.pop(rid, None)
            self._req_reason.pop(rid, None)
            self._req_turn.pop(rid, None)
            self._meta_for.pop(rid, None)

    def _match_obs(self, rid: int, meta: dict | None, frame_seq: int) -> dict | None:
        if meta is None or meta.get("frame_seq") != frame_seq:
            return None
        want = self._req_obs.get(rid, {})
        if any(meta.get(k) != v for k, v in want.items()):
            return None
        return meta

    # --- tự quan sát (T5.6, websocket.md 4.14) ---
    async def set_observe(self, enabled: bool | None = None, thresholds: dict | None = None, **config) -> None:
        """Gửi observe_config. Brain gọi set_observe(**config) với enabled, available, các ngưỡng (websocket.md 4.14)."""
        cfg = {**(thresholds or {}), **config}
        if enabled is not None:
            cfg["enabled"] = enabled
        cfg["enabled"] = bool(cfg.get("enabled", False))
        await self.send({"type": "observe_config", **cfg})

    async def observe_reset(self, baseline_id: int, reason: str = "handled", *, source_epoch: int, revision: int) -> None:
        await self.send({"type": "observe_reset", "source_epoch": source_epoch, "baseline_id": baseline_id,
                         "revision": revision, "reason": reason})

    def on_frame_meta(self, msg: dict) -> None:
        rid = msg.get("req_id")
        if rid == 0 and not isinstance(rid, bool):
            self._meta_tu_gui = _obs_meta(msg)        # meta sai dạng cũng thay chỗ cũ: không dùng lại meta cũ
            return
        if isinstance(rid, int) and rid in self._pending:
            meta = _obs_meta(msg)
            if meta is not None:
                self._meta_for[rid] = meta

    async def on_observe(self, msg: dict) -> bool:
        """observe_set / observe_candidate / observe_invalidate → brain (t_ms quy về giờ máy chủ). False nếu sai dạng."""
        t = msg.get("type")
        if t == "observe_set":
            if not isinstance(msg.get("enabled"), bool):
                return False
            out = {"type": t, "enabled": msg["enabled"], "by": "page"}
        else:
            meta = _obs_meta(msg)
            if meta is None:
                return False
            out = {"type": t, **meta}
            if t == "observe_candidate":
                out["tiles_changed"] = msg.get("tiles_changed")
            else:
                out["reason"] = msg.get("reason") if msg.get("reason") in ("changed", "hidden", "source") else "changed"
            out["t_ms"] = self.clock.to_server(msg.get("t_ms"))
            if not self.active and t == "observe_candidate":
                return True   # phiên đã dừng: bỏ ứng viên
        await self.brain.on_client(out)
        return True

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
        await self._controls_changed(by)
        await self.send({"type": "controls", **self.controls, "by": by})

    on_active_change: Callable[[], Awaitable[None]] | None = None   # Hub đặt: cập nhật chặn ngủ (L-34)

    def health(self, event: str, **fields) -> None:
        """T5.56: một sự kiện sức khoẻ của phiên này (không có chữ hội thoại)."""
        if self.health_log is not None:
            self.health_log.event(event, session_id=self.id, **fields)

    def active_seconds(self) -> float | None:
        return round(time.monotonic() - self._active_since, 1) if self._active_since is not None else None

    def mark_active(self, by: str) -> None:
        """Phiên chuyển sang bật (session_start hoặc hello của trang đang chạy phiên): ghi session_start."""
        if self._active_since is None:
            self._active_since = time.monotonic()
            self.health("session_start", by=by)
            # T1.1 (la-voice, lead 22:15): mốc phiên thật + session_id trong trace đo của voice (nếu voice có hook)
            fn = getattr(self.voice, "trace_session_start", None)
            if callable(fn):
                try:
                    fn(self.id, by)
                except Exception as e:  # trace chỉ để đo: lỗi không ảnh hưởng phiên
                    log.warning("trace_session_start lỗi: %s", type(e).__name__)

    async def stop_session(self, by: str = "server") -> None:
        """Dừng phiên (L-10): dừng nghe, nhìn, phát; chặn gọi mới. Chỉ session_start mới bật lại."""
        self._meta_tu_gui = None
        if self._active_since is not None:
            self.health("session_stop", by=by, active_s=self.active_seconds())
            self._active_since = None
        self.active = False
        self.cards.disarm()              # T5.83: phiên sau phải xác nhận thẻ lại
        if self.on_active_change:
            await self.on_active_change()
        self.voice.set_listening(False)
        self._drop_frames()
        await self.brain.on_client({"type": "session_stop", "by": by})
        await self.send({"type": "session_stop", "by": by})
        await self.send({"type": "state", "state": "stopped", "turn": None, "t_ms": P.now_ms()})

    async def start_session(self, msg: dict, by: str = "button") -> None:
        self.active = True
        self.cards.disarm()              # T5.83: phiên mới không mang marker của trước đó
        self.mark_active(by)
        await self._apply_page_state(msg, by)
        await self.brain.on_client({"type": "session_start", "by": by})
        await self.send({"type": "session_start", "by": by})
        await self.send({"type": "controls", **self.controls, "by": by})
        await self.send({"type": "state", "state": "idle", "turn": None, "t_ms": P.now_ms()})
        t = asyncio.create_task(self._send_mic_level())
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)

    async def _send_mic_level(self) -> None:
        """T5.49: lúc Bắt đầu phiên, đọc mức thu micro qua hook tuỳ chọn của voice (wpctl, chỉ đọc) ở luồng riêng
        rồi báo trang. Voice không có hook, đọc lỗi hoặc phiên đã dừng thì không gửi. Không bao giờ đổi mức thu."""
        fn = getattr(self.voice, "capture_level", None)
        if not callable(fn):
            return
        try:
            r = await asyncio.to_thread(fn)
        except Exception as e:  # voice lỗi thì coi như không đọc được
            log.warning("capture_level lỗi: %s", type(e).__name__)
            return
        m = mic_level_msg(r)
        if m is not None and self.active:
            await self.send(m)

    async def _apply_page_state(self, msg: dict, by: str) -> None:
        """Lấy controls/sharing từ hello hoặc session_start; trang biết thật thiết bị đang ra sao."""
        sharing = msg.get("sharing") if isinstance(msg.get("sharing"), dict) else None
        self.sharing = sharing
        c = msg.get("controls") if isinstance(msg.get("controls"), dict) else {}
        vision = c.get("vision") if c.get("vision") in P.VISION_STATES else "off"
        if not (sharing and sharing.get("active")):
            vision = "off"
        listen = c.get("listen") if c.get("listen") in P.LISTEN_STATES else "on"
        old = dict(self.controls)
        self.controls = {"vision": vision, "listen": listen}
        if vision != "on":
            self._drop_frames()
        self.voice.set_listening(self.active and listen == "on")
        if self.controls != old:
            await self._controls_changed(by)

    async def _controls_changed(self, by: str) -> None:
        # Brain cần biết để huỷ attempt đang mang ảnh khi tạm dừng nhìn (xoá khung trong ctx là chưa đủ).
        await self.brain.on_client({"type": "controls", **self.controls, "by": by})

    @property
    def half_duplex(self) -> bool:
        return self.half_duplex_default and not self.headphones

    def features(self) -> dict:
        return {"barge_in": not self.half_duplex}

    def _apply_audio_device(self, dev: Any) -> bool:
        """Trả True nếu chế độ đổi. Cấu hình full-duplex (đo GĐ3) thì tai nghe hay loa đều full-duplex."""
        if not isinstance(dev, dict) or not isinstance(dev.get("headphones"), bool):
            return False
        before = self.half_duplex
        self.headphones = dev["headphones"]
        set_hd = getattr(self.voice, "set_half_duplex", None)
        if set_hd is not None:
            set_hd(self.half_duplex)
        return before != self.half_duplex

    async def set_audio_device(self, dev: dict) -> None:
        self._apply_audio_device(dev)
        await self.send({"type": "audio_device", "headphones": self.headphones,
                         "half_duplex": self.half_duplex, **self.features()})

    # --- vòng đời kết nối ---
    async def attach(self, conn: Conn, hello: dict) -> None:
        self._meta_tu_gui = None                  # T5.86: đổi kết nối xoá meta khung tự gửi đang chờ
        conn.on_tts_sent = self._on_tts_sent
        self.conn = conn
        self.detached_mono = None
        self.cards.disarm()              # T5.83: welcome mới → xác nhận thẻ lại; nhãn đã chụp của các lượt giữ nguyên
        self.active = hello.get("session", "active") != "stopped"
        self._apply_audio_device(hello.get("audio_device") or {"headphones": False})
        await self._apply_page_state(hello, "page")

    async def detach(self, conn: Conn) -> None:
        if self.conn is not conn:
            return
        self.conn = None
        self._meta_tu_gui = None
        self.detached_mono = time.monotonic()
        self.cards.disarm()              # T5.83: mất kết nối → bỏ arm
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
    def on_ping(self, msg: dict) -> None:
        self.clock.add(msg.get("clock"))

    async def on_audio(self, a: P.AudioIn) -> None:
        if not self.active:
            self.stats.dropped_stopped += 1
            return
        if self.controls["listen"] != "on":
            self.stats.audio_dropped_paused += 1
            return
        self.stats.audio_packets += 1
        await self.voice.feed_mic(a.pcm, self.clock.to_server(a.t_ms))

    def on_frame(self, f: P.FrameIn) -> None:
        # T5.86 (brain.md mục 8, WS 4.14): MỌI FRAME_IN tiêu thụ chỗ meta đang chờ, kể cả khung bị bỏ vì phiên dừng
        # hay tạm dừng nhìn (QA P3 7b3c966): không để meta cũ gắn vào khung sau.
        meta0, self._meta_tu_gui = self._meta_tu_gui, None
        meta_req = self._meta_for.pop(f.req_id, None) if f.req_id else None
        if not self.active:
            self.stats.dropped_stopped += 1
            return
        if self.controls["vision"] != "on":
            self.stats.frames_dropped_vision += 1
            return
        self.stats.frames += 1
        now = time.monotonic()
        if f.req_id:
            obs = self._match_obs(f.req_id, meta_req, f.seq)
        else:   # T5.86: khung tự gửi chỉ nhận frame_meta req_id 0 đi ngay trước và đúng seq
            obs = meta0 if meta0 is not None and meta0.get("frame_seq") == f.seq else None
        self._frame = Frame(f.jpeg, f.width, f.height, f.seq, f.reason, f.req_id,
                            self.clock.to_server(f.t_ms), now, now, self._epoch, obs)
        fut = self._pending.get(f.req_id) if f.req_id else None
        if fut and not fut.done():
            self._note_frame_reply(f.req_id, True, self._frame)
            fut.set_result(self._frame)

    def on_frame_unchanged(self, msg: dict) -> None:
        """L-13: chỉ xác nhận lại khung cache khi id đang chờ, có khung, đúng seq và đúng epoch."""
        rid = msg.get("id")
        fut = self._pending.get(rid) if isinstance(rid, int) else None
        if fut is None or fut.done():
            self.stats.frames_unchanged_rejected += 1
            return
        f = self._frame
        ok = (f is not None and self.active and self.controls["vision"] == "on"
              and msg.get("frame_seq") == f.seq and f.epoch == self._epoch)
        if ok:
            f.last_confirmed_mono = time.monotonic()
            # Metadata quan sát đi thẳng trong frame_unchanged; không có thì không dùng lại metadata cũ.
            f.observe = self._match_obs(rid, _obs_meta(msg), f.seq)
            self.stats.frames_unchanged_ok += 1
            self._note_frame_reply(rid, False, f)
        else:
            self.stats.frames_unchanged_rejected += 1
        fut.set_result(f if ok else None)

    async def on_card_mark(self, msg: dict) -> bool:
        """T5.83 card_mark → card_mark_result. Trả False nếu request_id sai (tầng /ws báo bad_packet).
        Không chuyển cho brain: mã thẻ không vào prompt LLM."""
        kq = self.cards.handle(msg, self.active)
        if kq is None:
            return False
        await self.send({"type": "card_mark_result", "request_id": msg["request_id"], **kq})
        return True

    async def on_tts_preview(self, msg: dict) -> bool:
        """T5.93 tts_preview → voice.preview_voice → tts_preview_result (websocket.md 4.21, voice.md mục 17).
        Chỉ VieNeu trong máy, 0đ; giới hạn tần suất và kiểm phiên rảnh nằm ở voice. Không qua brain, không vào hội thoại,
        log lượt hay bảng tiền. Trả False nếu request_id sai (tầng /ws báo bad_packet)."""
        rid = msg.get("request_id")
        if not (isinstance(rid, str) and _ID_RE.fullmatch(rid)):
            return False
        voice = msg.get("voice")
        fn = getattr(self.voice, "preview_voice", None)
        if not self.active:
            kq = {"ok": False, "code": "session_stopped"}
        elif voice is not None and not isinstance(voice, str):
            kq = {"ok": False, "code": "bad_voice"}
        elif not callable(fn):
            kq = {"ok": False, "code": "unsupported"}
        else:
            try:
                kq = await fn(voice, TTS_PREVIEW_TEXT)
            except Exception as e:  # noqa: BLE001 — lỗi voice không được làm rơi kết nối
                log.warning("preview_voice lỗi: %s", type(e).__name__)
                kq = {"ok": False, "code": "error"}
        ok = isinstance(kq, dict) and kq.get("ok") is True
        code = None if ok else (kq.get("code") if isinstance(kq, dict) and isinstance(kq.get("code"), str) else "error")
        turn = kq.get("turn") if ok and isinstance(kq.get("turn"), int) else None
        if turn is not None:
            self._preview_turn, self._preview_conn = turn, self.conn   # _send_audio chỉ gửi mẫu tới kết nối này
        await self.send({"type": "tts_preview_result", "request_id": rid, "ok": ok, "code": code, "turn": turn})
        return True

    def history_with_acceptance(self, m: dict) -> dict:
        """T5.83: tin history lúc nối lại thêm `acceptance` cho từng mục (null = UNMARKED), để bản chép hội thoại
        của trang giữ nhãn đã chụp. Tin khác giữ nguyên."""
        if not isinstance(m, dict) or m.get("type") != "history" or not isinstance(m.get("items"), list):
            return m
        return {**m, "items": [{**it, "acceptance": self.cards.acceptance_for(it.get("turn"))}
                               if isinstance(it, dict) else it for it in m["items"]]}

    async def on_memory(self, msg: dict) -> bool:
        """memory_request (websocket.md 4.15 v2): kiểm phong bì rồi chuyển nguyên cho brain, kể cả sau Dừng phiên.
        Trả False nếu không có request_id hợp lệ (tầng /ws báo bad_packet)."""
        rid = msg.get("request_id")
        if not (isinstance(rid, str) and _ID_RE.fullmatch(rid)):
            return False
        loi = _memory_envelope_invalid(msg)
        if loi:
            await self.send({"type": "memory_result", "request_id": rid, "op": msg.get("op") if isinstance(msg.get("op"), str) else None,
                             "profile_id": msg.get("profile_id") if msg.get("profile_id") in PROFILE_IDS else None,
                             "ok": False, "code": "invalid", "message": loi})
            return True
        await self.brain.on_client(dict(msg))
        return True

    async def on_turn_commit(self, msg: dict) -> None:
        """L-17: người dùng bấm gửi ngay. Voice chốt lượt đang chờ; turn_final_ms là lúc máy chủ nhận."""
        if not self.active:
            return
        by = msg.get("by") if msg.get("by") in ("key", "button") else "key"
        await self.voice.on_client({"type": "turn_commit", "by": by, "t_ms": P.now_ms(), "t_ms_page": msg.get("t_ms")})

    def on_frame_unavailable(self, rid: Any) -> None:
        fut = self._pending.get(rid) if isinstance(rid, int) else None
        if fut and not fut.done():
            fut.set_result(None)

    async def on_tts_state(self, msg: dict) -> None:
        """Quy t_ms của trang về đồng hồ máy chủ, ghi mốc L-14, rồi chuyển cho voice."""
        out = dict(msg)
        t_server = self.clock.to_server(msg.get("t_ms"))
        out["t_ms_page"] = msg.get("t_ms")
        out["t_ms"] = t_server
        out["clock_offset_ms"] = self.clock.offset_ms
        turn, st = msg.get("turn"), msg.get("state")
        if st == "start" and msg.get("seg") == 0:
            self._mark(turn, "playback_start_ms", t_server)
            self._mark(turn, "output_latency_ms", msg.get("output_latency_ms"))
        elif st == "stopped":
            self._mark(turn, "client_stopped_ms", t_server)
        await self.voice.on_client(out)
        # L-25: brain dùng tts_state start (giờ máy chủ) để biết lượt đã thật sự phát tiếng.
        await self.brain.on_client(out)

    async def on_tts_stop_timing(self, msg: dict) -> bool:
        """T5.48: mốc trang khi đo nói chen (`?do_noi_chen=1`). *_t_ms quy về đồng hồ máy chủ, *_perf_ms giữ đồng hồ
        trang. Ghi mốc lượt (lấy cái đầu tiên), log kèm offset/rtt để QA ghép, rồi chuyển cho voice (T5.42).
        silent_* là mốc onended (đồ thị audio), audible_silent_* là ƯỚC TÍNH theo outputLatency. False: sai định dạng."""
        turn = msg.get("turn")
        if not isinstance(turn, int) or isinstance(turn, bool) or msg.get("silent_method") not in SILENT_METHODS:
            return False
        def so(k: str) -> float | None:
            v = msg.get(k)
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None
        seg = msg.get("seg") if isinstance(msg.get("seg"), int) and not isinstance(msg.get("seg"), bool) else None
        out = {"type": "tts_stop_timing", "turn": turn, "seg": seg,
               "reason": msg.get("reason") if isinstance(msg.get("reason"), str) else None,
               "rx_ms": self.clock.to_server(so("rx_t_ms")),
               "stopped_sent_ms": self.clock.to_server(so("stopped_sent_t_ms")),
               "silent_ms": self.clock.to_server(so("silent_t_ms")),
               "audible_silent_ms": self.clock.to_server(so("audible_silent_t_ms")),
               "silent_method": msg["silent_method"], "output_latency_ms": so("output_latency_ms"),
               "playing_nodes_at_stop": so("playing_nodes_at_stop"),
               "clock_offset_ms": self.clock.offset_ms, "clock_rtt_ms": self.clock.rtt_ms}
        for k_mark, k in (("client_stop_rx_ms", "rx_ms"), ("client_silent_ms", "silent_ms"),
                          ("client_audible_silent_ms", "audible_silent_ms")):
            if out[k] is not None:
                self._mark(turn, k_mark, out[k])
        log.info("tts_stop_timing %s", json.dumps({
            "session_id": self.id, **out, "server_t_ms": so("server_t_ms"), "rx_perf_ms": so("rx_perf_ms"),
            "stopped_sent_perf_ms": so("stopped_sent_perf_ms"), "silent_perf_ms": so("silent_perf_ms"),
            "base_latency_ms": so("base_latency_ms"), "ac_stop_s": so("ac_stop_s")}, ensure_ascii=False))
        await self.voice.on_client(out)
        return True

    # --- nội bộ ---
    def _drop_frames(self) -> None:
        if self._frame is not None:
            self._epoch += 1
        self._frame = None
        for fut in self._pending.values():
            if not fut.done():
                fut.set_result(None)

    async def _on_voice_event(self, ev: Any) -> None:
        # Voice (bridge) tự gửi user_text và turn_pending xuống trang; tầng /ws chỉ xin khung và ghi mốc.
        t = event_type(ev)
        if not self.active:
            # T5.15: tiền TTS đến muộn sau Dừng phiên vẫn chuyển cho brain để upsert đúng dòng tiền (engine/event).
            # Lời nói, âm thanh và các event khác của phiên đã dừng thì bỏ.
            if t == "voice.cost":
                await self.brain.on_voice_event(ev)
            return
        if isinstance(ev, dict):
            utt = ev.get("utt_id")
            if t == "user.speech_start":
                turn = ev.get("turn") or self.next_turn()
                self._utt_turn[utt] = turn
                while len(self._utt_turn) > self.MAX_TURNS_KEPT:
                    self._utt_turn.popitem(last=False)
                # T5.83: chụp marker đang arm vào lượt rồi bỏ arm; trang cần biết để gắn nhãn vào bản chép hội thoại.
                acc = self.cards.capture(turn)
                if acc is not None:
                    await self.send({"type": "card_turn", "turn": turn, "acceptance": acc})
                # L-03: voice chỉ phát sự kiện; tầng /ws xin khung mới lúc người dùng bắt đầu nói.
                self.request_frame_nowait("user_spoke")
            if t == "voice.notice" and ev.get("code") == "provider_fallback":
                # L-12: TTS chuyển sang tầng dự phòng. Câu chữ theo docs/spec/ui-copy.md mục 5.
                local = ev.get("engine") == "piper"
                await self.send({"type": "notice", "level": "warn", "code": "tts_fallback_local" if local else "tts_fallback",
                                 "engine": ev.get("engine"), "message": cau_tts_fallback(ev.get("engine"))})
            elif t == "voice.error" and ev.get("stage") == "tts":
                await self.send({"type": "notice", "level": "warn", "code": "tts_failed",
                                 "message": "Chưa phát được giọng đọc. Bạn vẫn có thể đọc câu trả lời bên dưới."})
            turn = ev.get("turn") or ev.get("turn_id") or self._utt_turn.get(utt)
            if turn is not None:
                ev = {**ev, "turn": turn}
                if t == "user.utterance":
                    self._mark(turn, "speech_end_ms", ev.get("speech_end_ms"))
                    self._mark(turn, "turn_final_ms", ev.get("turn_final_ms"))
        await self.brain.on_voice_event(ev)
