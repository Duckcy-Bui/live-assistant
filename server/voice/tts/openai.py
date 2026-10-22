"""Engine TTS kiểu OpenAI qua ShopAIKey: POST /v1/audio/speech, response_format=pcm (s16le 24 kHz mono).

Dùng cho gpt-4o-mini-tts, tts-1, tts-1-hd. Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import httpx

from ..config import TtsConfig
from .base import SAMPLE_RATE, VND_PER_USD, KeyProvider, TtsError, read_shop_key

# USD / 1M đơn vị, theo https://api.shopaikey.com/pricing (đã gồm hệ số nhóm, 22/10/2026).
PRICE_PER_CHAR = {'tts-1': 18.0, 'tts-1-1106': 18.0, 'tts-1-hd': 36.0, 'tts-1-hd-1106': 36.0}
GPT4O_MINI_TTS_IN = 0.72      # token chữ vào
GPT4O_MINI_TTS_OUT = 14.4     # token audio ra, ~1250 token/phút
AUDIO_TOKENS_PER_MIN = 1250


class OpenAiTts:
    name = 'openai'
    sample_rate = SAMPLE_RATE

    def __init__(self, cfg: TtsConfig, *, key_provider: KeyProvider | None = None,
                 client: httpx.AsyncClient | None = None):
        self.cfg = cfg
        self.key_provider = key_provider or (lambda: read_shop_key(cfg.key_path))
        self.client = client or httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0))

    def _body(self, text: str) -> dict:
        body = {'model': self.cfg.model, 'input': text, 'voice': self.cfg.voice, 'response_format': 'pcm'}
        if self.cfg.model.startswith('gpt-4o') and self.cfg.instructions:
            body['instructions'] = self.cfg.instructions
        return body

    async def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        if meta is not None:
            meta.update(engine=self.name, model=self.cfg.model)
        headers = {'Authorization': 'Bearer ' + self.key_provider(), 'content-type': 'application/json'}
        url = self.cfg.base_url.rstrip('/') + '/v1/audio/speech'
        try:
            async with self.client.stream('POST', url, json=self._body(text), headers=headers) as r:
                if r.status_code != 200:
                    detail = (await r.aread())[:200].decode('utf-8', 'replace')
                    raise TtsError(f'{self.cfg.model}: HTTP {r.status_code} {detail}', status=r.status_code,
                                   retryable=r.status_code not in (401, 403))
                ctype = r.headers.get('content-type', '')
                if 'json' in ctype or 'text/' in ctype:
                    detail = (await r.aread())[:200].decode('utf-8', 'replace')
                    raise TtsError(f'{self.cfg.model}: không phải audio ({ctype}): {detail}', kind='not_audio')
                it = r.aiter_bytes()
                carry = b''
                first = True
                while True:
                    try:
                        if first:
                            chunk = await asyncio.wait_for(anext(it), self.cfg.timeout_s)
                        else:
                            chunk = await anext(it)
                    except StopAsyncIteration:
                        break
                    except asyncio.TimeoutError:
                        raise TtsError(f'{self.cfg.model}: quá {self.cfg.timeout_s}s chưa có byte đầu', kind='timeout_first_byte') from None
                    first = False
                    data = carry + chunk
                    cut = len(data) - len(data) % 2
                    carry = data[cut:]
                    if cut:
                        yield data[:cut]
        except httpx.TimeoutException as e:
            raise TtsError(f'{self.cfg.model}: timeout ({type(e).__name__})', kind='timeout') from None
        except httpx.TransportError as e:
            raise TtsError(f'{self.cfg.model}: lỗi mạng ({type(e).__name__})', kind='network') from None

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None) -> float:
        m = self.cfg.model
        if m in PRICE_PER_CHAR:
            usd = len(text) * PRICE_PER_CHAR[m] / 1e6
        else:
            usd = (len(text) / 3 * GPT4O_MINI_TTS_IN
                   + audio_ms / 60000 * AUDIO_TOKENS_PER_MIN * GPT4O_MINI_TTS_OUT) / 1e6
        return usd * VND_PER_USD
