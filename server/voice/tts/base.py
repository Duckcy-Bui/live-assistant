"""Giao diện TTS dạng plug-in. Mọi engine trả PCM s16le mono 24 kHz theo từng chunk.

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import os
from collections.abc import AsyncIterator, Callable
from typing import Protocol, runtime_checkable

SAMPLE_RATE = 24000
VND_PER_USD = 3250  # mặc định; giá trị thật lấy từ [cost].credit_to_vnd của config chung (set_credit_to_vnd)
_credit_to_vnd = float(VND_PER_USD)


def set_credit_to_vnd(rate: float) -> None:
    """Đặt tỷ giá credit → đồng theo config chung (một nguồn duy nhất với brain). Gọi lúc nạp cấu hình."""
    global _credit_to_vnd
    if not rate or rate <= 0:
        raise ValueError('credit_to_vnd phải > 0')
    _credit_to_vnd = float(rate)


def credit_to_vnd() -> float:
    return _credit_to_vnd


def usd_to_vnd(usd: float) -> float:
    return usd * _credit_to_vnd
from ..config import SHOP_KEY_PATH as KEY_PATH   # noqa: E402 - L-42: key riêng, cùng hằng số với brain


class TtsError(Exception):
    """Lỗi TTS. Không bao giờ chứa key. retryable=True: nên thử engine dự phòng."""

    def __init__(self, message: str, *, status: int | None = None, retryable: bool = True, kind: str = 'other'):
        """kind (để ghi log, không chứa chữ): 'http' | 'timeout_first_byte' | 'timeout' | 'network' | 'not_audio'
        | 'no_audio' | 'upstream' | 'config' | 'other'."""
        super().__init__(message)
        self.status = status
        self.retryable = retryable
        self.kind = 'http' if status is not None and kind == 'other' else kind


@runtime_checkable
class TtsEngine(Protocol):
    name: str
    sample_rate: int

    def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        """PCM s16le mono `sample_rate` Hz, ra theo chunk (độ dài chẵn). Hủy được bằng cách hủy task đang lặp.

        meta: dict do bên gọi truyền vào; engine ghi 'engine', 'model', 'usage' (nếu có) để tính chi phí.
        """
        ...

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None) -> float:
        ...


KeyProvider = Callable[[], str]


def read_shop_key(path: str = KEY_PATH) -> str:
    """Đọc key ShopAIKey từ đường dẫn trong cấu hình ([tts].key_path, L-24). Không in, không log."""
    with open(os.path.expanduser(path)) as f:
        return f.read().strip()
