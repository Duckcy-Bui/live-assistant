"""Chọn voice/brain thật hay giả cho tầng /ws (docs/contracts/websocket.md mục 11).

- voice "real": server/voice/bridge.py:make_voice_factory(VoiceConfig) của la-voice.
- brain "real": cần server/brain/app_adapter.py:make_brain_factory(conf) -> (ctx, voice) -> BrainLike của la-brain (T4.1).
Không đọc key ở đây; module voice/brain tự đọc key theo quy định chung.
"""
from __future__ import annotations

import dataclasses
from .fakes import FakeBrain, FakeVoice, FakeVoiceConfig
from .session import BrainFactory, VoiceFactory


class WiringError(RuntimeError):
    pass


def voice_factory(kind: str, *, speed: float = 1.0, end_of_turn_ms: int = 5000,
                  tts_engine: str | None = None, voice_conf: dict | None = None) -> VoiceFactory:
    if kind == "fake":
        cfg = FakeVoiceConfig(speed=speed, end_silence_ms=end_of_turn_ms)
        return lambda hooks: FakeVoice(hooks, cfg)
    if kind != "real":
        raise WiringError(f"voice={kind!r}")
    from server.voice.bridge import make_voice_factory
    from server.voice.config import VoiceConfig
    cfg = VoiceConfig.from_dict(voice_conf or {})
    if tts_engine:
        # Ghi đè engine và bỏ chuỗi dự phòng: vd "fake" để chạy cả vòng không tốn tiền TTS.
        cfg.tts = dataclasses.replace(cfg.tts, engine=tts_engine, fallback=None)
    try:
        return make_voice_factory(cfg)   # nạp Whisper và Silero một lần ngay lúc này
    except ImportError as e:
        raise WiringError(f"Voice thật thiếu thư viện ({e}). Cài theo server/voice (faster-whisper, nvidia-cublas-cu12, "
                          "nvidia-cudnn-cu12) vào venv đang chạy, hoặc tạm dùng --voice fake.") from e


def brain_factory(kind: str, *, speed: float = 1.0, think_s: float = 0.3, conf: dict | None = None) -> BrainFactory:
    if kind == "fake":
        return lambda ctx, voice: FakeBrain(ctx, voice, think_s, speed)
    if kind != "real":
        raise WiringError(f"brain={kind!r}")
    try:
        from server.brain.app_adapter import make_brain_factory
    except ImportError as e:
        raise WiringError("Chưa có server/brain/app_adapter.py:make_brain_factory(conf) của la-brain (T4.1). "
                          "Tạm dùng --fake hoặc --brain fake.") from e
    return make_brain_factory(conf or {})
