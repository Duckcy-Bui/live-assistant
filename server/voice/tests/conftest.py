import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
FIX = ROOT / 'tests/fixtures/tts'


def pytest_configure(config):
    config.addinivalue_line('markers', 'gpu: cần GPU CUDA và model Whisper (chạy chậm hơn)')


def load16k(name: str) -> np.ndarray:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(FIX / name), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def to_pcm16(x: np.ndarray) -> bytes:
    return (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()


@pytest.fixture(scope='session')
def manifest():
    return json.loads((FIX / 'manifest.json').read_text())


def has_gpu() -> bool:
    if not shutil.which('nvidia-smi'):
        return False
    return subprocess.run(['nvidia-smi', '-L'], capture_output=True).returncode == 0
