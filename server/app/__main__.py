"""Chạy máy chủ Live Assistant: python -m server.app [--port 8770] [--speed 1]

Hiện chỉ có voice và brain giả (server/app/fakes.py). Nối module thật khi contract voice/brain được duyệt.
Máy chủ chỉ nghe ở 127.0.0.1 (S2); không có tuỳ chọn đổi host.
"""
import argparse
import logging

import uvicorn

from . import protocol as P
from .fakes import fake_factories
from .ws import AppConfig, create_app

HOST = "127.0.0.1"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--speed", type=float, default=1.0, help="tốc độ của voice/brain giả (chỉ để thử)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    voice_factory, brain_factory = fake_factories(speed=args.speed)
    app = create_app(AppConfig(port=args.port), voice_factory, brain_factory)
    print(f"Live Assistant (voice/brain GIẢ): http://{HOST}:{args.port}/", flush=True)
    uvicorn.run(app, host=HOST, port=args.port, log_level="warning",
                ws_max_size=P.MAX_FRAME_BYTES + 1024, ws_ping_interval=None)


if __name__ == "__main__":
    main()
