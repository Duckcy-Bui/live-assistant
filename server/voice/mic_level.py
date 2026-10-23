"""T5.49: đọc mức thu micro (PipeWire) để cảnh báo khi khác 50% (L-20). CHỈ ĐỌC, không bao giờ đổi mức.

Dùng chung cho wer_session (buổi đo WER) và app (lúc bắt đầu phiên). Buổi G2 23/10 đo WER ở mức thu 100%
(`Volume: 1.00`) thay vì 50%: micro dễ bão hoà, WER 16,1%.

    from server.voice.mic_level import read_capture_level
    lv = read_capture_level()   # {'volume': 1.0, 'muted': False, 'expected': 0.5, 'ok': False, 'raw': 'Volume: 1.00', ...}

Lưu ý: đọc nguồn thu MẶC ĐỊNH của PipeWire (`@DEFAULT_AUDIO_SOURCE@`) hoặc node được chỉ định. Firefox có thể dùng
thiết bị khác nguồn mặc định; khi đó số này không phản ánh micro trang đang dùng.
"""
from __future__ import annotations

import re
import subprocess

EXPECTED = 0.50        # L-20: chủ dự án hạ mức thu xuống 50%
TOLERANCE = 0.02       # wpctl in 2 chữ số thập phân
DEFAULT_SOURCE = '@DEFAULT_AUDIO_SOURCE@'

_VOL = re.compile(r'^Volume:\s*([0-9]*\.?[0-9]+)(\s+\[MUTED\])?\s*$')


def parse_wpctl(raw: str | None) -> tuple[float | None, bool | None]:
    """'Volume: 0.50' -> (0.5, False); 'Volume: 0.50 [MUTED]' -> (0.5, True); khác -> (None, None)."""
    m = _VOL.match((raw or '').strip())
    if not m:
        return None, None
    return float(m.group(1)), bool(m.group(2))


def read_capture_level(target: str | None = None, *, run=None, timeout_s: float = 2.0) -> dict:
    """Mức thu hiện tại. Không có wpctl/PipeWire hoặc đọc lỗi thì volume=None, ok=None (không đoán)."""
    run = run or subprocess.run
    node = target or DEFAULT_SOURCE
    raw = None
    try:
        r = run(['wpctl', 'get-volume', node], capture_output=True, text=True, timeout=timeout_s)
        if r.returncode == 0:
            raw = (r.stdout or '').strip() or None
        else:
            raw = None                                   # wpctl lỗi: không tin stdout
    except (OSError, subprocess.TimeoutExpired):
        raw = None
    volume, muted = parse_wpctl(raw)
    ok = None if volume is None else (abs(volume - EXPECTED) <= TOLERANCE and not muted)
    return {'node': node, 'raw': raw, 'volume': volume, 'muted': muted, 'expected': EXPECTED, 'ok': ok}


def warning_text(level: dict) -> str | None:
    """Câu cảnh báo tạm cho log/công cụ; chữ hiện trên trang do la-po chốt ở ui-copy."""
    if level.get('ok') is not False:
        return None
    if level.get('muted'):
        return 'Micro đang bị tắt tiếng.'
    return (f"Mức thu micro đang là {round(level['volume'] * 100)}%, quy định là {round(EXPECTED * 100)}% (L-20). "
            'Mức cao dễ làm micro bão hoà, nhận dạng sai nhiều hơn.')
