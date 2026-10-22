"""Mã hoá / giải mã khung theo docs/contracts/websocket.md (proto 1).

Chỉ có hàm thuần, không I/O. Mọi số nhị phân là little-endian.
"""
from __future__ import annotations

import struct
import time
from dataclasses import dataclass

PROTO = 1
VER = 1

KIND_AUDIO_IN = 0x01
KIND_FRAME_IN = 0x02
KIND_TTS_OUT = 0x81

HEADER = struct.Struct("<BBHId")      # kind, ver, flags, seq, t_ms
FRAME_SUB = struct.Struct("<HHHBBI")  # width, height, diff_bp, reason, 0, req_id
TTS_SUB = struct.Struct("<IHH")       # turn, seg, rate

# Giới hạn (websocket.md mục 7)
MAX_JSON_BYTES = 64 * 1024
MAX_FRAME_BYTES = 2 * 1024 * 1024
MAX_TTS_BYTES = 256 * 1024
AUDIO_MIN_SAMPLES = 160
AUDIO_MAX_SAMPLES = 4096
MAX_TEXT_IN_CHARS = 4000

# Mã đóng kết nối (websocket.md mục 5)
CLOSE_NORMAL = 1000
CLOSE_GOING_AWAY = 1001
CLOSE_TOO_BIG = 1009
CLOSE_INTERNAL = 1011
CLOSE_BAD_HELLO = 4000
CLOSE_REPLACED = 4001
CLOSE_BAD_ORIGIN = 4003
CLOSE_TIMEOUT = 4008

FRAME_REASONS = {
    1: "first",
    2: "changed_stable",
    3: "changed_timeout",
    4: "button",
    5: "requested",
    6: "reconnect",
    7: "vision_resumed",
}

VISION_STATES = ("on", "paused", "off")
LISTEN_STATES = ("on", "paused")


class PacketError(ValueError):
    """Gói binary sai định dạng hoặc vượt giới hạn. `code` là mã của notice gửi về trang."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def now_ms() -> float:
    return time.time() * 1000.0


@dataclass(frozen=True)
class AudioIn:
    seq: int
    t_ms: float
    pcm: bytes  # s16le mono 16 kHz


@dataclass(frozen=True)
class FrameIn:
    seq: int
    t_ms: float
    width: int
    height: int
    diff_bp: int
    reason: int
    req_id: int
    jpeg: bytes


def decode_binary(data: bytes) -> AudioIn | FrameIn:
    """Giải mã một frame binary từ trang. Ném PacketError nếu sai."""
    if len(data) < HEADER.size:
        raise PacketError("bad_packet", f"gói ngắn hơn header ({len(data)} byte)")
    kind, ver, _flags, seq, t_ms = HEADER.unpack_from(data)
    if ver != VER:
        raise PacketError("bad_packet", f"ver={ver} không hỗ trợ")
    body = memoryview(data)[HEADER.size:]
    if kind == KIND_AUDIO_IN:
        n = len(body)
        if n % 2:
            raise PacketError("bad_packet", "PCM có số byte lẻ")
        if not AUDIO_MIN_SAMPLES <= n // 2 <= AUDIO_MAX_SAMPLES:
            raise PacketError("too_large" if n // 2 > AUDIO_MAX_SAMPLES else "bad_packet",
                              f"gói âm thanh {n // 2} mẫu, ngoài khoảng {AUDIO_MIN_SAMPLES}–{AUDIO_MAX_SAMPLES}")
        return AudioIn(seq, t_ms, bytes(body))
    if kind == KIND_FRAME_IN:
        if len(body) < FRAME_SUB.size + 2:
            raise PacketError("bad_packet", "FRAME_IN thiếu header riêng hoặc ảnh")
        if len(data) > MAX_FRAME_BYTES:
            raise PacketError("too_large", f"FRAME_IN {len(data)} byte > {MAX_FRAME_BYTES}")
        w, h, diff_bp, reason, _z, req_id = FRAME_SUB.unpack_from(body)
        jpeg = bytes(body[FRAME_SUB.size:])
        if jpeg[:2] != b"\xff\xd8":
            raise PacketError("bad_packet", "FRAME_IN không phải JPEG")
        return FrameIn(seq, t_ms, w, h, diff_bp, reason, req_id, jpeg)
    raise PacketError("bad_packet", f"kind=0x{kind:02x} không hỗ trợ")


def encode_header(kind: int, seq: int, t_ms: float | None = None) -> bytes:
    return HEADER.pack(kind, VER, 0, seq & 0xFFFFFFFF, now_ms() if t_ms is None else t_ms)


def encode_tts(seq: int, turn: int, seg: int, rate: int, pcm: bytes, t_ms: float | None = None) -> bytes:
    if len(pcm) % 2:
        raise PacketError("bad_packet", "PCM TTS có số byte lẻ")
    out = encode_header(KIND_TTS_OUT, seq, t_ms) + TTS_SUB.pack(turn & 0xFFFFFFFF, seg, rate) + pcm
    if len(out) > MAX_TTS_BYTES:
        raise PacketError("too_large", f"TTS_OUT {len(out)} byte > {MAX_TTS_BYTES}")
    return out


# Hai hàm dưới dùng cho test và client giả lập trang.
def encode_audio_in(seq: int, pcm: bytes, t_ms: float | None = None) -> bytes:
    return encode_header(KIND_AUDIO_IN, seq, t_ms) + pcm


def encode_frame_in(seq: int, jpeg: bytes, width: int, height: int, reason: int,
                    req_id: int = 0, diff_bp: int = 0, t_ms: float | None = None) -> bytes:
    return encode_header(KIND_FRAME_IN, seq, t_ms) + FRAME_SUB.pack(width, height, diff_bp, reason, 0, req_id) + jpeg


@dataclass(frozen=True)
class TtsOut:
    seq: int
    t_ms: float
    turn: int
    seg: int
    rate: int
    pcm: bytes


def decode_tts(data: bytes) -> TtsOut:
    kind, ver, _f, seq, t_ms = HEADER.unpack_from(data)
    if kind != KIND_TTS_OUT or ver != VER:
        raise PacketError("bad_packet", "không phải TTS_OUT")
    turn, seg, rate = TTS_SUB.unpack_from(data, HEADER.size)
    return TtsOut(seq, t_ms, turn, seg, rate, bytes(data[HEADER.size + TTS_SUB.size:]))
