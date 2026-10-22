"""Engine TTS "fixture" cho buổi đo GĐ3: bỏ qua chữ, phát lần lượt các file mẫu có sẵn (vd tests/fixtures/tts/g2).
Không gọi mạng, chi phí 0. Chỉ dùng khi đo; KHÔNG dùng cho người dùng thật."""
from __future__ import annotations

import asyncio
import subprocess
from collections.abc import AsyncIterator
from pathlib import Path

from ..config import REPO_ROOT, TtsConfig
from .base import SAMPLE_RATE, TtsError


class FixtureTts:
    cancel_billing = 'free'   # chạy trong máy: huỷ lúc nào cũng 0đ
    name = 'fixture'
    sample_rate = SAMPLE_RATE

    def __init__(self, cfg: TtsConfig, **_):
        if cfg.fixture_dir:      # T5.27: vd tests/fixtures/tts/g2-vieneu (đường dẫn tương đối tính từ gốc repo)
            d = Path(cfg.fixture_dir)
            d = d if d.is_absolute() else REPO_ROOT / d
        else:
            d = Path(cfg.local_dir if cfg.local_dir and not cfg.local_dir.startswith('~/.cache')
                     else REPO_ROOT / 'tests/fixtures/tts/g2')
        self.dir = d
        self.files = sorted(p for p in d.glob('*') if p.suffix in ('.mp3', '.wav'))
        self.k = 0

    def _decode(self, path: Path) -> bytes:
        return subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 's16le', '-ac', '1',
                               '-ar', str(SAMPLE_RATE), '-'], capture_output=True, check=True).stdout

    async def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        if not self.files:
            raise TtsError('fixture: thư mục không có file mẫu', retryable=False)
        path = self.files[self.k % len(self.files)]
        self.k += 1
        if meta is not None:
            meta.update(engine=self.name, model=path.name, cost_final=True)
        pcm = await asyncio.to_thread(self._decode, path)
        step = SAMPLE_RATE // 10 * 2
        for i in range(0, len(pcm), step):
            yield pcm[i:i + step]

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None) -> float:
        return 0.0
