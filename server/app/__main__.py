"""Chạy máy chủ Live Assistant (L-24).

    .venv/bin/python -m server.app --config config/config.toml           # module thật (mặc định)
    .venv/bin/python -m server.app --config config/config.toml --fake    # voice + brain GIẢ, không tốn tiền
    .venv/bin/python -m server.app --config config/config.toml --brain fake --tts fake   # Whisper/VAD thật, còn lại giả

Mục [app] trong config: host (chỉ được là 127.0.0.1), port (mặc định 8770), idle_timeout_s, session_ttl_s.
Mục [voice] chuyển cho VoiceConfig.from_dict (la-voice). Máy chủ chỉ nghe ở 127.0.0.1 (S2).
"""
import argparse
import logging
import sys
import tomllib
from pathlib import Path

import uvicorn

from . import protocol as P
from .wiring import WiringError, brain_factory, voice_factory
from .ws import AppConfig, create_app

HOST = "127.0.0.1"


def load_config(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    if not p.is_file():
        sys.exit(f"Lỗi cấu hình: không thấy file {p}")
    return tomllib.loads(p.read_text())


def main() -> None:
    ap = argparse.ArgumentParser(description="Live Assistant: máy chủ /ws và trang web, chỉ ở 127.0.0.1")
    ap.add_argument("--config", default=None, help="config/config.toml (L-24)")
    ap.add_argument("--fake", action="store_true", help="dùng FakeVoice + FakeBrain (không gọi API, không cần GPU)")
    ap.add_argument("--voice", choices=("fake", "real"), default=None, help="ghi đè riêng phần voice")
    ap.add_argument("--brain", choices=("fake", "real"), default=None, help="ghi đè riêng phần brain")
    ap.add_argument("--tts", default=None, help="ghi đè engine TTS của voice thật (fake|openai|gemini|piper)")
    ap.add_argument("--port", type=int, default=None, help="ghi đè [app].port")
    ap.add_argument("--speed", type=float, default=1.0, help="tốc độ của voice/brain giả (chỉ để thử)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

    conf = load_config(args.config)
    app_cfg = conf.get("app", {})
    host = app_cfg.get("host", HOST)
    if host != HOST:
        sys.exit(f"Lỗi cấu hình: [app].host phải là {HOST} (S2), đang là {host!r}")
    port = args.port or int(app_cfg.get("port", 8770))
    voice_conf = conf.get("voice", {})
    end_of_turn_ms = int(voice_conf.get("end_of_turn_silence_ms", 5000))
    voice_kind = args.voice or ("fake" if args.fake else "real")
    brain_kind = args.brain or ("fake" if args.fake else "real")
    try:
        vf = voice_factory(voice_kind, speed=args.speed, end_of_turn_ms=end_of_turn_ms, tts_engine=args.tts,
                           voice_conf=voice_conf)
        bf = brain_factory(brain_kind, speed=args.speed, conf=conf)
    except WiringError as e:
        sys.exit(f"Lỗi cấu hình: {e}")

    cfg = AppConfig(port=port)
    for k in ("idle_timeout_s", "session_ttl_s", "hello_timeout_s"):
        if k in app_cfg:
            setattr(cfg, k, float(app_cfg[k]))
    app = create_app(cfg, vf, bf)
    print(f"Live Assistant (voice={voice_kind}{'/tts=' + args.tts if args.tts else ''}, brain={brain_kind}): "
          f"http://{HOST}:{port}/", flush=True)
    uvicorn.run(app, host=HOST, port=port, log_level="warning",
                ws_max_size=P.MAX_FRAME_BYTES + 1024, ws_ping_interval=None)


if __name__ == "__main__":
    main()
