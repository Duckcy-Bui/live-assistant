import json
import os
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


def gpu_hidden(env=os.environ) -> bool:
    """T5.75: CUDA_VISIBLE_DEVICES rỗng hoặc -1 nghĩa là người chạy cố ý giấu GPU (vd lúc máy yên): coi như không có."""
    v = env.get('CUDA_VISIBLE_DEVICES')
    return v is not None and v.strip() in ('', '-1')


def has_gpu() -> bool:
    if gpu_hidden():
        return False
    if not shutil.which('nvidia-smi'):
        return False
    return subprocess.run(['nvidia-smi', '-L'], capture_output=True).returncode == 0


def pytest_collection_modifyitems(config, items):
    """Test @pytest.mark.gpu tự bỏ qua khi không có GPU (kể cả khi GPU bị giấu), trước khi fixture nào nạp model."""
    gpu_items = [it for it in items if it.get_closest_marker('gpu')]
    if gpu_items and not has_gpu():
        why = pytest.mark.skip(reason='không có GPU hoặc CUDA_VISIBLE_DEVICES rỗng/-1')
        for it in gpu_items:
            it.add_marker(why)
