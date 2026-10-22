"""Engine Gemini TTS qua ShopAIKey (kiểu gọi gốc của Gemini):
POST /v1beta/models/<model>:streamGenerateContent?alt=sse, header x-goog-api-key.
Mỗi sự kiện SSE có inlineData base64 PCM s16le 24 kHz; usageMetadata dùng để tính chi phí 'final'.

Tầng dự phòng thứ hai theo L-12. Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
import base64
import json
from collections.abc import AsyncIterator

import httpx

from ..config import TtsConfig
from .base import SAMPLE_RATE, KeyProvider, TtsError, read_shop_key, usd_to_vnd

# USD / 1M token (vào, ra), theo https://api.shopaikey.com/pricing nhóm gemini (hệ số 1,5), 22/10/2026.
PRICE = {
    'gemini-2.5-flash-preview-tts': (3.0, 52.5),
    'gemini-3.1-flash-tts-preview': (4.5, 75.0),
    'gemini-2.5-pro-preview-tts': (6.0, 97.5),
}
AUDIO_TOKENS_PER_S = 25


class GeminiTts:
    name = 'gemini'
    sample_rate = SAMPLE_RATE
    sends_text_out = True    # T5.23

    def __init__(self, cfg: TtsConfig, *, key_provider: KeyProvider | None = None,
                 client: httpx.AsyncClient | None = None):
        self.cfg = cfg
        self.key_provider = key_provider or (lambda: read_shop_key(cfg.key_path))
        self.client = client or httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0))

    def _body(self, text: str) -> dict:
        return {'contents': [{'parts': [{'text': text}]}],
                'generationConfig': {'responseModalities': ['AUDIO'],
                                     'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig':
                                                                      {'voiceName': self.cfg.voice}}}}}

    async def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        if meta is not None:
            meta.update(engine=self.name, model=self.cfg.model)
        url = f'{self.cfg.base_url.rstrip("/")}/v1beta/models/{self.cfg.model}:streamGenerateContent?alt=sse'
        headers = {'x-goog-api-key': self.key_provider(), 'content-type': 'application/json'}
        got = False
        try:
            async with self.client.stream('POST', url, json=self._body(text), headers=headers) as r:
                if r.status_code != 200:
                    detail = (await r.aread())[:200].decode('utf-8', 'replace')
                    raise TtsError(f'{self.cfg.model}: HTTP {r.status_code} {detail}', status=r.status_code,
                                   retryable=r.status_code not in (401, 403))
                lines = r.aiter_lines()
                carry = b''
                while True:
                    try:
                        line = await (asyncio.wait_for(anext(lines), self.cfg.timeout_s) if not got
                                      else anext(lines))
                    except StopAsyncIteration:
                        break
                    except asyncio.TimeoutError:
                        raise TtsError(f'{self.cfg.model}: quá {self.cfg.timeout_s}s chưa có byte đầu', kind='timeout_first_byte') from None
                    line = line.strip()
                    if not line.startswith('data:'):
                        continue
                    try:
                        ev = json.loads(line[5:].strip() or '{}')
                    except json.JSONDecodeError:
                        continue
                    if 'error' in ev:
                        msg = str(ev['error'].get('message', ev['error']) if isinstance(ev['error'], dict)
                                  else ev['error'])[:200]
                        raise TtsError(f'{self.cfg.model}: {msg}', kind='upstream')
                    if ev.get('usageMetadata') and meta is not None:
                        meta['usage'] = ev['usageMetadata']
                    for c in ev.get('candidates', []):
                        for part in c.get('content', {}).get('parts', []):
                            d = part.get('inlineData')
                            if not (d and d.get('data')):
                                continue
                            mime = d.get('mimeType', '')
                            if 'rate=' in mime and int(mime.split('rate=')[1].split(';')[0]) != SAMPLE_RATE:
                                raise TtsError(f'{self.cfg.model}: tần số lạ {mime}', retryable=False, kind='config')
                            data = carry + base64.b64decode(d['data'])
                            cut = len(data) - len(data) % 2
                            carry = data[cut:]
                            if cut:
                                got = True
                                yield data[:cut]
        except httpx.TimeoutException as e:
            raise TtsError(f'{self.cfg.model}: timeout ({type(e).__name__})', kind='timeout') from None
        except httpx.TransportError as e:
            raise TtsError(f'{self.cfg.model}: lỗi mạng ({type(e).__name__})', kind='network') from None
        if not got:
            raise TtsError(f'{self.cfg.model}: không có audio trong phản hồi', kind='no_audio')

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None) -> float:
        pin, pout = PRICE.get(self.cfg.model, PRICE['gemini-3.1-flash-tts-preview'])
        if usage:
            tin = usage.get('promptTokenCount', 0)
            tout = usage.get('candidatesTokenCount', 0)
        else:
            tin, tout = len(text) // 3, audio_ms / 1000 * AUDIO_TOKENS_PER_S
        return usd_to_vnd((tin * pin + tout * pout) / 1e6)
