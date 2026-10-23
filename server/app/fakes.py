"""Voice và brain giả, để chạy và test tầng /ws khi chưa có module thật. Không gọi mạng, không tốn tiền.

FakeVoice theo API VoiceSession trong docs/contracts/voice.md:
- VAD theo năng lượng (RMS > -35 dBFS là có tiếng), tính theo thời gian của luồng âm thanh, không theo đồng hồ;
- "STT" trả câu cố định; TTS là sóng sin 24 kHz, gửi gói 100 ms đúng nhịp thời gian thật (chia cho `speed`).
FakeBrain trả lời bằng câu cố định, có nói chen, huỷ, lịch sử, chi phí 0đ.
"""
from __future__ import annotations

import asyncio
import json
import math
import re
import time
from array import array
from dataclasses import dataclass, field
from typing import Any

from .protocol import now_ms
from .session import AppSession, VoiceHooks

TTS_RATE = 24000


@dataclass
class FakeVoiceConfig:
    speed: float = 1.0               # >1 để test chạy nhanh hơn thời gian thật (chỉ ảnh hưởng nhịp TTS)
    loud_dbfs: float = -35.0
    min_speech_ms: int = 200
    min_speech_ms_while_speaking: int = 300
    early_stt_ms: int = 450
    end_silence_ms: int = 5000      # L-17 end_of_turn_silence_ms
    min_utterance_ms: int = 300
    ms_per_char: int = 55            # độ dài giọng giả theo số ký tự
    ack_grace_s: float = 1.5         # chờ tts_state end của câu cuối thêm chừng này


@dataclass
class AudioOut:
    turn: int
    seg: int
    rate: int
    pcm: bytes


@dataclass
class SpeechResult:
    turn_id: int
    completed: bool
    spoken_text: str
    sentences_total: int
    sentences_played: int
    cost_vnd: float = 0.0
    tts_first_byte_ms: float | None = None   # tên mốc L-14


def _rms_dbfs(pcm: bytes) -> float:
    a = array("h")
    a.frombytes(pcm)
    if not a:
        return -120.0
    s = sum(x * x for x in a) / len(a)
    return 10 * math.log10(s / (32768.0 ** 2) + 1e-12)


def _sine(ms: int, hz: float = 330.0, amp: float = 0.2) -> bytes:
    n = TTS_RATE * ms // 1000
    a = array("h", (int(amp * 32767 * math.sin(2 * math.pi * hz * i / TTS_RATE)) for i in range(n)))
    return a.tobytes()


_SENT_END = re.compile(r"(.+?[.!?…])(\s+|$)", re.S)


class FakeSpeech:
    def __init__(self, voice: "FakeVoice", turn: int, prefetch: bool = False):
        self.voice = voice
        self.turn_id = turn
        # prefetch (L-17): soạn sẵn nhưng không gửi gì xuống trang cho tới khi promote()
        self._promoted = asyncio.Event()
        if not prefetch:
            self._promoted.set()
        self.timing: dict = {}
        self._buf = ""
        self._queue: asyncio.Queue = asyncio.Queue()
        self._sentences: list[str] = []
        self._played: set[int] = set()
        self._acked_end = asyncio.Event()
        self._last_seg = -1
        self._ended = False
        self._cancelled = False
        self._first_audio_ms: float | None = None
        self._result: asyncio.Future = asyncio.get_running_loop().create_future()
        self._task = asyncio.create_task(self._run())

    def feed(self, delta: str) -> None:
        self._buf += delta
        while (m := _SENT_END.match(self._buf)):
            self._push(m.group(1).strip())
            self._buf = self._buf[m.end():]

    def end(self) -> None:
        if self._buf.strip():
            self._push(self._buf.strip())
        self._buf = ""
        self._ended = True
        self._queue.put_nowait(None)

    def _push(self, s: str) -> None:
        self._sentences.append(s)
        self._queue.put_nowait(s)

    def ack(self, msg: dict) -> None:
        if msg.get("turn") != self.turn_id:
            return
        if msg.get("state") == "end" and isinstance(msg.get("seg"), int):
            self._played.add(msg["seg"])
            if msg["seg"] == self._last_seg and self._ended and self._queue.empty():
                self._acked_end.set()

    async def cancel(self, reason: str) -> None:
        if self._result.done() or self._cancelled:
            return
        self._cancelled = True
        self._task.cancel()
        await self.voice.hooks.send_control({"type": "tts_stop", "turn": self.turn_id, "reason": reason, "t_ms": now_ms()})
        self._finish(False)

    async def promote(self) -> None:
        self.timing.setdefault("promote_ms", now_ms())
        self._promoted.set()

    async def done(self) -> SpeechResult:
        return await asyncio.shield(self._result)

    def _finish(self, completed: bool) -> None:
        if self._result.done():
            return
        played = sorted(i for i in self._played if i < len(self._sentences))
        self._result.set_result(SpeechResult(
            self.turn_id, completed, " ".join(self._sentences[i] for i in played),
            len(self._sentences), len(played), 0.0, self._first_audio_ms))
        if self.voice.current is self:
            self.voice.current = None

    async def _run(self) -> None:
        cfg = self.voice.cfg
        h = self.voice.hooks
        seg = 0
        play_end = asyncio.get_running_loop().time()
        try:
            await self._promoted.wait()
            while True:
                s = await self._queue.get()
                if s is None:
                    break
                ms = min(4000, max(300, cfg.ms_per_char * len(s)))
                pcm = _sine(ms)
                if seg == 0:
                    await self.voice.set_state("speaking", self.turn_id)
                await h.send_control({"type": "tts_start", "turn": self.turn_id, "seg": seg,
                                      "rate": TTS_RATE, "format": "s16le", "text": s})
                step = TTS_RATE * 2 // 10  # 100 ms
                for i in range(0, len(pcm), step):
                    if self._first_audio_ms is None:
                        self._first_audio_ms = now_ms()
                        self.timing["tts_first_byte_ms"] = self._first_audio_ms
                    await h.send_audio(AudioOut(self.turn_id, seg, TTS_RATE, pcm[i:i + step]))
                    await asyncio.sleep(0.1 / cfg.speed)
                await h.send_control({"type": "tts_end", "turn": self.turn_id, "seg": seg, "samples": len(pcm) // 2})
                self._last_seg = seg
                play_end = asyncio.get_running_loop().time()
                seg += 1
            if seg:
                try:
                    await asyncio.wait_for(self._acked_end.wait(), cfg.ack_grace_s / cfg.speed)
                except asyncio.TimeoutError:
                    # Trang không ack (vd client test): coi như đã phát hết những gì đã gửi.
                    self._played.update(range(seg))
            self._finish(True)
            if self.voice.state == "speaking":
                await self.voice.set_state("idle", self.turn_id)
        except asyncio.CancelledError:
            self._finish(False)
            raise


class FakeVoice:
    def __init__(self, hooks: VoiceHooks, cfg: FakeVoiceConfig | None = None):
        self.hooks = hooks
        self.cfg = cfg or FakeVoiceConfig()
        self.listening = True
        self.state = "idle"
        self.current: FakeSpeech | None = None
        self.stt_prompt: str | None = None
        self._reset_vad()

    def _reset_vad(self) -> None:
        self._talking = False
        self._loud_ms = 0
        self._quiet_ms = 0
        self._utt_ms = 0
        self._early_sent = False
        self._last_loud_ms = 0.0
        self._start_ms = 0.0
        self._utt_id = getattr(self, "_utt_id", 0)
        self._turn = getattr(self, "_turn", 0)

    async def set_state(self, state: str, turn: int | None = None, preview: bool = False) -> None:
        self.state = state
        m = {"type": "state", "state": state, "turn": turn, "t_ms": now_ms()}
        if preview:
            m["preview"] = True   # T5.93 (review la-brain L1): như voice thật, state của lượt Nghe thử có cờ
        await self.hooks.send_control(m)

    # --- API VoiceSession ---
    async def feed_mic(self, pcm16: bytes, t_ms: float | None = None) -> None:
        if not self.listening:
            return
        cfg = self.cfg
        t_ms = now_ms() if t_ms is None else t_ms   # đồng hồ máy chủ (tầng /ws đã quy đổi)
        dur = len(pcm16) // 32  # ms ở 16 kHz s16
        loud = _rms_dbfs(pcm16) > cfg.loud_dbfs
        if getattr(self, "half_duplex", False) and self.state == "speaking":
            return   # half-duplex: không nghe khi đang nói (không nói chen được)
        if not self._talking:
            self._loud_ms = self._loud_ms + dur if loud else 0
            need = cfg.min_speech_ms_while_speaking if self.state in ("speaking", "thinking") else cfg.min_speech_ms
            if self._loud_ms >= need:
                await self._speech_start(t_ms)
            return
        self._utt_ms += dur
        if loud:
            if self._early_sent:
                await self.hooks.send_control({"type": "turn_pending", "turn": self._turn, "remaining_ms": None,
                                               "deadline_ms": None})
                await self.hooks.emit({"type": "user.speech_resume", "utt_id": self._utt_id, "turn": self._turn})
            self._quiet_ms = 0
            self._early_sent = False
            self._last_loud_ms = t_ms + dur
            return
        self._quiet_ms += dur
        if self._quiet_ms >= cfg.early_stt_ms and not self._early_sent:
            self._early_sent = True
            # Giống server/voice/bridge.py: voice tự gửi user_text tạm và turn_pending xuống trang.
            remaining = cfg.end_silence_ms - self._quiet_ms
            await self.hooks.send_control({"type": "user_text", "turn": self._turn, "text": self._text(), "final": False})
            await self.hooks.send_control({"type": "turn_pending", "turn": self._turn, "remaining_ms": remaining,
                                           "deadline_ms": t_ms + dur + remaining})
            await self.hooks.emit({"type": "user.transcript_preview", "utt_id": self._utt_id, "turn": self._turn,
                                   "revision": 1, "text": self._text()})
        if self._quiet_ms >= cfg.end_silence_ms:
            await self._speech_end(t_ms + dur)

    # T5.24: giống voice thật (la-voice 7a389ee): id = tên giọng của gói, có dấu.
    GIONG_GIA = ({"id": "Ngọc Huyền", "name": "Ngọc Huyền"}, {"id": "Hải Đăng", "name": "Hải Đăng"})

    def voice_catalog(self) -> list[dict]:
        return [dict(g) for g in self.GIONG_GIA]

    # T5.49: mức thu micro giả (bản thật đọc wpctl ở voice). Test đổi giá trị này; None = không đọc được.
    MUC_THU_GIA: dict | None = {"volume": 0.5, "muted": False, "target": "@DEFAULT_AUDIO_SOURCE@"}

    def capture_level(self) -> dict | None:
        return dict(self.MUC_THU_GIA) if self.MUC_THU_GIA is not None else None

    def apply_settings(self, changes: dict) -> set[str]:
        if "tts_voice" in changes:
            self.tts_voice = changes["tts_voice"]
        return {"tts_voice"} & changes.keys()

    def set_half_duplex(self, on: bool) -> None:
        self.half_duplex = on

    def set_listening(self, on: bool) -> None:
        self.listening = on
        if not on:
            self._reset_vad()
            # Như voice thật (la-voice 23556fb): dừng nghe (dừng phiên, tách kết nối, tạm dừng nghe) thì hủy Nghe thử
            task = getattr(self, "_preview_task", None)
            if task is not None and not task.done():
                asyncio.get_running_loop().create_task(self._huy_mau("user_stop"))
                self.state = "idle"

    def set_stt_prompt(self, prompt: str | None) -> int:
        self.stt_prompt = prompt
        self.epoch = getattr(self, "epoch", 0) + 1
        return self.epoch

    def set_budget(self, budget) -> None:
        self.budget = budget

    # T5.93: "Nghe thử" giả theo voice.md mục 17 (bản thật: VoiceBridge.preview_voice, chỉ VieNeu trong máy, 0đ).
    PREVIEW_MIN_INTERVAL_S = 3.0

    async def preview_voice(self, voice, text) -> dict:
        if voice is not None and voice not in {g["id"] for g in self.GIONG_GIA}:
            return {"ok": False, "code": "bad_voice"}
        if not isinstance(text, str) or not text.strip() or len(text) > 200:
            return {"ok": False, "code": "bad_text"}
        cur = self.current
        if self.state != "idle" or (cur is not None and not cur._result.done()):
            return {"ok": False, "code": "busy"}
        now = asyncio.get_running_loop().time()
        if now - getattr(self, "_preview_at", -1e9) < self.PREVIEW_MIN_INTERVAL_S:
            return {"ok": False, "code": "rate_limited"}
        self._preview_at = now
        turn = self.hooks.next_turn()
        self.previews = getattr(self, "previews", []) + [{"turn": turn, "voice": voice, "text": text}]

        async def phat() -> None:
            h = self.hooks
            await self.set_state("speaking", turn, preview=True)
            await h.send_control({"type": "tts_start", "turn": turn, "seg": 0, "rate": TTS_RATE, "format": "s16le",
                                  "text": text, "preview": True})
            pcm = _sine(600)
            step = TTS_RATE * 2 // 10
            for i in range(0, len(pcm), step):
                await h.send_audio(AudioOut(turn, 0, TTS_RATE, pcm[i:i + step]))
                await asyncio.sleep(0.1 / self.cfg.speed)
            await h.send_control({"type": "tts_end", "turn": turn, "seg": 0, "samples": len(pcm) // 2, "preview": True})
            if self.state == "speaking":
                await self.set_state("idle", turn, preview=True)
        self._preview_turn = turn
        self._preview_task = asyncio.get_running_loop().create_task(phat())   # lưu để interrupt/close hủy được
        return {"ok": True, "turn": turn, "voice": voice}

    def speak(self, turn_id: int, prefetch: bool = False, budget=None) -> FakeSpeech:
        self._turn = turn_id
        self.current = FakeSpeech(self, turn_id, prefetch)
        return self.current

    def finish_control(self, turn_id: int) -> bool:
        """Như VoiceSession.finish_control (d65ae19): lượt chỉ trả lời bằng chữ (lệnh nói), không speak, không API.
        Đưa state thinking về idle. False nếu không phải lượt hiện tại, không ở thinking, hoặc lượt đó đang có stream."""
        if self._turn != turn_id or self.state != "thinking":
            return False
        cur = self.current
        if cur is not None and cur.turn_id == turn_id and not cur._result.done():
            return False
        asyncio.get_running_loop().create_task(self.set_state("idle", turn_id))
        self.state = "idle"
        return True

    async def on_client(self, msg: dict) -> None:
        t = msg.get("type")
        if t == "tts_state" and self.current is not None:
            self.current.ack(msg)
        elif t == "turn_commit" and self._talking:
            await self._speech_end(msg.get("t_ms") or now_ms())
        elif t == "interrupt" and await self._huy_mau("user_stop"):
            await self.set_state("idle", self._preview_turn, preview=True)   # review la-brain M3: như lượt mẫu
        elif t == "interrupt" and self.current is not None:
            await self.current.cancel("user_stop")
            await self.set_state("idle")

    async def close(self) -> None:
        await self._huy_mau("error")
        if self.current is not None:
            await self.current.cancel("error")

    async def _huy_mau(self, reason: str) -> bool:
        """T5.93 (review la-brain 7a337b8): hủy lượt Nghe thử giả đang phát, gửi tts_stop có preview như voice thật."""
        task, turn = getattr(self, "_preview_task", None), getattr(self, "_preview_turn", None)
        if task is None or task.done():
            return False
        task.cancel()
        await self.hooks.send_control({"type": "tts_stop", "turn": turn, "reason": reason, "t_ms": now_ms(), "preview": True})
        return True

    # --- nội bộ ---
    def _text(self) -> str:
        return f"câu thử số {self._utt_id}"

    # Như server/voice/bridge.py: lấy turn bằng hooks.next_turn() lúc bắt đầu nói, tự gửi user_text/turn_pending.
    async def _speech_start(self, t_ms: float) -> None:
        self._talking = True
        self._utt_ms = self._loud_ms
        self._quiet_ms = 0
        self._start_ms = t_ms - self._loud_ms
        self._last_loud_ms = t_ms
        self._utt_id += 1
        self._turn = self.hooks.next_turn()
        prev_state = self.state
        if self.current is not None:  # nói chen: voice tự dừng phần đang nói (voice.md mục 5)
            await self.current.cancel("barge_in")
        await self.set_state("user_speaking", self._turn)
        await self.hooks.emit({"type": "user.speech_start", "utt_id": self._utt_id, "turn": self._turn,
                               "speech_start_ms": self._start_ms, "prev_state": prev_state,
                               "was_speaking": prev_state == "speaking"})

    async def _speech_end(self, turn_final_ms: float) -> None:
        utt, turn, audio_ms = self._utt_id, self._turn, self._utt_ms - self._quiet_ms
        speech_end_ms = self._last_loud_ms  # L-01: khung có giọng cuối
        text = self._text()
        self._reset_vad()
        if audio_ms < self.cfg.min_utterance_ms:
            await self.hooks.send_control({"type": "user_text", "turn": turn, "text": "", "final": True, "dropped": True})
            await self.hooks.emit({"type": "user.utterance_rejected", "utt_id": utt, "turn": turn, "reason": "too_short"})
            await self.set_state("idle", turn)
            return
        await self.hooks.send_control({"type": "user_text", "turn": turn, "text": text, "final": True})
        await self.set_state("thinking", turn)
        await self.hooks.emit({"type": "user.utterance", "utt_id": utt, "turn": turn, "text": text, "audio_ms": audio_ms,
                               "stt_ms": 0, "speech_end_ms": speech_end_ms, "turn_final_ms": turn_final_ms,
                               "stt_done_ms": now_ms()})


# L-08/L-10: 4 ID cố định, mặc định "chung".
PROFILES = [
    {"id": "code", "name": "Code"},
    {"id": "nestwidget", "name": "Nghiên cứu NestWidget"},
    {"id": "viet-tai-lieu", "name": "Viết tài liệu"},
    {"id": "chung", "name": "Chung"},
]
DEFAULT_PROFILE = "chung"
DAY_CAP_GIA = 20000            # trần tiền ngày giả (L-43: 20.000đ/ngày cho cả team khi dev)
VOICE_STOP_SESSION = ("dừng phiên", "kết thúc phiên")  # L-10


OBS_THRESHOLDS = {"change_bp_min": 800, "small_total_bp_min": 100, "tile_bp_min": 2500, "grid": 4,
                  "stable_ms_min": 2000, "stable_delta_bp": 100, "stable_samples": 2, "candidate_min_gap_ms": 2000}


MEM_SOURCES = ("user_reported", "assistant_said", "user_confirmed")
MEM_KEYS = {"title", "goal", "done", "pending", "next_step", "uncertain"}
MEM_TTL_S = 30 * 24 * 3600


def kiem_noi_dung_nho(c: Any) -> str | None:
    """Giới hạn brain.md mục 10 / memory.md mục 2: trả code lỗi (invalid/too_long/unsafe_content) hoặc None."""
    if not isinstance(c, dict) or set(c) - MEM_KEYS:
        return "invalid"
    title, goal, nxt = c.get("title", ""), c.get("goal", ""), c.get("next_step", "")
    done, pending, uncertain = c.get("done", []), c.get("pending", []), c.get("uncertain", [])
    if not all(isinstance(x, str) for x in (title, goal, nxt)) or not all(isinstance(x, list) for x in (done, pending, uncertain)):
        return "invalid"
    if not all(isinstance(d, dict) and set(d) <= {"text", "source"} and isinstance(d.get("text"), str)
               and d.get("source") in MEM_SOURCES for d in done):
        return "invalid"
    if not all(isinstance(x, str) for x in pending + uncertain):
        return "invalid"
    if len(title) > 80 or len(title.split()) > 8 or len(nxt) > 160 or len(done) > 3 or len(pending) > 2 or len(uncertain) > 2:
        return "too_long"
    chu = [title, goal, nxt, *(d["text"] for d in done), *pending, *uncertain]
    if sum(map(len, chu)) > 1500:
        return "too_long"
    if any("sk-" in x or "password" in x.lower() or "mật khẩu" in x.lower() for x in chu):   # bộ lọc giả, chỉ để test
        return "unsafe_content"
    return None


class FakeBrain:
    def __init__(self, ctx: AppSession, voice: Any, think_s: float = 0.3, speed: float = 1.0,
                 observe_available: bool = False, observe_thresholds: dict | None = None,
                 memory_available: bool = False):
        self.tts_text_sent_turns: set[int] = set()
        self.ctx = ctx
        self.voice = voice
        self.think_s = think_s / speed
        self.word_s = 0.02 / speed
        self.profile = next(p for p in PROFILES if p["id"] == DEFAULT_PROFILE)
        self.history: list[dict] = []
        self.cost_session = 0.0
        self.today = 0.0          # T5.44: tiền hôm nay giả (đổi bằng câu gõ "giả lập gần trần"/"giả lập hết tiền")
        self.cost_rows: dict[int, dict] = {}
        self._task: asyncio.Task | None = None
        self._cancel_reason = "error"
        # T5.6: tự quan sát giả, không LLM/TTS; chỉ xin khung, ghi Frame.observe rồi reset.
        self.obs_available = observe_available
        self.obs_enabled = False
        self.obs_thresholds = {**OBS_THRESHOLDS, **(observe_thresholds or {})}
        self.obs_task: asyncio.Task | None = None
        self.obs_log: list[dict] = []
        # T5.12: kho ghi nhớ giả trong RAM theo brain.md mục 10 (bản thật: la-brain T5.11, data/memory).
        self.mem_available = memory_available
        self.mem_prefs = {p["id"]: {"enabled": False, "epoch": 0} for p in PROFILES}
        self.mem_notes: dict[str, dict[str, dict]] = {p["id"]: {} for p in PROFILES}
        self.mem_drafts: dict[str, dict] = {}
        self.mem_tokens: dict[str, dict] = {}
        self.mem_cache: dict[str, tuple[str, list[dict]]] = {}
        self.mem_seq = 0

    def _obs_cfg(self) -> dict:
        return {"available": self.obs_available, "enabled": self.obs_enabled, "paused_reason": None, **self.obs_thresholds}

    async def _set_obs(self, enabled: bool) -> None:
        self.obs_enabled = bool(enabled) and self.obs_available
        await self.ctx.set_observe(**self._obs_cfg())

    async def _obs_case(self, c: dict) -> None:
        key = (c["source_epoch"], c["baseline_id"], c["revision"])
        try:
            f = await self.ctx.request_frame("observe", timeout=2.0, source_epoch=key[0], baseline_id=key[1],
                                             revision=key[2])
            self.obs_log.append({"event": "frame", "key": key, "observe": f.observe if f else None})
            # "handled" khi có khung với metadata khớp ca; "no_frame" khi không (để test thấy được từ trang)
            await self.ctx.observe_reset(key[1], "handled" if f is not None and f.observe else "no_frame",
                                         source_epoch=key[0], revision=key[2])
        except asyncio.CancelledError:
            self.obs_log.append({"event": "cancelled", "key": key})
            raise

    def _mem_state(self) -> dict:
        return {"available": self.mem_available,
                "profiles": {p: {**v, "count": len(self.mem_notes[p])} for p, v in self.mem_prefs.items()}}

    def _mem_id(self, prefix: str) -> str:
        self.mem_seq += 1
        return f"{prefix}{self.mem_seq}"

    def _mem_draft(self, pid: str, content: dict, scope: dict, summary_id: str | None, revision: int) -> dict:
        did = self._mem_id("d")
        d = {"draft_id": did, "summary_id": summary_id or self._mem_id("n"), "profile_id": pid, "content": content,
             "scope": scope, "expected_epoch": self.mem_prefs[pid]["epoch"], "expected_revision": revision,
             "can_save": self.mem_prefs[pid]["enabled"]}
        self.mem_drafts[did] = d
        return d

    async def _mem(self, msg: dict) -> None:
        """Kho giả: quản lý không gọi LLM/TTS; summarize giả dựng nháp từ lịch sử (bản thật gọi Haiku)."""
        rid, op, pid = msg["request_id"], msg["op"], msg["profile_id"]
        dau = json.dumps(msg, sort_keys=True, ensure_ascii=False)
        if rid in self.mem_cache:                       # cùng request_id: cùng payload trả lại, khác payload là conflict
            cu, ket = self.mem_cache[rid]
            for m in (ket if cu == dau else [{"type": "memory_result", "request_id": rid, "op": op, "profile_id": pid,
                                                "ok": False, "code": "conflict"}]):
                await self.ctx.send(m)
            return
        out: list[dict] = []
        kq = lambda ok, **kw: {"type": "memory_result", "request_id": rid, "op": op, "profile_id": pid, "ok": ok, **kw}
        pref, notes = self.mem_prefs[pid], self.mem_notes[pid]
        now_s = int(time.time())
        state = lambda: {"enabled": pref["enabled"], "epoch": pref["epoch"]}
        if not self.mem_available:
            out.append(kq(False, code="disabled", message="Ghi nhớ chưa được bật."))
        elif op == "list":
            out.append(kq(True, state=state(), warnings=[], notes=sorted(
                ({"id": k, "revision": v["revision"], "title": v["content"].get("title", ""), "scope": v["scope"],
                  "updated_at": v["updated_at"], "expires_at": v["expires_at"]} for k, v in notes.items()),
                key=lambda n: -n["updated_at"])))
        elif op == "get":
            n = notes.get(msg.get("summary_id"))
            if n is None:
                out.append(kq(False, code="not_found"))
            else:
                d = self._mem_draft(pid, dict(n["content"]), n["scope"], n["id"], n["revision"])
                out.append(kq(True, note=n, draft=d))
        elif op == "set_enabled":
            if not isinstance(msg.get("enabled"), bool) or msg.get("expected_epoch") != pref["epoch"]:
                out.append(kq(False, code="conflict" if isinstance(msg.get("enabled"), bool) else "invalid"))
            else:
                pref.update(enabled=msg["enabled"], epoch=pref["epoch"] + 1)   # bật/tắt đổi epoch: chặn nháp cũ lưu muộn
                out += [kq(True, state=state()), {"type": "memory_state", **self._mem_state()}]
        elif op == "draft_new":
            loi = kiem_noi_dung_nho(msg.get("content"))
            if loi:
                out.append(kq(False, code=loi))
            else:
                scope = {"kind": "manual", "start_ms": None, "end_ms": None, "message_count": 0, "interrupted_count": 0,
                         "missing_ack_count": 0}
                out.append(kq(True, draft=self._mem_draft(pid, msg["content"], scope, None, 0)))
        elif op == "summarize":
            if not self.ctx.active:
                out.append(kq(False, code="stopped", message="Phiên đã dừng; không tạo tóm tắt mới."))
            elif pid != self.profile["id"]:
                out.append(kq(False, code="invalid", message="Chỉ tóm tắt hồ sơ đang trò chuyện."))
            else:
                await self.ctx.send(kq(True, pending=True))
                nguoi = [h["text"] for h in self.history if h["role"] == "user"][-3:]
                content = {"title": f"Buổi {self.profile['name']}"[:80], "goal": nguoi[-1] if nguoi else "", "done": [],
                           "pending": [], "next_step": "", "uncertain": ["Bản giả: chưa có model tóm tắt."]}
                scope = {"kind": "available_session", "start_ms": now_ms(), "end_ms": now_ms(),
                         "message_count": len(self.history), "interrupted_count": 0, "missing_ack_count": 0}
                out.append(kq(True, pending=False, draft=self._mem_draft(pid, content, scope, None, 0)))
        elif op == "save":
            d = self.mem_drafts.get(msg.get("draft_id"))
            loi = kiem_noi_dung_nho(msg.get("content"))
            if msg.get("confirmed") is not True:
                out.append(kq(False, code="invalid", message="Cần xác nhận lưu."))
            elif not pref["enabled"]:
                out.append(kq(False, code="disabled"))
            elif d is None or d["profile_id"] != pid:
                out.append(kq(False, code="not_found"))
            elif loi:
                out.append(kq(False, code=loi))
            elif msg.get("expected_epoch") != pref["epoch"] or msg.get("expected_epoch") != d["expected_epoch"] \
                    or msg.get("expected_revision") != d["expected_revision"] \
                    or notes.get(d["summary_id"], {"revision": 0})["revision"] != d["expected_revision"]:
                out.append(kq(False, code="conflict"))
            else:
                cu = notes.get(d["summary_id"])
                n = {"version": 1, "id": d["summary_id"], "session_id": self.ctx.id, "profile_id": pid,
                     "revision": d["expected_revision"] + 1, "created_at": cu["created_at"] if cu else now_s,
                     "updated_at": now_s, "expires_at": now_s + MEM_TTL_S, "confirmed": True,
                     "content": msg["content"], "scope": d["scope"]}
                notes[n["id"]] = n
                del self.mem_drafts[d["draft_id"]]
                pref["epoch"] += 1                         # brain.md mục 10: lưu cũng đổi epoch (nháp cũ không lưu đè)
                removed = 0
                while len(notes) > 20:                  # giữ tối đa 20 bản: bỏ bản cũ nhất, có báo
                    del notes[min(notes, key=lambda k: notes[k]["updated_at"])]
                    removed += 1
                out += [kq(True, note=n, state=state(), removed_count=removed), {"type": "memory_state", **self._mem_state()}]
        elif op == "discard":
            ok = self.mem_drafts.pop(msg.get("draft_id"), None) is not None
            out.append(kq(ok, **({} if ok else {"code": "not_found"})))
        elif op == "delete_preview":
            sid = msg.get("summary_id")
            ids = list(notes) if sid is None else ([sid] if sid in notes else [])
            if not ids:
                out.append(kq(False, code="not_found"))
            else:
                tok = self._mem_id("t")
                self.mem_tokens[tok] = {"profile_id": pid, "epoch": pref["epoch"], "ids": ids}
                out.append(kq(True, confirm_token=tok, count=len(ids), expected_epoch=pref["epoch"],
                              titles=[notes[i]["content"].get("title", "") for i in ids]))
        elif op == "delete":
            t = self.mem_tokens.pop(msg.get("confirm_token"), None)
            if msg.get("confirmed") is not True:
                out.append(kq(False, code="invalid", message="Cần xác nhận xóa."))
            elif t is None or t["profile_id"] != pid or t["epoch"] != pref["epoch"] or any(i not in notes for i in t["ids"]):
                out.append(kq(False, code="conflict"))
            else:
                for i in t["ids"]:
                    del notes[i]
                pref["epoch"] += 1                         # xoá đổi epoch: tác vụ/nháp cũ không lưu lại được
                for d in [d for d in self.mem_drafts.values() if d["profile_id"] == pid]:
                    del self.mem_drafts[d["draft_id"]]
                out += [kq(True, deleted_count=len(t["ids"]), state=state()), {"type": "memory_state", **self._mem_state()}]
        elif op == "recall":
            if not pref["enabled"]:
                out.append(kq(False, code="disabled"))
            elif not notes:
                out.append(kq(True, text="Chưa có ghi chú cho hồ sơ này. Bạn nhắc lại việc đang dở nhé."))
            else:
                n = max(notes.values(), key=lambda v: v["scope"].get("end_ms") or 0)
                c = n["content"]
                ngay = time.strftime("%d/%m", time.localtime(n["updated_at"]))
                out.append(kq(True, text=f"Theo ghi chú ngày {ngay}: {c.get('title', '')}. Bước tiếp theo: {c.get('next_step') or 'chưa rõ'}."))
        self.mem_cache[rid] = (dau, out)
        for m in out:
            await self.ctx.send(m)

    def welcome_info(self) -> dict:
        return {"profile": dict(self.profile), "profiles": [dict(p) for p in PROFILES], "observe": self._obs_cfg(),
                "memory": self._mem_state()}

    def resume_messages(self) -> list[dict]:
        c = self._cost(None)
        c["rows"] = list(self.cost_rows.values())     # nối lại: gửi toàn bộ dòng để trang dựng lại bảng
        return [{"type": "history", "items": self.history[-40:]}, c]

    async def on_voice_event(self, ev: Any) -> None:
        t = ev.get("type") if isinstance(ev, dict) else getattr(ev, "type", "")
        if t == "user.speech_start":
            await self._cancel("barge_in")
        elif t == "user.utterance":
            self._start(ev["turn"], ev["text"])

    async def on_client(self, msg: dict) -> None:
        t = msg.get("type")
        if t == "text_in":
            lenh = msg["text"].strip().lower()
            if lenh in ("giả lập gần trần", "giả lập hết tiền", "giả lập đặt lại tiền"):
                # T5.44: tiền hôm nay tới 80% trần / chạm trần / về 0. Như brain thật (_send_cost): cost trước, notice
                # sau. Test L-34: chạm trần thì chỉ ngừng gọi API trả tiền và báo; phiên vẫn bật.
                self.today = {"giả lập gần trần": DAY_CAP_GIA * 0.8, "giả lập hết tiền": float(DAY_CAP_GIA)}.get(lenh, 0.0)
                await self.ctx.send(self._cost(None))
                await self._budget_notice()
                if lenh == "giả lập hết tiền":
                    await self.ctx.send({"type": "state", "state": "budget_paused", "turn": None, "t_ms": now_ms()})
                return
            if msg["text"].strip().lower() in VOICE_STOP_SESSION:
                # Bản giả coi câu gõ như lệnh nói, để thử đường ctx.stop_session(by="voice").
                await self.ctx.stop_session(by="voice")
                return
            await self._cancel("superseded")
            turn = self.ctx.next_turn()
            await self.ctx.send({"type": "user_text", "turn": turn, "text": msg["text"], "final": True})
            await self.ctx.send({"type": "state", "state": "thinking", "turn": turn, "t_ms": now_ms()})
            self._start(turn, msg["text"])
        elif t in ("interrupt", "session_stop"):
            await self._cancel("user_stop")
        elif t == "memory_request":
            await self._mem(msg)
        elif t == "observe_set":
            await self._set_obs(msg.get("enabled"))
        elif t == "observe_candidate":
            self.obs_log.append({"event": "candidate", **msg})
            if self.obs_enabled and (self.obs_task is None or self.obs_task.done()):
                self.obs_task = asyncio.create_task(self._obs_case(msg))
        elif t == "observe_invalidate":
            self.obs_log.append({"event": "invalidate", **msg})
            if self.obs_task is not None and not self.obs_task.done():
                self.obs_task.cancel()
        elif t == "controls" and msg.get("vision") in ("paused", "off"):
            if self.obs_task is not None and not self.obs_task.done():
                self.obs_task.cancel()
        elif t == "profile_set":
            p = next((p for p in PROFILES if p["id"] == msg.get("id")), None)
            if p is None:
                await self.ctx.send({"type": "notice", "level": "warn", "code": "bad_packet",
                                     "message": f"Không có hồ sơ {msg.get('id')!r}."})
                return
            self.profile = p
            await self.ctx.send({"type": "profile", **p, "by": "page"})
            if self.obs_enabled:
                await self._set_obs(False)   # đổi hồ sơ thì tắt tự quan sát (4.14)

    async def on_disconnect(self) -> None:
        await self._cancel("error")
        self.obs_enabled = False          # kết nối lại bắt đầu với enabled = false (4.14)
        if self.obs_task is not None and not self.obs_task.done():
            self.obs_task.cancel()

    # T4.88 / L-48: danh sách model giả cho trang Cài đặt. Số tiền là số GIẢ của bản giả; brain thật tính từ bảng giá
    # shop. Haiku 5.5 giả lập "thiếu key" để thử trạng thái mờ.
    MODEL_GIA = (
        {"id": "claude-haiku-4-5-20251001", "name": "Haiku 4.5", "available": True, "reason": None, "est_vnd_per_turn": 9.5},
        {"id": "claude-sonnet-5-5", "name": "Sonnet 5.5", "available": True, "reason": None, "est_vnd_per_turn": 19.0},
        {"id": "claude-haiku-5-5", "name": "Haiku 5.5", "available": False, "reason": "no_key", "est_vnd_per_turn": None},
    )

    def model_catalog(self) -> list[dict]:
        return [dict(m) for m in self.MODEL_GIA]

    def apply_settings(self, changes: dict) -> set[str]:
        """T5.24/T4.88: bản giả ghi nhận cờ lệnh nói và model lượt thường."""
        if "voice_commands" in changes:
            self.voice_commands = bool(changes["voice_commands"])
        if "light_model" in changes:
            self.light_model = changes["light_model"]
        return {"voice_commands", "light_model"} & changes.keys()

    async def close(self) -> None:
        await self._cancel("error")

    def _start(self, turn: int, text: str) -> None:
        self._task = asyncio.create_task(self._reply(turn, text))

    async def _cancel(self, reason: str) -> None:
        t = self._task
        if t is not None and not t.done():
            self._cancel_reason = reason
            t.cancel()
            try:
                await t
            except asyncio.CancelledError:
                pass

    async def _reply(self, turn: int, user_text: str) -> None:
        frame = self.ctx.latest_frame()
        if "giọng shop" in user_text.lower():   # bản giả: coi như hedge TTS đã mở request shop cho lượt này
            self.tts_text_sent_turns.add(turn)
        if "nghĩ kỹ" in user_text.lower():   # L-11 lượt nặng; L-36/T4.33: model nặng tạm là Haiku
            await self.ctx.send({"type": "turn_info", "turn": turn, "think_hard": True})
            await self.ctx.send({"type": "notice", "level": "info", "code": "thinking_deep",
                                 "message": "Đang xử lý bằng model nhanh (Haiku). Sonnet đang tạm ngừng."})   # như brain thật
        answer = f"Mình nghe: {user_text}. Đây là câu trả lời giả số {turn}. Không có model thật nào được gọi."
        if self.today >= DAY_CAP_GIA:
            # L-47: đã chạm trần thì không gọi model trả tiền; câu báo 0đ vẫn đọc bằng giọng trong máy.
            answer = "Đã chạm trần tiền hôm nay. Chưa thể trả lời câu hỏi mới."
        speech = None
        first_token_ms = None
        try:
            await asyncio.sleep(self.think_s)
            speech = self.voice.speak(turn)
            for w in re.findall(r"\S+\s*", answer):
                if first_token_ms is None:
                    first_token_ms = now_ms()
                await self.ctx.send({"type": "assistant_text", "turn": turn, "delta": w})
                speech.feed(w)
                await asyncio.sleep(self.word_s)
            speech.end()
            res = await speech.done()
        except asyncio.CancelledError:
            if speech is not None:
                await speech.cancel(self._cancel_reason)
                res = await speech.done()
            else:
                res = None
            await self._finish(turn, user_text, answer, res, frame, first_token_ms, True)
            raise
        await self._finish(turn, user_text, answer, res, frame, first_token_ms, not res.completed)

    async def _finish(self, turn, user_text, answer, res, frame, first_token_ms, interrupted):
        text = res.spoken_text if (interrupted and res is not None) else ("" if interrupted else answer)
        if "lỗi giọng" in user_text.lower():
            text = ""   # giả lập: không câu nào phát được tiếng, người dùng chưa nghe gì
        self.history += [{"turn": turn, "role": "user", "text": user_text},
                         {"turn": turn, "role": "assistant", "text": text, "interrupted": interrupted}]
        await self.ctx.send({
            "type": "assistant_done", "turn": turn, "text": text, "model": "fake",
            "with_frame": frame is not None, "interrupted": interrupted,
            "timing": self._timing(turn, first_token_ms),
            "sentences_total": getattr(res, "sentences_total", None),
            "sentences_played": getattr(res, "sentences_played", None),
            "deferred": None,
            "failed_segs": [0] if "lỗi giọng" in user_text.lower() else ([] if res is not None else None)})
        # Như brain thật: tiền TTS có thể đến muộn → gửi dòng chưa xong, rồi cập nhật đè cùng lượt.
        await self.ctx.send(self._cost(turn, frame is not None, completed=False))
        await self._budget_notice()
        asyncio.get_running_loop().call_later(0.05, lambda: asyncio.ensure_future(
            self.ctx.send(self._cost(turn, frame is not None, completed=True))))

    async def _budget_notice(self) -> None:
        """Như brain thật (session._send_cost): sau tin cost, từ 80% trần thì báo budget_80, chạm trần thì budget_100."""
        if self.today >= DAY_CAP_GIA * 0.8:
            cham = self.today >= DAY_CAP_GIA
            await self.ctx.send({"type": "notice", "level": "error" if cham else "warn",
                                 "code": "budget_100" if cham else "budget_80",
                                 "message": ("Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời." if cham
                                             else "Đã tới mức cảnh báo chi phí. Phiên vẫn bật.")})

    def _timing(self, turn: int, llm_first_text_ms: float | None) -> dict:
        # Tên mốc L-14, đồng hồ máy chủ. Mốc của voice/trang lấy từ tầng /ws (ctx.turn_timing).
        t = self.ctx.turn_timing(turn)
        return {"speech_end_ms": t.get("speech_end_ms"), "turn_final_ms": t.get("turn_final_ms"),
                "llm_first_text_ms": llm_first_text_ms, "tts_first_byte_ms": t.get("tts_first_byte_ms"),
                "playback_start_ms": t.get("playback_start_ms"), "output_latency_ms": t.get("output_latency_ms")}

    def _cost(self, turn: int | None, with_frame: bool = False, *, completed: bool = True) -> dict:
        """Tin cost theo websocket.md 4.8 (shape la-brain T5.15). Bản giả: 0đ, đánh dấu ước tính."""
        last = None
        if turn is not None:
            last = {"turn": turn, "llm_model": "fake", "models": ["fake"], "input_tokens": 0, "output_tokens": 0,
                    "llm_vnd": 0.0, "tts_vnd": 0.0,
                    "tts_by_engine": {"fake": {"vnd": 0.0, "credit_usd": 0.0, "estimated": True, "unknown": False,
                                               "requests": 1}} if completed else {},
                    "discarded_vnd": 0.0, "total_vnd": 0.0, "credit_usd": 0.0, "estimated": True,
                    "unknown": not completed, "completed": completed, "with_frame": with_frame, "llm_attempts": [],
                    # ui-copy 13: lượt đã mở request TTS shop (chữ đã gửi ra ngoài), kể cả khi VieNeu thắng
                    "tts_text_sent": turn in self.tts_text_sent_turns}
            self.cost_rows[turn] = last
        return {"type": "cost", "currency": "VND", "credit_to_vnd": 3250, "session": self.cost_session, "today": self.today,
                "day_cap": DAY_CAP_GIA, "hour_rate": None, "hour_window_s": 3600, "estimated": True, "last": last, "rows": None}


def fake_factories(speed: float = 1.0, think_s: float = 0.3, end_of_turn_ms: int = 5000, observe: bool = False,
                   memory: bool = False):
    cfg = FakeVoiceConfig(speed=speed, end_silence_ms=end_of_turn_ms)
    return (lambda hooks: FakeVoice(hooks, cfg)), \
        (lambda ctx, voice: FakeBrain(ctx, voice, think_s, speed, observe, memory_available=memory))
