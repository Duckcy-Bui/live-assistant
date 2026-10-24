"""VAD streaming bằng Silero v6 (bản ONNX có sẵn trong faster-whisper), chạy trên CPU.

Nhận PCM s16le 16 kHz độ dài bất kỳ; xử lý theo khối 512 mẫu (32 ms) + 64 mẫu ngữ cảnh, giữ state h/c.
Sự kiện: speech_start, speech_pause (im lặng early_stt_ms), speech_resume, speech_end (im lặng end_silence_ms
hoặc đoạn nói chạm max_utterance_s). speech_pause và speech_end kèm audio của đoạn nói (float32 16 kHz).
L-57 (cờ stt_hint_ms, mặc định 0 = tắt): speech_hint (im lặng stt_hint_ms < early_stt_ms, kèm audio) — mỗi lần im
lặng tối đa một lần, có tiếng lại thì được phát lại ở lần im sau. Tắt cờ thì không phát, các sự kiện khác không đổi.

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

import numpy as np

from .config import VadConfig

SR = 16000
CHUNK = 512
CTX = 64
CHUNK_MS = CHUNK * 1000 // SR  # 32

EventKind = Literal['speech_start', 'speech_hint', 'speech_pause', 'speech_settle', 'speech_resume', 'speech_end']


@dataclass
class VadEvent:
    kind: EventKind
    t_audio_ms: int                 # vị trí cuối khối gây ra sự kiện, tính từ đầu luồng (hoặc từ reset)
    t_mono_ns: int                  # time.monotonic_ns() lúc phát hiện
    audio: np.ndarray | None = None  # float32 16 kHz, chỉ có ở speech_pause / speech_end
    forced: bool = False            # speech_end do chạm max_utterance_s
    committed: bool = False         # speech_end do người dùng gửi ngay (force_end)
    last_voice_ms: int | None = None  # cuối khối có giọng cuối cùng (L-01), chỉ có ở speech_end
    # T5.68: ms có tiếng (khối p ≥ neg_threshold) sau speech_pause gần nhất, tức sau audio của STT tạm; None = chưa có
    # speech_pause nào trong đoạn này. Chỉ có ở speech_end.
    voice_after_pause_ms: int | None = None
    # L-57: số mẫu ở cuối khối có giọng gần nhất lúc phát (speech_hint / speech_pause): cùng số = không có tiếng mới
    voice_sample: int | None = None


@lru_cache(maxsize=1)
def _session():
    import faster_whisper
    import onnxruntime
    path = Path(faster_whisper.__file__).parent / 'assets/silero_vad_v6.onnx'
    opts = onnxruntime.SessionOptions()
    opts.inter_op_num_threads = 1
    opts.intra_op_num_threads = 1
    opts.log_severity_level = 4
    return onnxruntime.InferenceSession(str(path), providers=['CPUExecutionProvider'], sess_options=opts)


class StreamingVad:
    def __init__(self, cfg: VadConfig | None = None, on_prob=None, model: bool = True):
        """on_prob(p, speaking): gọi với xác suất của mỗi khối 32 ms (để ghi trace). model=False: chỉ dùng replay()."""
        self.cfg = cfg or VadConfig()
        self.sess = _session() if model else None
        self.on_prob = on_prob
        self.speaking = False   # trợ lý đang nói: cần tiếng dài hơn mới tính là bắt đầu (chống tiếng vọng)
        self.reset()

    def reset(self) -> None:
        """Về trạng thái ban đầu: bỏ đoạn đang nói dở, đặt lại state model và đồng hồ luồng."""
        self.h = np.zeros((1, 1, 128), np.float32)
        self.c = np.zeros((1, 1, 128), np.float32)
        self.ctx = np.zeros(CTX, np.float32)
        self.pending = np.zeros(0, np.float32)
        self.odd_byte = b''
        self.samples = 0            # số mẫu đã xử lý
        self.in_speech = False
        self.paused = False         # đã phát speech_pause trong đoạn im lặng hiện tại
        self.settled = False        # đã phát speech_settle trong đoạn im lặng hiện tại
        self.hinted = False         # L-57: đã phát speech_hint trong đoạn im lặng hiện tại
        self.run_sp = 0
        self.run_sil = 0
        self.pre: list[np.ndarray] = []   # vài khối gần nhất trước khi bắt đầu nói
        self.utt: list[np.ndarray] = []   # audio của đoạn đang nói
        self.last_voice = 0               # số mẫu tại cuối khối có giọng gần nhất
        self.after_pause: int | None = None   # T5.68: số khối có tiếng từ speech_pause gần nhất (None: chưa ngừng)

    def set_speaking(self, on: bool) -> None:
        self.speaking = on

    def prob(self, chunk: np.ndarray) -> float:
        x = np.concatenate([self.ctx, chunk])[None, :]
        out, self.h, self.c = self.sess.run(None, {'input': x, 'h': self.h, 'c': self.c})
        self.ctx = chunk[-CTX:]
        return float(out.reshape(-1)[0])

    def push(self, pcm16: bytes) -> list[VadEvent]:
        data = self.odd_byte + pcm16
        if len(data) % 2:
            data, self.odd_byte = data[:-1], data[-1:]
        else:
            self.odd_byte = b''
        x = np.frombuffer(data, '<i2').astype(np.float32) / 32768.0
        buf = np.concatenate([self.pending, x]) if len(self.pending) else x
        n = len(buf) // CHUNK * CHUNK
        self.pending = buf[n:].copy()
        events: list[VadEvent] = []
        for i in range(0, n, CHUNK):
            ev = self._step(buf[i:i + CHUNK])
            if ev:
                events.append(ev)
        return events

    def _audio(self) -> np.ndarray:
        return np.concatenate(self.utt) if self.utt else np.zeros(0, np.float32)

    def _event(self, kind: EventKind, with_audio=False, forced=False) -> VadEvent:
        return VadEvent(kind, self.samples * 1000 // SR, time.monotonic_ns(),
                        self._audio() if with_audio else None, forced)

    def _step(self, chunk: np.ndarray) -> VadEvent | None:
        p = self.prob(chunk)
        if self.on_prob:
            self.on_prob(p, self.speaking)
        return self.decide(p, chunk)

    def replay(self, p: float) -> VadEvent | None:
        """Chạy bộ máy trạng thái với một xác suất có sẵn (không có audio). Dùng để quét ngưỡng từ trace."""
        return self.decide(p, None)

    def decide(self, p: float, chunk: np.ndarray | None) -> VadEvent | None:
        cfg = self.cfg
        self.samples += CHUNK
        if chunk is None:
            chunk = np.zeros(0, np.float32)
        if not self.in_speech:
            self.pre.append(chunk)
            min_sp = cfg.min_speech_ms_while_speaking if self.speaking else cfg.min_speech_ms
            th = cfg.threshold_while_speaking if (self.speaking and cfg.threshold_while_speaking) else cfg.threshold
            keep = (min_sp + cfg.pre_roll_ms) // CHUNK_MS + 1
            del self.pre[:-keep]
            # Trễ hai ngưỡng như lúc kết thúc: khối nằm giữa neg_threshold và threshold không đặt lại bộ đếm.
            if p >= th:
                self.run_sp += 1
            elif p < cfg.neg_threshold:
                self.run_sp = 0
            if self.run_sp >= max(1, round(min_sp / CHUNK_MS)):
                self.in_speech, self.run_sil, self.paused, self.settled, self.hinted = True, 0, False, False, False
                self.utt, self.pre = self.pre, []
                self.last_voice = self.samples
                self.after_pause = None
                return self._event('speech_start')
            return None

        self.utt.append(chunk)
        if self.after_pause is not None and p >= cfg.neg_threshold:
            self.after_pause += 1      # đếm rộng: cả khối lưng chừng (giữa hai ngưỡng) cũng coi là có tiếng
        if p < cfg.neg_threshold:
            self.run_sil += 1
        elif p >= cfg.threshold:
            self.run_sil = 0
            self.last_voice = self.samples
            self.hinted = False
        # Giữa neg_threshold và threshold: vẫn tính là đang nói nhưng không đặt lại đếm im lặng.
        if self.paused and p >= cfg.threshold:
            self.paused = self.settled = False
            return self._event('speech_resume')
        sil_ms = self.run_sil * CHUNK_MS
        if sil_ms >= cfg.end_silence_ms:
            return self._end()
        if cfg.max_utterance_s and len(self.utt) * CHUNK >= cfg.max_utterance_s * SR:
            return self._end(forced=True)
        if cfg.stt_hint_ms > 0 and not self.paused and not self.hinted and cfg.stt_hint_ms <= sil_ms < cfg.early_stt_ms:
            self.hinted = True
            ev = self._event('speech_hint', with_audio=True)
            ev.voice_sample = self.last_voice
            return ev
        if not self.paused and sil_ms >= cfg.early_stt_ms:
            self.paused = True
            self.after_pause = 0
            ev = self._event('speech_pause', with_audio=True)
            ev.voice_sample = self.last_voice
            return ev
        if self.paused and not self.settled and sil_ms >= cfg.settle_ms:
            self.settled = True
            return self._event('speech_settle')
        return None

    def force_end(self) -> VadEvent | None:
        """Gửi ngay (L-17): chốt đoạn đang nói lúc này. Không có đoạn nào thì trả None."""
        if not self.in_speech:
            return None
        ev = self._end()
        ev.committed = True
        return ev

    def _end(self, forced=False) -> VadEvent:
        ev = self._event('speech_end', with_audio=True, forced=forced)
        ev.last_voice_ms = self.last_voice * 1000 // SR
        ev.voice_sample = self.last_voice
        ev.voice_after_pause_ms = None if self.after_pause is None else self.after_pause * CHUNK_MS
        self.after_pause = None
        self.in_speech, self.run_sp, self.run_sil, self.paused, self.settled, self.hinted = False, 0, 0, False, False, False
        self.utt = []
        return ev
