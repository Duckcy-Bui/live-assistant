"""VoiceSession: điểm vào của module voice cho một kết nối trình duyệt (docs/contracts/voice.md mục 3.1, 5).

Ghép VAD → STT (chạy sớm ở speech_pause, dùng lại nếu người dùng không nói tiếp) → sự kiện cho brain;
và speak() → SpeechStream → TTS_OUT. Tự xử lý nói chen và half_duplex. Không mở WebSocket.

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
import time
from collections import deque
from collections.abc import Awaitable, Callable

from .config import VoiceConfig
from .speaker import AudioOut, BudgetGate, SpeechStream
from .stt import Stt, SttResult
from .tts import TtsEngine, make_engine
from .vad import SR, StreamingVad, VadEvent

Emit = Callable[[dict], Awaitable[None]]


def _now_ms() -> float:
    return time.time() * 1000


class VoiceSession:
    def __init__(self, cfg: VoiceConfig, emit: Emit, send_audio: Callable[[AudioOut], Awaitable[None]],
                 send_control: Emit, *, stt: Stt | None = None, engine: TtsEngine | None = None,
                 budget: BudgetGate | None = None, next_turn: Callable[[], int] | None = None):
        self.cfg = cfg
        self.emit, self.send_audio, self.send_control = emit, send_audio, send_control
        self.stt = stt or Stt(cfg.stt)
        self.engine = engine or make_engine(cfg.tts)
        self.budget = budget
        self.next_turn = next_turn     # bộ đếm lượt dùng chung với brain (tầng /ws cấp); None thì dùng utt_id
        self.utt_turn: int | None = None
        self.vad = StreamingVad(cfg.vad)
        self.listening = True
        self.state = 'idle'
        self.prompt: str | None = None
        self.pending_prompt: tuple[str | None] | None = None
        self.epoch = 0
        self.utt_epoch = 0
        self.utt_id = 0
        self.revision = 0
        self.resumed_after = -1          # revision cuối cùng bị speech_resume
        self.early: asyncio.Task | None = None
        self.early_rev = 0
        self.packets: deque[tuple[int, float]] = deque(maxlen=2000)   # (mẫu đầu gói, t_ms) ~40 s
        self.mic = 0            # số mẫu micro đã nhận (khi đang nghe)
        self.vad_offset = 0     # vị trí trong luồng micro ứng với mẫu 0 của VAD (sau mỗi lần reset)
        self.vad_stale = False  # đã bỏ qua VAD (half_duplex) -> phải reset trước khi dùng lại
        self.stream: SpeechStream | None = None
        self.streams: dict[int, SpeechStream] = {}
        self.turn: int | None = None
        self.utt_start_ms: float | None = None
        self._tasks: set[asyncio.Task] = set()

    # ---------- API ----------

    async def feed_mic(self, pcm16: bytes, t_ms: float | None = None) -> None:
        if not self.listening:
            return
        start = self.mic
        self.packets.append((start, t_ms if t_ms is not None else _now_ms()))
        self.mic += len(pcm16) // 2
        if self.cfg.half_duplex and self.state == 'speaking':
            self.vad_stale = True
            return   # đang nói qua loa: không nghe để khỏi tự ngắt lời mình (spike mục 4)
        if self.vad_stale:
            self._reset_vad(start)
        for ev in self.vad.push(pcm16):
            await self._on_vad(ev)

    def _reset_vad(self, at_sample: int) -> None:
        self.vad.reset()
        self.vad_offset = at_sample
        self.vad_stale = False

    def set_listening(self, on: bool) -> None:
        """S3 tạm dừng nghe: bỏ hẳn âm thanh và đoạn đang nói dở."""
        self.listening = on
        if not on:
            self._cancel_early()
            self.vad_stale = True
            self.packets.clear()
            if self.state == 'user_speaking':
                self._set_state('idle')

    def set_stt_prompt(self, prompt: str | None) -> int:
        """Có hiệu lực từ speech_start kế tiếp; đoạn đang nói dở vẫn dùng prompt cũ. Trả profile_epoch mới."""
        self.epoch += 1
        if self.vad.in_speech:
            self.pending_prompt = (prompt,)
        else:
            self.prompt, self.pending_prompt, self.utt_epoch = prompt, None, self.epoch
        return self.epoch

    def speak(self, turn_id: int) -> SpeechStream:
        if self.stream and not self.stream._result.done():
            self._spawn(self.stream.cancel('superseded'))
        self.turn = turn_id
        st = SpeechStream(turn_id, self.engine, self.cfg.tts, send_audio=self.send_audio,
                          send_control=self.send_control, emit=self.emit, budget=self.budget,
                          on_first_audio=lambda: self._set_state('speaking'))
        self.stream = st
        self.streams[turn_id] = st
        while len(self.streams) > 8:
            self.streams.pop(next(iter(self.streams)))
        if self.state != 'user_speaking':
            self._set_state('thinking')
        self._spawn(self._after_speech(st))
        return st

    async def on_client(self, msg: dict) -> None:
        t = msg.get('type')
        if t == 'tts_state' and msg.get('turn') in self.streams:
            self.streams[msg['turn']].on_client(msg)
        elif t == 'interrupt' and self.stream:
            await self.stream.cancel('user_stop')

    async def close(self) -> None:
        self._cancel_early()
        if self.stream:
            await self.stream.cancel('superseded')
        for t in list(self._tasks):
            t.cancel()

    # ---------- bên trong ----------

    def _spawn(self, coro) -> asyncio.Task:
        t = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)
        return t

    def _set_state(self, state: str) -> None:
        if state == self.state:
            return
        self.state = state
        self.vad.set_speaking(state in ('thinking', 'speaking'))
        self._spawn(self.send_control({'type': 'state', 'state': state, 'turn': self.turn, 't_ms': _now_ms()}))

    def _t_ms_at(self, sample: int) -> float:
        """Quy vị trí mẫu trong luồng mic về t_ms của gói AUDIO_IN chứa nó."""
        best = None
        for start, t in self.packets:
            if start <= sample:
                best = (start, t)
            else:
                break
        if best is None:
            return _now_ms()
        return best[1] + (sample - best[0]) * 1000 / SR

    def _cancel_early(self) -> None:
        if self.early and not self.early.done():
            self.early.cancel()
        self.early = None

    async def _on_vad(self, ev: VadEvent) -> None:
        cfg = self.cfg.vad
        end_sample = self.vad_offset + ev.t_audio_ms * SR // 1000
        if ev.kind == 'speech_start':
            self.utt_id += 1
            self.revision = 0
            self.resumed_after = -1
            self._cancel_early()
            if self.pending_prompt is not None:
                self.prompt, self.pending_prompt = self.pending_prompt[0], None
            self.utt_epoch = self.epoch
            self.utt_turn = self.next_turn() if self.next_turn else self.utt_id
            self.utt_start_ms = self._t_ms_at(end_sample - cfg.min_speech_ms * SR // 1000)
            barge = self.state in ('thinking', 'speaking')
            if barge and self.stream and not self.stream._result.done():
                self._spawn(self.stream.cancel('barge_in'))
            self.turn = self.utt_turn
            self._set_state('user_speaking')
            await self.emit({'type': 'user.speech_start', 'utt_id': self.utt_id, 'turn': self.utt_turn,
                             't_mono_ns': ev.t_mono_ns,
                             'profile_epoch': self.utt_epoch, 'speech_start_ms': self.utt_start_ms,
                             'barge_in': barge})
        elif ev.kind == 'speech_pause':
            self.revision += 1
            self._cancel_early()
            self.early_rev = self.revision
            self.early = self._spawn(self._early_stt(self.utt_id, self.revision, ev.audio, ev.t_mono_ns))
        elif ev.kind == 'speech_resume':
            self.resumed_after = self.revision
            await self.emit({'type': 'user.speech_resume', 'utt_id': self.utt_id, 'turn': self.utt_turn,
                             'revision': self.revision,
                             't_mono_ns': ev.t_mono_ns})
        elif ev.kind == 'speech_end':
            await self._final(ev, end_sample)

    async def _early_stt(self, utt_id: int, rev: int, audio, t_mono_ns: int) -> SttResult:
        r = await self.stt.transcribe(audio, self.prompt)
        if r.rejected is None and utt_id == self.utt_id and rev > self.resumed_after:
            await self.emit({'type': 'user.transcript_preview', 'utt_id': utt_id, 'turn': self.utt_turn,
                             'revision': rev, 'text': r.text})
            if self.cfg.speculative_stt:
                await self.emit({'type': 'user.utterance_partial', 'utt_id': utt_id, 'turn': self.utt_turn,
                                 'revision': rev,
                                 'text': r.text, 'profile_epoch': self.utt_epoch, 't_mono_ns': time.monotonic_ns()})
        return r

    async def _final(self, ev: VadEvent, end_sample: int) -> None:
        cfg = self.cfg.vad
        utt_id = self.utt_id
        speech_end_ms = self._t_ms_at(end_sample - cfg.end_silence_ms * SR // 1000)
        turn_final_ms = self._t_ms_at(end_sample)
        speech_end_mono = ev.t_mono_ns - cfg.end_silence_ms * 1_000_000
        from_rev = None
        r = None
        if self.early is not None and self.early_rev > self.resumed_after and not ev.forced:
            try:
                r = await self.early    # không nói tiếp sau lần ngừng cuối: audio như nhau, dùng lại kết quả
                from_rev = self.early_rev if r.rejected is None else None
            except asyncio.CancelledError:
                r = None
        self.early = None
        if r is None:
            r = await self.stt.transcribe(ev.audio, self.prompt)
        stt_done_ms = _now_ms()
        base = {'utt_id': utt_id, 'turn': self.utt_turn, 'profile_epoch': self.utt_epoch, 'audio_ms': r.audio_ms, 'stt_ms': r.stt_ms,
                'speech_start_ms': self.utt_start_ms, 'speech_end_ms': speech_end_ms,
                'speech_end_mono_ns': speech_end_mono, 'turn_final_ms': turn_final_ms,
                'turn_final_mono_ns': ev.t_mono_ns, 'stt_done_ms': stt_done_ms}
        if r.rejected:
            if self.state == 'user_speaking':
                self._set_state('idle')
            await self.emit({'type': 'user.utterance_rejected', 'reason': r.rejected, **base})
            return
        if self.state == 'user_speaking':
            self._set_state('thinking')
        await self.emit({'type': 'user.utterance', 'text': r.text, 'from_partial_revision': from_rev,
                         'avg_logprob': r.avg_logprob, 'utterance_emitted_ms': _now_ms(), **base})

    async def _after_speech(self, st: SpeechStream) -> None:
        await st.done()
        if self.stream is st and self.state in ('thinking', 'speaking'):
            self._set_state('idle')
