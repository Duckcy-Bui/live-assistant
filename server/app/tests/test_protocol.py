import struct

import pytest

from server.app import protocol as P

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 100


def test_header_dung_16_byte_va_khop_hop_dong():
    assert P.HEADER.size == 16 and P.FRAME_SUB.size == 12 and P.TTS_SUB.size == 8
    h = P.encode_header(P.KIND_AUDIO_IN, 7, 1.5)
    assert struct.unpack("<BBHId", h) == (1, 1, 0, 7, 1.5)


def test_audio_khu_hoi():
    pcm = bytes(range(256)) * 2 + b"\x00" * 128  # 640 byte
    pkt = P.decode_binary(P.encode_audio_in(3, pcm, 10.0))
    assert isinstance(pkt, P.AudioIn) and pkt.seq == 3 and pkt.t_ms == 10.0 and pkt.pcm == pcm


def test_frame_khu_hoi():
    f = P.decode_binary(P.encode_frame_in(9, JPEG, 1280, 800, reason=5, req_id=57, diff_bp=587))
    assert (f.width, f.height, f.reason, f.req_id, f.diff_bp, f.jpeg) == (1280, 800, 5, 57, 587, JPEG)


def test_tts_khu_hoi_va_seq_quay_vong():
    t = P.decode_tts(P.encode_tts(2**32 + 4, 13, 1, 24000, b"\x01\x02" * 10))
    assert (t.seq, t.turn, t.seg, t.rate, len(t.pcm)) == (4, 13, 1, 24000, 20)


@pytest.mark.parametrize("data,code", [
    (b"\x01\x01", "bad_packet"),                                                   # ngắn hơn header
    (P.encode_header(0x01, 0) + b"\x00" * 641, "bad_packet"),                      # byte lẻ
    (P.encode_header(0x01, 0) + b"\x00" * 100, "bad_packet"),                      # < 160 mẫu
    (P.encode_header(0x01, 0) + b"\x00" * 8194, "too_large"),                      # > 4096 mẫu
    (P.encode_frame_in(0, b"PNG..", 10, 10, 1), "bad_packet"),                     # không phải JPEG
    (P.encode_header(0x7f, 0) + b"\x00" * 640, "bad_packet"),                      # kind lạ
    (struct.pack("<BBHId", 1, 2, 0, 0, 0.0) + b"\x00" * 640, "bad_packet"),        # ver lạ
    (P.encode_frame_in(0, JPEG + b"\x00" * P.MAX_FRAME_BYTES, 10, 10, 1), "too_large"),
])
def test_goi_sai_bi_tu_choi(data, code):
    with pytest.raises(P.PacketError) as e:
        P.decode_binary(data)
    assert e.value.code == code
