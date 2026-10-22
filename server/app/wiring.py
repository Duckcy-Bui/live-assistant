"""Chọn voice/brain thật hay giả cho tầng /ws (docs/contracts/websocket.md mục 11).

- voice "real": dùng server/voice/bridge.py:make_voice nếu la-voice đã có, nếu chưa thì tạo VoiceSession trực tiếp.
- brain "real": cần server/brain/app_adapter.py:make_brain(ctx, voice) của la-brain (T4.1).
Không đọc key ở đây; module voice/brain tự đọc key theo quy định chung.
"""
from __future__ import annotations

import dataclasses
import tomllib
from pathlib import Path

from .fakes import FakeBrain, FakeVoice, FakeVoiceConfig
from .session import BrainFactory, VoiceFactory


class WiringError(RuntimeError):
    pass


def voice_factory(kind: str, *, speed: float = 1.0, end_of_turn_ms: int = 5000,
                  tts_engine: str | None = None, config_path: Path | None = None) -> VoiceFactory:
    if kind == "fake":
        cfg = FakeVoiceConfig(speed=speed, end_silence_ms=end_of_turn_ms)
        return lambda hooks: FakeVoice(hooks, cfg)
    if kind != "real":
        raise WiringError(f"voice={kind!r}")
    from server.voice.config import VoiceConfig
    cfg = VoiceConfig()
    if config_path:
        cfg = VoiceConfig.from_dict(tomllib.loads(Path(config_path).read_text()).get("voice", {}))
    if tts_engine:
        # Ghi đè engine và bỏ chuỗi dự phòng: vd "fake" để chạy cả vòng không tốn tiền TTS.
        cfg.tts = dataclasses.replace(cfg.tts, engine=tts_engine, fallback=None)
    if hasattr(cfg.vad, "end_of_turn_silence_ms"):
        cfg.vad.end_of_turn_silence_ms = end_of_turn_ms
    try:
        from server.voice.bridge import make_voice
    except ImportError:
        from server.voice.session import VoiceSession
        return lambda hooks: VoiceSession(cfg, hooks.emit, hooks.send_audio, hooks.send_control)
    return lambda hooks: make_voice(hooks, cfg)


def brain_factory(kind: str, *, speed: float = 1.0, think_s: float = 0.3) -> BrainFactory:
    if kind == "fake":
        return lambda ctx, voice: FakeBrain(ctx, voice, think_s, speed)
    if kind != "real":
        raise WiringError(f"brain={kind!r}")
    try:
        from server.brain.app_adapter import make_brain
    except ImportError as e:
        raise WiringError("Chưa có server/brain/app_adapter.py:make_brain(ctx, voice) của la-brain (T4.1). "
                          "Tạm dùng --brain fake.") from e
    return make_brain
