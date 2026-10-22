"""Chạy máy chủ Live Assistant ở 127.0.0.1.

    .venv/bin/python -m server.app                      # voice + brain GIẢ, không tốn tiền
    .venv/bin/python -m server.app --voice real --tts fake    # Whisper/VAD thật, TTS giả, brain giả
    .venv/bin/python -m server.app --voice real --brain real  # đầy đủ (cần T4.1 của la-brain)

Máy chủ chỉ nghe ở 127.0.0.1 (S2); không có tuỳ chọn đổi host.
"""
import argparse
import logging
import sys

import uvicorn

from . import protocol as P
from .wiring import WiringError, brain_factory, voice_factory
from .ws import AppConfig, create_app

HOST = "127.0.0.1"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--voice", choices=("fake", "real"), default="fake")
    ap.add_argument("--brain", choices=("fake", "real"), default="fake")
    ap.add_argument("--tts", default=None, help="ghi đè engine TTS của voice thật (fake|openai|gemini|piper)")
    ap.add_argument("--voice-config", default=None, help="file TOML có mục [voice]")
    ap.add_argument("--end-of-turn-ms", type=int, default=5000, help="L-17: im lặng bao lâu thì chốt lượt")
    ap.add_argument("--speed", type=float, default=1.0, help="tốc độ của voice/brain giả (chỉ để thử)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    try:
        vf = voice_factory(args.voice, speed=args.speed, end_of_turn_ms=args.end_of_turn_ms,
                           tts_engine=args.tts, config_path=args.voice_config)
        bf = brain_factory(args.brain, speed=args.speed)
    except WiringError as e:
        sys.exit(f"Lỗi cấu hình: {e}")
    app = create_app(AppConfig(port=args.port), vf, bf)
    print(f"Live Assistant (voice={args.voice}{'/tts=' + args.tts if args.tts else ''}, brain={args.brain}): "
          f"http://{HOST}:{args.port}/", flush=True)
    uvicorn.run(app, host=HOST, port=args.port, log_level="warning",
                ws_max_size=P.MAX_FRAME_BYTES + 1024, ws_ping_interval=None)


if __name__ == "__main__":
    main()
