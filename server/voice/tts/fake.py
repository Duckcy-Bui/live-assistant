"""Engine TTS giả cho test: không gọi mạng, sinh sóng sin nhỏ có độ dài theo số ký tự."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import numpy as np

from .base import SAMPLE_RATE, TtsError


class FakeTts:
    name = 'fake'
    sample_rate = SAMPLE_RATE

    def __init__(self, *, ms_per_char: float = 66.0, first_byte_s: float = 0.0, chunk_ms: int = 100,
                 fail: str | None = None, fail_status: int = 500):
        """fail: None | 'before_first' (lỗi trước byte đầu) | 'after_first' (lỗi sau chunk đầu) | 'hang' (treo)."""
        self.ms_per_char = ms_per_char
        self.first_byte_s = first_byte_s
        self.chunk_ms = chunk_ms
        self.fail = fail
        self.fail_status = fail_status
        self.calls: list[str] = []

    def audio_ms(self, text: str) -> int:
        return int(len(text) * self.ms_per_char)

    async def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        self.calls.append(text)
        if meta is not None:
            meta.update(engine=self.name, model='fake')
        if self.fail == 'hang':
            await asyncio.sleep(3600)
        if self.first_byte_s:
            await asyncio.sleep(self.first_byte_s)
        if self.fail == 'before_first':
            raise TtsError('fake lỗi trước byte đầu', status=self.fail_status)
        n = self.audio_ms(text) * self.sample_rate // 1000
        t = np.arange(n) / self.sample_rate
        pcm = (0.1 * np.sin(2 * np.pi * 220 * t) * 32767).astype('<i2').tobytes()
        step = self.chunk_ms * self.sample_rate // 1000 * 2
        for i in range(0, len(pcm), step):
            yield pcm[i:i + step]
            if self.fail == 'after_first':
                raise TtsError('fake lỗi giữa chừng', status=self.fail_status)
            await asyncio.sleep(0)

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None) -> float:
        return 0.0
