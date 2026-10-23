"""Chọn voice/brain thật hay giả cho tầng /ws (docs/contracts/websocket.md mục 11).

- voice "real": server/voice/bridge.py:make_voice_factory(VoiceConfig) của la-voice.
- brain "real": server/brain/app_adapter.py:make_brain_factory(conf) của la-brain (nếu chưa có thì RuntimeFactory.load);
  kết quả gọi được (ctx, voice) -> BrainSession.
Không đọc key ở đây; module voice/brain tự đọc key theo quy định chung.
"""
from __future__ import annotations

import asyncio
import dataclasses
from .fakes import FakeBrain, FakeVoice, FakeVoiceConfig
from .session import BrainFactory, VoiceFactory


class WiringError(RuntimeError):
    """retryable=True: lỗi tạm (vd chưa có mạng để lấy bảng giá); systemd được phép khởi động lại."""
    def __init__(self, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


def voice_factory(kind: str, *, speed: float = 1.0, end_of_turn_ms: int = 5000,
                  tts_engine: str | None = None, conf: dict | None = None) -> VoiceFactory:
    if kind == "fake":
        cfg = FakeVoiceConfig(speed=speed, end_silence_ms=end_of_turn_ms)
        return lambda hooks: FakeVoice(hooks, cfg)
    if kind != "real":
        raise WiringError(f"voice={kind!r}")
    from server.voice.bridge import make_voice_factory
    from server.voice.config import VoiceConfig
    cfg = VoiceConfig.from_toml(conf or {})   # đọc [voice] và [tts] của config/config.toml (L-24)
    if tts_engine:
        # Ghi đè engine và bỏ chuỗi dự phòng: vd "fake" để chạy cả vòng không tốn tiền TTS.
        cfg.tts = dataclasses.replace(cfg.tts, engine=tts_engine, fallback=None)
    try:
        return make_voice_factory(cfg)   # nạp Whisper và Silero một lần ngay lúc này
    except ImportError as e:
        raise WiringError(f"Voice thật thiếu thư viện ({e}). Cài theo server/voice (faster-whisper, nvidia-cublas-cu12, "
                          "nvidia-cudnn-cu12) vào venv đang chạy, hoặc tạm dùng --voice fake.") from e


def brain_factory(kind: str, *, speed: float = 1.0, think_s: float = 0.3, conf: dict | None = None,
                  config_path: str | None = None) -> BrainFactory:
    if kind == "fake":
        brain_conf = (conf or {}).get("brain", {})
        obs = bool(brain_conf.get("policy", {}).get("observe", False))
        th = brain_conf.get("observe") if isinstance(brain_conf.get("observe"), dict) else None
        mem = bool(brain_conf.get("policy", {}).get("memory", False))
        return lambda ctx, voice: FakeBrain(ctx, voice, think_s, speed, obs, th, memory_available=mem)
    if kind != "real":
        raise WiringError(f"brain={kind!r}")
    if not conf:
        raise WiringError("Brain thật cần --config config/config.toml (L-24).")
    from server.brain.config import ConfigError
    try:
        try:
            # Cổng đồng bộ của la-brain: chỉ lấy bảng giá công khai (không key) trước khi uvicorn chạy.
            from server.brain.app_adapter import make_brain_factory
        except ImportError:
            # Bản main cũ chưa có app_adapter: nạp bằng RuntimeFactory.load (chạy trước uvicorn, không lồng loop).
            from server.brain.runtime import RuntimeFactory
            return asyncio.run(RuntimeFactory.load(config_path))
        return make_brain_factory(conf)
    except ConfigError as e:
        raise WiringError(f"brain: {e}", retryable="bảng giá" in str(e)) from e


SHOP_TTS = ("openai", "gemini")          # engine TTS gửi chữ câu trả lời tới ShopAIKey
LOCAL_TTS = ("vieneu_local", "piper")    # engine TTS chạy trong máy


def tts_privacy(chain) -> tuple[str | None, str | None]:
    """T5.74 (ui-copy mục 1, la-po 4259793): (tts, tts_mode) theo TOÀN BỘ chuỗi [[tts.chain]] đang áp dụng, không chỉ
    engine đầu. Có dịch vụ shop → ("ShopAIKey ({model của mục shop đầu tiên})", "shop"); chỉ VieNeu/Piper trong máy →
    ("trong máy", "local"); có engine chưa rõ (vd 'fake' trong bản thật) → (None, None): không tự gán giả hay trong máy."""
    shop = next((c for c in chain if c.engine in SHOP_TTS), None)
    if shop is not None:
        return f"ShopAIKey ({shop.model})", "shop"
    if chain and all(c.engine in LOCAL_TTS for c in chain):
        return "trong máy", "local"
    return None, None


def voice_meta(kind: str, *, conf: dict | None = None, tts_engine: str | None = None) -> dict:
    """Thông tin cho welcome và /ready: hàm health, có nói chen không, nơi nhận chữ để đọc (ui-copy mục 1)."""
    if kind == "fake":
        hd = bool((conf or {}).get("voice", {}).get("half_duplex", False))
        return {"health": None, "barge_in": not hd, "tts": "không gửi ra ngoài (chế độ giả)", "tts_mode": "fake"}
    from server.voice.bridge import voice_health
    from server.voice.config import VoiceConfig, tts_chain
    cfg = VoiceConfig.from_toml(conf or {})
    chain = tts_chain(cfg.tts)
    if tts_engine:
        # --tts chỉ chạy một engine (voice_factory thay engine đầu, bỏ dự phòng): lấy mục cùng engine trong chuỗi để có
        # model đúng; không có thì giữ tên engine.
        chain = [c for c in chain if c.engine == tts_engine][:1] or [dataclasses.replace(cfg.tts, engine=tts_engine,
                                                                                      fallback=None)]
    tts, mode = tts_privacy(chain)
    return {"health": voice_health, "barge_in": not cfg.half_duplex, "tts": tts, "tts_mode": mode}
