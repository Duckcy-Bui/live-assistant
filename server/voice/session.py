"""VoiceSession: điểm vào của module voice cho một kết nối trình duyệt (docs/contracts/voice.md mục 3.1, 5).

Ghép VAD → STT (chạy sớm ở speech_pause, dùng lại nếu người dùng không nói tiếp) → sự kiện cho brain;
và speak() → SpeechStream → TTS_OUT. Tự xử lý nói chen và half_duplex. Không mở WebSocket.

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import deque
from dataclasses import replace
from collections.abc import Awaitable, Callable

from .config import VoiceConfig
from .speaker import AudioOut, BudgetGate, SpeechStream
from .stt import rejection_diagnostics, Stt, SttError, SttResult
from .tts import TtsEngine, make_engine
from .vad import SR, StreamingVad, VadEvent
from .wer import normalize

Emit = Callable[[dict], Awaitable[None]]
log = logging.getLogger('server.voice.session')
STT_RELOAD_BACKOFF_S = (0.0, 5.0, 30.0)   # T5.18: nạp lại Whisper sau lỗi; lần sau cách lần trước lâu hơn, rồi giữ 30 s


def _dang_bi_huy() -> bool:
    """Task hiện tại đang bị huỷ từ ngoài (khác với việc task nó chờ bị huỷ). Python ≥ 3.11."""
    t = asyncio.current_task()
    return t is not None and t.cancelling() > 0


def _now_ms() -> float:
    return time.time() * 1000


def _open_trace(path: str):
    """T1.1: trace đo (chỉ số) mở như log riêng của app: thư mục 0700 (mọi cấp mới tạo), file 0600, chỉ append; file có
    sẵn quyền lỏng hơn thì chmod về 0600. Không đi theo symlink (O_NOFOLLOW), từ chối file không thường hoặc có hard
    link (nlink ≠ 1) TRƯỚC khi fchmod/ghi (review la-qa R5); lỗi thì đóng fd và ném ValueError. Mở O_NONBLOCK để FIFO
    không có reader báo lỗi ngay thay vì treo phiên; mọi lỗi I/O khi khởi tạo (kể cả mkdir) cũng thành ValueError, chỉ
    ghi loại lỗi, không ghi đường dẫn."""
    import os
    import stat
    from pathlib import Path
    folder = Path(os.path.dirname(path) or '.')
    try:
        for d in reversed([folder, *folder.parents]):
            if not d.exists():
                d.mkdir(mode=0o700)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    except OSError as e:
        raise ValueError(f'trace: không mở được ({type(e).__name__})') from None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ValueError('trace: không phải file thường hoặc có hard link')
        if st.st_mode & 0o077:
            os.fchmod(fd, 0o600)
        os.set_blocking(fd, True)       # file thường: ghi như cũ
        return os.fdopen(fd, 'a', encoding='utf-8')
    except OSError as e:
        os.close(fd)
        raise ValueError(f'trace: không dùng được ({type(e).__name__})') from None
    except BaseException:
        os.close(fd)
        raise


class VoiceSession:
    def __init__(self, cfg: VoiceConfig, emit: Emit, send_audio: Callable[[AudioOut], Awaitable[None]],
                 send_control: Emit, *, stt: Stt | None = None, engine: TtsEngine | None = None,
                 budget: BudgetGate | None = None, next_turn: Callable[[], int] | None = None,
                 record_utterance: Callable | None = None):
        self.cfg = cfg
        self.record_utterance = record_utterance  # Q6: /stt test-only, mặc định None
        self.emit, self.send_audio, self.send_control = emit, send_audio, send_control
        self.stt = stt or Stt(cfg.stt)
        self.engine = engine or make_engine(cfg.tts)
        self.budget = budget
        self.next_turn = next_turn     # bộ đếm lượt dùng chung với brain (tầng /ws cấp); None thì dùng utt_id
        self.utt_turn: int | None = None
        # L-17: một lượt chỉ chốt khi im lặng end_of_turn_silence_ms; ngừng ngắn hơn vẫn là cùng lượt.
        self._trace = None
        if cfg.vad_trace_path:
            try:
                self._trace = _open_trace(cfg.vad_trace_path)
            except (ValueError, OSError) as e:   # trace chỉ để đo: hỏng thì tắt trace, phiên voice vẫn chạy
                log.warning('%s; tắt vad_trace cho phiên này',
                            e if isinstance(e, ValueError) else f'trace: lỗi {type(e).__name__}')
        self.vad = StreamingVad(replace(cfg.vad, end_silence_ms=cfg.end_of_turn_silence_ms,
                                        max_utterance_s=cfg.max_turn_s),
                                on_prob=self._trace_prob if self._trace else None)
        words = '|'.join(map(re.escape, cfg.commit_words)) or r'(?!)'
        # Từ "gửi ngay" phải đứng riêng ở cuối: đầu câu, hoặc sau dấu câu ("… README. Xong."). "Đọc hết." không tính.
        self.commit_re = re.compile(rf'(?:^|(?<=[.,!?…;:]))\s*(?:{words})(?:\s+rồi)?\s*[.!?…]*\s*$', re.I)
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
        # L-57 (cờ vad.stt_hint_ms): STT tạm sớm (utt_id, voice_sample, task); dùng lại khi chưa có tiếng mới
        self.hint: tuple[int, int, asyncio.Task] | None = None
        self.early_from_hint = False
        self.partials = 0                # số partial đã phát trong lượt (L-22: tối đa max_partials_per_turn)
        self.last_partial: tuple[int, list[str]] | None = None   # (revision, chữ đã chuẩn hoá)
        self.packets: deque[tuple[int, float]] = deque(maxlen=2000)   # (mẫu đầu gói, t_ms) ~40 s
        self.mic = 0            # số mẫu micro đã nhận (khi đang nghe)
        self.last_end_ms: float | None = None   # t_ms của cuối gói AUDIO_IN mới nhất
        self.vad_offset = 0     # vị trí trong luồng micro ứng với mẫu 0 của VAD (sau mỗi lần reset)
        self.vad_stale = False  # đã bỏ qua VAD (half_duplex) -> phải reset trước khi dùng lại
        self.stream: SpeechStream | None = None
        self.streams: dict[int, SpeechStream] = {}
        self.preview_stream: SpeechStream | None = None   # T5.93: stream 'Nghe thử' gần nhất
        self._preview_cut: SpeechStream | None = None     # preview đã bị cắt: chặn PCM ngay, không chờ task cancel
        self.half_duplex = cfg.half_duplex
        self.echo_until = 0.0   # time.monotonic(): tới lúc này vẫn có thể còn tiếng của trợ lý lọt vào micro
        self.turn: int | None = None
        self.utt_start_ms: float | None = None
        self._tasks: set[asyncio.Task] = set()
        self._stt_reload: asyncio.Task | None = None   # T5.18: đang nạp lại Whisper sau lỗi
        # T5.70: hook đo cho harness fixture (SpeechStream.telemetry); production None
        self.speech_telemetry: Callable[[dict], None] | None = None

    # ---------- API ----------

    async def feed_mic(self, pcm16: bytes, t_ms: float | None = None) -> None:
        """t_ms: giờ (ms, đồng hồ máy chủ) lúc trang nhận gói từ worklet = cuối gói (L-30)."""
        if not self.listening:
            return
        start = self.mic
        dur_ms = len(pcm16) / 2 * 1000 / SR
        # L-30: t_ms của AUDIO_IN là CUỐI gói (websocket.md 3.2: Date.now() lúc trang nhận gói từ worklet).
        # Không có t_ms thì lấy giờ máy chủ nhận gói, cũng coi là cuối gói.
        t_end = t_ms if t_ms is not None else _now_ms()
        t_start = t_end - dur_ms
        self.packets.append((start, t_start))
        self.last_end_ms = t_end
        self.mic += len(pcm16) // 2
        echo = self.state == 'speaking' or time.monotonic() < self.echo_until
        if self.half_duplex and echo:
            self.vad_stale = True
            return   # đang nói qua loa: không nghe để khỏi tự ngắt lời mình (spike mục 4)
        if self.state == 'speaking' and self.stream is not None and self.stream._result.done():
            self._set_state('idle')   # T5.18: chốt an toàn, stream đã xong mà state còn speaking (half_duplex sẽ câm mãi)
            echo = time.monotonic() < self.echo_until
        if self.vad_stale:
            self._reset_vad(start)
        # full-duplex: khi loa có thể còn kêu thì dùng ngưỡng *_while_speaking (full-duplex-plan.md)
        self.vad.set_speaking(echo or self.state == 'thinking')
        try:
            events = self.vad.push(pcm16)
        except Exception as e:  # noqa: BLE001 - T5.18: VAD lỗi thì đặt lại và nghe tiếp, không dừng phiên
            log.warning('vad lỗi: %s; đặt lại VAD', type(e).__name__)
            self.vad_stale = True
            await self.emit({'type': 'voice.error', 'stage': 'vad', 'code': 'vad_reset', 'message': type(e).__name__})
            return
        for ev in events:
            await self._on_vad(ev)

    def _reset_vad(self, at_sample: int) -> None:
        self.vad.reset()
        self.vad_offset = at_sample
        self.vad_stale = False

    def set_listening(self, on: bool) -> None:
        """S3 tạm dừng nghe: bỏ hẳn âm thanh và đoạn đang nói dở. App gọi set_listening(False) cả khi Dừng phiên và
        khi trang mất kết nối (detach), nên ở đây cũng hủy 'Nghe thử' đang chờ/phát (review la-brain 17:53)."""
        self.listening = on
        if not on:
            self.cancel_preview('user_stop')
            self._cancel_early()
            self.vad_stale = True
            self.packets.clear()
            if self.state == 'user_speaking':
                self._set_state('idle')

    def trace_session_start(self, session_id: str, by: str | None = None) -> None:
        """T1.1 (la-lead 22:15): mốc session_start trong trace chỉ khi phiên THẬT bật (Bắt đầu, hoặc hello của trang
        đang chạy phiên), kèm session_id của app và chế độ loa/tai nghe lúc đó. Không ghi lúc tạo VoiceSession."""
        sid = session_id if isinstance(session_id, str) and re.fullmatch(r'[\w-]{1,64}', session_id) else None
        self._trace_mark('session_start', session_id=sid, by=by if isinstance(by, str) else None,
                         half_duplex=self.half_duplex)

    def set_half_duplex(self, on: bool) -> None:
        """Đổi chế độ khi đang chạy, vd trang báo đã chuyển sang tai nghe (full-duplex) hoặc loa (half-duplex)."""
        self.half_duplex = on
        self._trace_mark('half_duplex', on=on)

    def set_stt_prompt(self, prompt: str | None) -> int:
        """Có hiệu lực từ speech_start kế tiếp; đoạn đang nói dở vẫn dùng prompt cũ. Trả profile_epoch mới."""
        self.epoch += 1
        if self.vad.in_speech:
            self.pending_prompt = (prompt,)
        else:
            self.prompt, self.pending_prompt, self.utt_epoch = prompt, None, self.epoch
        return self.epoch

    def cancel_preview(self, reason: str = 'user_stop') -> bool:
        """Hủy 'Nghe thử' đang chờ byte đầu hoặc đang phát. Chặn PCM của preview ngay khi gọi (không chờ task cancel
        chạy), rồi cancel(reason) như lượt thường. Trả True nếu có preview bị hủy."""
        st = self.preview_stream
        if st is None or st._result.done() or self._preview_cut is st:
            return False
        self._preview_cut = st
        self._spawn(st.cancel(reason))
        return True

    def preview(self, turn_id: int, engine: TtsEngine, text: str, send_control: Emit | None = None) -> SpeechStream:
        """T5.93 'Nghe thử': đọc một câu cố định bằng `engine` (VieNeu riêng, không tầng dự phòng), 0đ, không xin ngân
        sách, không gửi sự kiện tiền/notice cho brain. Đi qua state speaking như lượt trả lời để half_duplex vẫn chặn
        micro (không tự nghe lại tiếng mình). Nơi gọi đã kiểm state idle.
        Lúc chờ byte đầu state vẫn idle (không giả làm 'thinking'); người dùng nói thì _on_vad hủy preview đang chờ,
        và byte đến muộn không đưa state từ user_speaking sang speaking."""
        async def bo(_ev):
            pass

        def first_audio():
            if not st.cancelled and self._preview_cut is not st and self.state == 'idle':
                self._set_state('speaking')

        async def send_audio(a):
            if self._preview_cut is not st:
                await self.send_audio(a)
        self.turn = turn_id
        st = SpeechStream(turn_id, engine, self.cfg.tts, send_audio=send_audio,
                          send_control=send_control or self.send_control, emit=bo, on_first_audio=first_audio)
        self.stream = self.preview_stream = st
        self.streams[turn_id] = st
        while len(self.streams) > 8:
            self.streams.pop(next(iter(self.streams)))
        st.feed_sentence(text)
        st.end()
        self._spawn(self._after_speech(st))
        return st

    def speak(self, turn_id: int, prefetch: bool = False, budget: BudgetGate | None = None) -> SpeechStream:
        """prefetch=True: soạn sẵn ở nền (L-17), chưa phát, không đổi state; phát khi brain gọi promote().
        budget: sổ ngân sách riêng cho stream này (vd trần 20đ/lượt soạn sẵn, L-22); mặc định self.budget."""
        if self.stream and not self.stream._result.done():
            self._spawn(self.stream.cancel('superseded'))
        self.turn = turn_id
        st = SpeechStream(turn_id, self.engine, self.cfg.tts, send_audio=self.send_audio,
                          send_control=self.send_control, emit=self.emit,
                          budget=budget if budget is not None else self.budget,
                          on_first_audio=lambda: self._set_state('speaking'), prefetch=prefetch,
                          telemetry=self.speech_telemetry)
        self.stream = st
        self.streams[turn_id] = st
        while len(self.streams) > 8:
            self.streams.pop(next(iter(self.streams)))
        if self.state != 'user_speaking' and not prefetch:
            self._set_state('thinking')
        self._spawn(self._after_speech(st))
        return st

    def finish_control(self, turn_id: int) -> bool:
        """Lượt chỉ xác nhận bằng chữ (vd lệnh "im đi", "dừng"): brain không gọi speak(). Trả state thinking về idle.
        Không tạo speech, không gọi API. Trả False nếu lượt đó không còn là lượt hiện tại hoặc đang có stream."""
        if self.turn != turn_id or self.state != 'thinking':
            return False
        if self.stream and not self.stream._result.done() and self.stream.turn_id == turn_id:
            return False
        self._set_state('idle')
        return True

    async def commit(self, by: str = 'key') -> bool:
        """Gửi ngay (L-17): chốt lượt đang nói mà không chờ hết 5 s. Trả False nếu không có lượt nào đang mở."""
        ev = self.vad.force_end()
        if ev is None:
            return False
        await self._final(ev, self.vad_offset + ev.t_audio_ms * SR // 1000, by=by)
        return True

    async def on_client(self, msg: dict) -> None:
        t = msg.get('type')
        if t == 'turn_commit':
            await self.commit(msg.get('by', 'key'))
            return
        if t == 'tts_state':
            self._trace_mark('tts', state=msg.get('state'), turn=msg.get('turn'), seg=msg.get('seg'))
        if t == 'tts_state' and msg.get('turn') in self.streams:
            self.streams[msg['turn']].on_client(msg)
        elif t == 'tts_stop_timing' and msg.get('turn') in self.streams:
            # T5.48: mốc trang thật sự im sau tts_stop (app đã quy đổi sang giờ máy chủ); chỉ có khi đo
            self.streams[msg['turn']].on_stop_timing(msg)
            self._trace_mark('tts_stop_timing', turn=msg.get('turn'), seg=msg.get('seg'),
                             silent_ms=msg.get('silent_ms'), audible_silent_ms=msg.get('audible_silent_ms'),
                             method=msg.get('silent_method'))
        elif t == 'interrupt' and self.stream:
            await self.stream.cancel('user_stop')

    async def close(self) -> None:
        self._cancel_early()
        if self._trace:
            self._trace.close()
            self._trace = None
        if self.stream:
            await self.stream.cancel('superseded')
        for t in list(self._tasks):
            t.cancel()

    # ---------- bên trong ----------

    def _trace_prob(self, p: float, speaking: bool) -> None:
        """Một dòng mỗi khối 32 ms: chỉ số liệu, không audio, không chữ (cờ vad_trace_path, GĐ3)."""
        self._trace.write(f'{{"t_ms":{self._t_ms_at(self.vad_offset + self.vad.samples):.1f},"p":{p:.3f},'
                          f'"state":"{self.state}","turn":{self.turn if self.turn is not None else "null"}}}\n')

    def _trace_mark(self, kind: str, **kw) -> None:
        if self._trace:
            import json
            self._trace.write(json.dumps({'t_ms': round(_now_ms(), 1), 'mark': kind, **kw}) + '\n')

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
        msg = {'type': 'state', 'state': state, 'turn': self.turn, 't_ms': _now_ms()}
        pv = self.preview_stream
        if pv is not None and self.stream is pv and self.turn == pv.turn_id:
            msg['preview'] = True   # T5.93 V1: state của lượt 'Nghe thử' (speaking rồi idle); trang không coi là trả lời
        self._spawn(self.send_control(msg))

    def _t_ms_at(self, sample: int) -> float:
        """Quy vị trí mẫu trong luồng mic về t_ms của gói AUDIO_IN chứa nó."""
        best = None
        for start, t in self.packets:
            if start <= sample:
                best = (start, t)
            else:
                break
        if best is None:
            return self.last_end_ms if self.last_end_ms is not None else _now_ms()
        # Không mốc nào muộn hơn cuối gói mới nhất đã nhận (cùng đồng hồ với t_ms của trang): mốc không ở tương lai.
        t = best[1] + (sample - best[0]) * 1000 / SR
        return min(t, self.last_end_ms) if self.last_end_ms is not None else t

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
            self.partials = 0
            self.last_partial = None
            self.hint = None
            self._cancel_early()
            if self.pending_prompt is not None:
                self.prompt, self.pending_prompt = self.pending_prompt[0], None
            self.utt_epoch = self.epoch
            self.utt_turn = self.next_turn() if self.next_turn else self.utt_id
            self.utt_start_ms = self._t_ms_at(end_sample - cfg.min_speech_ms * SR // 1000)
            prev_state = self.state
            # loa có thể đang kêu: state speaking, hoặc còn trong đuôi vọng sau khi trang báo phát xong
            was_speaking = prev_state == 'speaking' or time.monotonic() < self.echo_until
            barge = self.state in ('thinking', 'speaking')
            # T5.93: 'Nghe thử' đang chờ byte đầu (state idle) cũng phải dừng khi người dùng nói
            preview_pending = self.stream is not None and self.stream is self.preview_stream
            if (barge or preview_pending) and self.stream and not self.stream._result.done():
                self._spawn(self.stream.cancel('barge_in'))
            else:
                self._drop_prefetch()
            self._trace_mark('speech_start', barge_in=barge, turn=self.utt_turn)
            self.turn = self.utt_turn
            self._set_state('user_speaking')
            await self.emit({'type': 'user.speech_start', 'utt_id': self.utt_id, 'turn': self.utt_turn,
                             't_mono_ns': ev.t_mono_ns,
                             'profile_epoch': self.utt_epoch, 'speech_start_ms': self.utt_start_ms,
                             'barge_in': barge, 'prev_state': prev_state, 'was_speaking': was_speaking})
        elif ev.kind == 'speech_hint':
            if self.cfg.vad.stt_hint_ms:
                self.hint = (self.utt_id, ev.voice_sample, self._spawn(self._stt(ev.audio, self.prompt)))
        elif ev.kind == 'speech_pause':
            self.revision += 1
            self._cancel_early()
            self.early_rev = self.revision
            san = self._take_hint(ev.voice_sample)
            self.early_from_hint = san is not None
            self.early = self._spawn(self._early_stt(self.utt_id, self.revision, ev.audio, ev.t_mono_ns, san))
            remaining = self.cfg.end_of_turn_silence_ms - self.cfg.vad.early_stt_ms
            await self.emit({'type': 'user.turn_pending', 'utt_id': self.utt_id, 'turn': self.utt_turn,
                             'revision': self.revision, 'remaining_ms': remaining,
                             'deadline_ms': self._t_ms_at(end_sample) + remaining})
        elif ev.kind == 'speech_settle':
            if self.cfg.speculative_stt and self.early is not None:
                lv = self.vad.last_voice * 1000 // SR
                end_ms = self._t_ms_at(self.vad_offset + self.vad.last_voice)
                end_mono = ev.t_mono_ns - (ev.t_audio_ms - lv) * 1_000_000
                self._spawn(self._maybe_partial(self.utt_id, self.revision, self.early, end_ms, end_mono))
        elif ev.kind == 'speech_resume':
            self.resumed_after = self.revision
            self._drop_prefetch()
            await self.emit({'type': 'user.speech_resume', 'utt_id': self.utt_id, 'turn': self.utt_turn,
                             'revision': self.revision,
                             't_mono_ns': ev.t_mono_ns})
        elif ev.kind == 'speech_end':
            await self._final(ev, end_sample)

    def _take_hint(self, voice_sample: int | None) -> asyncio.Task | None:
        """L-57: lấy STT tạm sớm nếu cùng đoạn nói và từ lúc đó chưa có tiếng mới (cùng voice_sample); luôn xoá hint."""
        h, self.hint = self.hint, None
        if h is None or h[0] != self.utt_id or voice_sample is None or h[1] != voice_sample:
            return None
        return h[2]

    def _drop_prefetch(self) -> None:
        """Người dùng nói tiếp: bỏ câu trả lời soạn sẵn chưa phát (brain cũng sẽ hủy; gọi lặp không sao)."""
        st = self.stream
        if st and not st.promoted and not st._result.done():
            self._spawn(st.cancel('superseded'))

    def _strip_commit_word(self, text: str) -> str | None:
        m = self.commit_re.search(text)
        return None if m is None else text[:m.start()].rstrip(' ,;:')

    async def _stt(self, audio, prompt) -> SttResult:
        """T5.18: STT không bao giờ làm dừng phiên. Lỗi/treo -> bỏ lượt ('stt_error'), báo, nạp lại model ở nền."""
        audio_ms = len(audio) * 1000 // SR
        if self._stt_reload is not None and not self._stt_reload.done():
            return SttResult('', audio_ms, 0, 0.0, 1.0, 0.0, 'stt_error')
        try:
            return await self.stt.transcribe(audio, prompt)
        except SttError as e:
            log.warning('stt lỗi kind=%s; nạp lại model', e.kind)
            await self.emit({'type': 'voice.error', 'stage': 'stt', 'code': 'stt_failed', 'kind': e.kind})
            await self.emit({'type': 'voice.notice', 'code': 'stt_recovering', 'kind': e.kind})
            if self._stt_reload is None or self._stt_reload.done():
                self._stt_reload = self._spawn(self._reload_stt())
            return SttResult('', audio_ms, 0, 0.0, 1.0, 0.0, 'stt_error')

    async def _reload_stt(self) -> None:
        attempt = 0
        while True:
            await asyncio.sleep(STT_RELOAD_BACKOFF_S[min(attempt, len(STT_RELOAD_BACKOFF_S) - 1)])
            attempt += 1
            try:
                ct = await asyncio.to_thread(self.stt.reload_sync)   # thread riêng, không dùng pool có thể đang kẹt
            except Exception as e:  # noqa: BLE001
                log.warning('nạp lại Whisper lỗi (%s), lần %d; thử lại sau', type(e).__name__, attempt)
                await self.emit({'type': 'voice.error', 'stage': 'stt', 'code': 'stt_unavailable',
                                 'kind': getattr(e, 'kind', 'other'), 'attempt': attempt})
                continue
            log.warning('đã nạp lại Whisper (compute_type=%s) sau %d lần', ct, attempt)
            await self.emit({'type': 'voice.notice', 'code': 'stt_recovered', 'compute_type': ct})
            return

    async def _early_stt(self, utt_id: int, rev: int, audio, t_mono_ns: int,
                         san: asyncio.Task | None = None) -> SttResult:
        r = None
        if san is not None:          # L-57: STT tạm sớm của cùng audio có giọng (chỉ khác đuôi im lặng)
            try:
                r = await san
            except asyncio.CancelledError:
                if _dang_bi_huy():   # chính task này bị huỷ (_cancel_early): không chạy STT mới, không phát preview
                    raise
                r = None             # chỉ hint bị huỷ: chạy STT như thường
        if r is None:
            r = await self._stt(audio, self.prompt)
        if r.rejected is None and utt_id == self.utt_id and rev > self.resumed_after:
            stripped = self._strip_commit_word(r.text)
            if stripped is not None and self.vad.in_speech:
                # "… xong." ở cuối: gửi ngay với câu đã bỏ từ đó (L-17).
                ev = self.vad.force_end()
                if ev is not None:
                    self.early = None   # đang chạy trong chính task này, _final không được chờ nó
                    r.text = stripped
                    await self._final(ev, self.vad_offset + ev.t_audio_ms * SR // 1000, by='voice_word', result=r)
                    return r
            await self.emit({'type': 'user.transcript_preview', 'utt_id': utt_id, 'turn': self.utt_turn,
                             'revision': rev, 'text': r.text})
        return r

    async def _maybe_partial(self, utt_id: int, rev: int, early: asyncio.Task, speech_end_ms: float,
                             speech_end_mono_ns: int) -> None:
        """L-22: chỉ mở bản soạn mới khi đã ngừng ≥ settle_ms, chữ khác bản trước, và chưa quá số bản mỗi lượt."""
        try:
            r = await asyncio.shield(early)
        except asyncio.CancelledError:
            return
        if (r.rejected or utt_id != self.utt_id or rev != self.revision or rev <= self.resumed_after
                or not self.vad.in_speech or self.partials >= self.cfg.max_partials_per_turn):
            return
        words = normalize(r.text)
        if self.last_partial and self.last_partial[1] == words:
            return
        self.partials += 1
        self.last_partial = (rev, words)
        await self.emit({'type': 'user.utterance_partial', 'utt_id': utt_id, 'turn': self.utt_turn, 'revision': rev,
                         'text': r.text, 'profile_epoch': self.utt_epoch, 't_mono_ns': time.monotonic_ns(),
                         'speech_end_ms': speech_end_ms, 'speech_end_mono_ns': speech_end_mono_ns})

    async def _final(self, ev: VadEvent, end_sample: int, by: str = 'silence',
                     result: SttResult | None = None) -> None:
        """Chốt lượt. by: 'silence' (hết end_of_turn_silence_ms) | 'key' (phím trên trang) | 'voice_word' | 'max_len'."""
        utt_id = self.utt_id
        record_turn = self.utt_turn
        last_voice = ev.last_voice_ms if ev.last_voice_ms is not None else ev.t_audio_ms
        speech_end_ms = self._t_ms_at(self.vad_offset + last_voice * SR // 1000)   # L-01: khung có giọng cuối
        turn_final_ms = self._t_ms_at(end_sample)                                   # L-21: mốc tính độ trễ
        # Gói đến dồn và trang chưa gửi t_ms thì quy đổi không đơn điệu; giữ thứ tự speech_end ≤ turn_final ≤ bây giờ.
        speech_end_ms = min(speech_end_ms, turn_final_ms)
        speech_end_mono = ev.t_mono_ns - (ev.t_audio_ms - last_voice) * 1_000_000
        if ev.forced:
            by = 'max_len'
        from_rev = None
        r = result
        commit_ms = _now_ms()
        source = 'given' if r is not None else 'full'
        early = self.early
        early_busy = early is not None and not early.done()   # T5.68: Whisper đang chạy bản tạm lúc chốt
        hint_used = early is not None and self.early_from_hint
        if r is None and early is not None and not ev.forced and self._may_reuse_early(ev, by):
            try:
                r = await early         # audio sau bản tạm chỉ là im lặng (hoặc tiếng rất ngắn): dùng lại kết quả
                source = 'early' if self.early_rev > self.resumed_after else 'early_short_tail'
            except asyncio.CancelledError:
                r = None
        elif r is None and early is None and not ev.forced:
            # L-57: chốt (Enter / "xong") sau STT tạm sớm nhưng trước speech_pause, chưa có tiếng mới: dùng lại nó
            san = self._take_hint(ev.voice_sample)
            if san is not None:
                try:
                    r = await san
                    source, hint_used = 'hint', True
                except asyncio.CancelledError:
                    if _dang_bi_huy():
                        raise
                    r = None
        self.hint = None
        self.early = None
        if r is None:
            r = await self._stt(ev.audio, self.prompt)
        stt_done_ms = _now_ms()
        if r.rejected is None and self.last_partial and normalize(r.text) == self.last_partial[1]:
            from_rev = self.last_partial[0]   # brain được promote bản soạn sẵn của revision này
        base = {'utt_id': utt_id, 'turn': self.utt_turn, 'profile_epoch': self.utt_epoch, 'commit_by': by,
                'audio_ms': r.audio_ms, 'stt_ms': r.stt_ms,
                'speech_start_ms': self.utt_start_ms, 'speech_end_ms': speech_end_ms,
                'speech_end_mono_ns': speech_end_mono, 'turn_final_ms': turn_final_ms,
                'turn_final_mono_ns': ev.t_mono_ns, 'stt_done_ms': stt_done_ms,
                # T5.68: kết quả STT lấy từ đâu và phải chờ bao lâu sau khi chốt (đo, không đổi hành vi)
                'stt_source': source, 'stt_wait_ms': round(stt_done_ms - commit_ms, 1),
                'stt_early_busy_at_commit': early_busy, 'voice_after_pause_ms': ev.voice_after_pause_ms}
        if getattr(getattr(self.stt, 'cfg', None), 'shared_lock', False):   # chỉ khi bật khoá STT chung
            base['stt_lock_wait_ms'] = r.lock_wait_ms
        if self.cfg.vad.stt_hint_ms:   # L-57: chỉ có khi bật cờ, tắt cờ thì sự kiện y như cũ
            base['stt_hint_used'] = bool(hint_used and r is not None and source in ('early', 'early_short_tail', 'hint'))
        # T5.27 (M3): mốc kết quả STT trong trace; chữ CHỈ có khi bật log_text (buổi đo, câu mẫu)
        self._trace_mark('utterance', utt_id=utt_id, turn=self.utt_turn, speech_start_ms=self.utt_start_ms,
                         rejected=r.rejected, commit_by=by, stt_source=source, stt_wait_ms=base['stt_wait_ms'],
                         stt_early_busy_at_commit=early_busy, voice_after_pause_ms=ev.voice_after_pause_ms, **({'text': r.text} if self.cfg.log_text and not r.rejected else {}))
        if self.record_utterance is not None:
            try:
                await self.record_utterance(ev.audio, {
                    'turn': record_turn, 'commit_by': by, 'stt_source': source, 'reason': r.rejected,
                    'stt_audio_ms': r.audio_ms, 'avg_logprob': r.avg_logprob,
                    'no_speech_prob': r.no_speech_prob, 'compression_ratio': r.compression_ratio})
            except Exception:  # ghi âm đo hỏng không được chặn STT/wire; không log text/lỗi gốc
                log.warning('cap_recording_write_failed')
        if r.rejected:
            if self.state == 'user_speaking':
                self._set_state('idle')
            await self.emit({'type': 'user.utterance_rejected', 'reason': r.rejected,
                             'stt_diagnostics': rejection_diagnostics(r, self.cfg.stt), **base})
            return
        if self.state == 'user_speaking':
            self._set_state('thinking')
        await self.emit({'type': 'user.utterance', 'text': r.text, 'from_partial_revision': from_rev,
                         'avg_logprob': r.avg_logprob, 'utterance_emitted_ms': _now_ms(), **base})

    def _may_reuse_early(self, ev: VadEvent, by: str) -> bool:
        """T5.68: được dùng bản STT tạm (audio tới speech_pause gần nhất) làm kết quả chốt không?
        - Không có tiếng mới từ lúc ngừng (không speech_resume sau revision của bản tạm): luôn được, như trước.
        - Đã có speech_resume: chỉ khi chốt bằng phím, bật cờ commit_reuse_tail_voice_ms (mặc định tắt) và phần có
          tiếng sau bản tạm ≤ ngưỡng đó. STT riêng phần đuôi không rẻ hơn chạy lại cả câu (Whisper luôn đệm 30 s,
          ~476 ms + 3,4 ms mỗi giây audio), nên ngoài hai trường hợp này là chạy lại cả câu."""
        if self.early_rev > self.resumed_after:
            return True
        lim = self.cfg.commit_reuse_tail_voice_ms
        tail = ev.voice_after_pause_ms
        return by == 'key' and lim > 0 and tail is not None and tail <= lim

    async def _after_speech(self, st: SpeechStream) -> None:
        await st.done()
        if st.any_audio:
            self.echo_until = time.monotonic() + self.cfg.echo_tail_ms / 1000
        if self.stream is st and self.state in ('thinking', 'speaking'):
            self._set_state('idle')
