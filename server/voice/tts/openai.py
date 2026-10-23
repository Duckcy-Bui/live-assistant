"""Engine TTS kiểu OpenAI qua ShopAIKey: POST /v1/audio/speech, response_format=pcm (s16le 24 kHz mono).

Dùng cho gpt-4o-mini-tts, tts-1, tts-1-hd. Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import httpx

from ..config import TtsConfig
from .base import SAMPLE_RATE, KeyProvider, TtsError, read_shop_key, usd_to_vnd

# USD / 1M đơn vị, theo https://api.shopaikey.com/pricing (đã gồm hệ số nhóm, 22/10/2026).
PRICE_PER_CHAR = {'tts-1': 18.0, 'tts-1-1106': 18.0, 'tts-1-hd': 36.0, 'tts-1-hd-1106': 36.0}
GPT4O_MINI_TTS_IN = 0.72      # token chữ vào
GPT4O_MINI_TTS_OUT = 14.4     # token audio ra
# Hiệu chỉnh T4.22 theo số shop tính thật (voice.md mục 10, 22/10 21:16): 3 câu đọc hết ứng với 22,0–25,3 token/s.
# Chọn 23,5 token/s để sai số lớn nhất ±7% (trước đây 1250 token/phút, thấp hơn shop 6–19%).
AUDIO_TOKENS_PER_MIN = 1410
# Ước thời lượng câu khi không có audio (request bị huỷ/lỗi): giọng coral, trung vị 30 câu g2 = 70 ms/ký tự.
MS_PER_CHAR = 70
# T4.93b (TẠM, chờ đối soát ở lần đo H): giá trên là giá niêm yết của nhóm `cheap` (hệ số 1,2), nhóm duy nhất có
# gpt-4o-mini-tts trong /pricing (a42d372c). Key live-assistant.key đã sang nhóm `claude_code_max` (hệ số 2); shop vẫn
# phục vụ coral nhưng 1 request đo 23/10 09:07 bị tính 1,937đ cho 1,25 s, gấp ~1,4 lần ước tính cũ. Giả thuyết khớp
# nhất: tính theo hệ số nhóm của key (2) thay cho 1,2. Nhân 2/1,2 để ước tính không bao giờ thấp hơn thực tế.
SHOP_GROUP_FACTOR = 2.0 / 1.2


class OpenAiTts:
    name = 'openai'
    sample_rate = SAMPLE_RATE
    # T4.22: shop vẫn tính đủ tiền ở 2/3 request bị huỷ trước header (voice.md mục 10). Speaker settle các request
    # bị huỷ/lỗi của engine này theo giá đủ ước tính của câu, thay vì để unknown ở mức trần.
    cancel_billing = 'full'
    sends_text_out = True    # T5.23: chữ câu trả lời rời máy -> SpeechStream phát voice.notice tts_text_sent

    def full_cost_vnd(self, text: str) -> float:
        return self.cost_vnd(text, len(text) * MS_PER_CHAR)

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
            chars = len(text) + (len(self.cfg.instructions) if m.startswith('gpt-4o') else 0)   # instructions cũng là chữ vào
            usd = (chars / 3 * GPT4O_MINI_TTS_IN
                   + audio_ms / 60000 * AUDIO_TOKENS_PER_MIN * GPT4O_MINI_TTS_OUT) / 1e6
        return usd_to_vnd(usd * SHOP_GROUP_FACTOR)
