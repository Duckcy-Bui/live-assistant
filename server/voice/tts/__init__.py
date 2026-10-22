"""TTS plug-in: chọn engine theo [voice.tts].engine. Trước khi thiết kế được duyệt, API có thể đổi."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable

from ..config import TtsConfig
from .base import SAMPLE_RATE, TtsEngine, TtsError, read_shop_key
from .fake import FakeTts

__all__ = ['SAMPLE_RATE', 'TtsEngine', 'TtsError', 'FakeTts', 'FallbackTts', 'make_engine', 'register']

_REGISTRY: dict[str, Callable[..., TtsEngine]] = {}


def register(name: str, factory: Callable[..., TtsEngine]) -> None:
    _REGISTRY[name] = factory


def _openai(cfg: TtsConfig, **kw) -> TtsEngine:
    from .openai import OpenAiTts
    return OpenAiTts(cfg, **kw)


def _gemini(cfg: TtsConfig, **kw) -> TtsEngine:
    from .gemini import GeminiTts
    return GeminiTts(cfg, **kw)


def _piper(cfg: TtsConfig, **kw) -> TtsEngine:
    from .piper import PiperTts
    return PiperTts(cfg)


register('openai', _openai)
register('gemini', _gemini)
register('piper', _piper)


def _fixture(cfg: TtsConfig, **kw) -> TtsEngine:
    from .fixture import FixtureTts
    return FixtureTts(cfg)


register('fixture', _fixture)   # chỉ cho buổi đo GĐ3, phát file mẫu, 0đ


def _vieneu_local(cfg: TtsConfig, **kw) -> TtsEngine:
    from .vieneu_local import VieneuLocalTts
    return VieneuLocalTts(cfg)


register('vieneu_local', _vieneu_local)   # L-37: VieNeu-TTS v3 Turbo trong worker riêng
register('fake', lambda cfg, **kw: FakeTts())


def make_engine(cfg: TtsConfig, **kw) -> TtsEngine:
    """Tạo engine theo cfg.engine; có cfg.fallback thì bọc trong FallbackTts. kw chuyển cho factory (vd key_provider)."""
    if cfg.engine not in _REGISTRY:
        raise ValueError(f'engine TTS không có: {cfg.engine!r} (có: {sorted(_REGISTRY)})')
    primary = _REGISTRY[cfg.engine](cfg, **kw)
    if cfg.fallback:
        return FallbackTts(primary, make_engine(cfg.fallback, **kw))
    return primary


class FallbackTts:
    """Thử engine chính; lỗi (retryable) hoặc quá timeout_s trước byte đầu thì chuyển sang engine dự phòng một lần.

    Lỗi sau khi đã có byte đầu thì không chuyển (không ghép được audio hai giọng), mà báo lỗi lên.
    on_fallback(lý do) được gọi khi chuyển, để tầng trên gửi notice provider_fallback.
    """

    def __init__(self, primary: TtsEngine, fallback: TtsEngine, *, first_byte_timeout_s: float | None = None,
                 on_fallback: Callable[[str], None] | None = None):
        self.primary = primary
        self.fallback = fallback
        self.name = primary.name
        self.sample_rate = primary.sample_rate
        self.first_byte_timeout_s = first_byte_timeout_s or getattr(getattr(primary, 'cfg', None), 'timeout_s', 6.0)
        self.on_fallback = on_fallback

    async def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        it = self.primary.synth(text, meta).__aiter__()
        try:
            first = await asyncio.wait_for(anext(it), self.first_byte_timeout_s)
        except StopAsyncIteration:
            return
        except (TtsError, asyncio.TimeoutError) as e:
            if isinstance(e, TtsError) and not e.retryable:
                raise
            await it.aclose()
            reason = str(e) if isinstance(e, TtsError) else f'quá {self.first_byte_timeout_s}s chưa có byte đầu'
            if self.on_fallback:
                self.on_fallback(reason)
            if meta is not None:
                meta['fallback_reason'] = reason
            async for chunk in self.fallback.synth(text, meta):
                yield chunk
            return
        yield first
        async for chunk in it:
            yield chunk

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None, engine: str | None = None,
                 model: str | None = None) -> float:
        fb_model = getattr(getattr(self.fallback, 'cfg', None), 'model', None)
        used = self.fallback if model is not None and model == fb_model else self.primary
        return used.cost_vnd(text, audio_ms, usage)
