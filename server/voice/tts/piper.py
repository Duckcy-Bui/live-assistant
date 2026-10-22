"""Engine TTS cục bộ Piper (tầng dự phòng cuối theo L-12). Chạy trên CPU, không gửi gì ra ngoài, chi phí 0.

Giọng mặc định: vi_VN-vais1000-medium (22.050 Hz, đổi sang 24.000 Hz cho khớp TTS_OUT).
- Thư viện: piper-tts 1.8.0, license GPL-3.0-or-later (https://github.com/OHF-Voice/piper1-gpl).
- Model: https://huggingface.co/rhasspy/piper-voices/tree/main/vi/vi_VN/vais1000/medium
  Dữ liệu VAIS-1000, license CC BY 4.0 (https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus).
- Tải: .venv/bin/python -m piper.download_voices --download-dir ~/.cache/piper vi_VN-vais1000-medium
Không dùng vi_VN-25hours_single-low / vi_VN-vivos-x_low: espeak-ng của piper 1.8 sinh ký hiệu thanh điệu
mà hai model này không có trong bảng âm vị, nên mất thanh (đo 22/10: Whisper nghe lại WER 0,57 / 0,74).

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
import os
import threading
from collections.abc import AsyncIterator
from functools import lru_cache

import numpy as np

from ..config import TtsConfig
from .base import SAMPLE_RATE, TtsError

DEFAULT_DIR = '~/.cache/piper'
_lock = threading.Lock()


@lru_cache(maxsize=4)
def _load(path: str):
    from piper import PiperVoice
    return PiperVoice.load(path)


def resample_int16(pcm: bytes, src: int, dst: int = SAMPLE_RATE) -> bytes:
    if src == dst or not pcm:
        return pcm
    x = np.frombuffer(pcm, '<i2').astype(np.float32)
    n = int(len(x) * dst / src)
    y = np.interp(np.arange(n) * (src / dst), np.arange(len(x)), x)
    return np.clip(np.round(y), -32768, 32767).astype('<i2').tobytes()


class PiperTts:
    cancel_billing = 'free'   # chạy trong máy: huỷ lúc nào cũng 0đ
    name = 'piper'
    sample_rate = SAMPLE_RATE

    def __init__(self, cfg: TtsConfig, **_):
        self.cfg = cfg
        voice = cfg.model or 'vi_VN-vais1000-medium'
        self.path = os.path.join(os.path.expanduser(cfg.local_dir or DEFAULT_DIR), f'{voice}.onnx')

    def _synth_sync(self, text: str) -> bytes:
        if self.cfg.piper_lexicon:
            from .piper_lexicon import apply
            text = apply(text)
        if not os.path.exists(self.path):
            raise TtsError(f'piper: chưa tải model {self.path}', retryable=False, kind='config')
        with _lock:   # một model ONNX dùng chung; Piper rất nhanh nên khoá đơn giản là đủ
            voice = _load(self.path)
            parts, rate = [], None
            for ch in voice.synthesize(text):
                parts.append(ch.audio_int16_bytes)
                rate = ch.sample_rate
        return resample_int16(b''.join(parts), rate or SAMPLE_RATE)

    async def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        if meta is not None:
            meta.update(engine=self.name, model=os.path.basename(self.path)[:-5], cost_final=True)
        pcm = await asyncio.to_thread(self._synth_sync, text)
        if not pcm:
            raise TtsError('piper: không có audio', kind='no_audio')
        step = SAMPLE_RATE // 10 * 2
        for i in range(0, len(pcm), step):
            yield pcm[i:i + step]

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None) -> float:
        return 0.0
