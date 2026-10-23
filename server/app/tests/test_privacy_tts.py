"""T5.74: nơi nhận chữ để đọc (welcome.privacy.tts/tts_mode) theo TOÀN BỘ chuỗi [[tts.chain]] (ui-copy mục 1). Không
mở cổng, không nạp model: chỉ đọc cấu hình."""
from types import SimpleNamespace as NS

import pytest

from server.app.wiring import tts_privacy, voice_meta

CHUOI = {"tts": {"chain": [{"engine": "vieneu_local", "model": "vieneu-v3-turbo", "voice": "Ngọc Huyền"},
                           {"engine": "openai", "model": "gpt-4o-mini-tts", "voice": "coral"},
                           {"engine": "piper", "model": "vi_VN-vais1000-medium"}]}}


def test_chuoi_that_vieneu_roi_shop_roi_piper_la_shop():
    # Lỗi buổi G2: engine đầu là vieneu_local nên trước đây ghi "không gửi ra ngoài (TTS giả)".
    m = voice_meta("real", conf=CHUOI)
    assert (m["tts"], m["tts_mode"]) == ("ShopAIKey (gpt-4o-mini-tts)", "shop")


def test_chi_trong_may_va_engine_chua_ro():
    assert tts_privacy([NS(engine="vieneu_local", model="v"), NS(engine="piper", model="p")]) == ("trong máy", "local")
    assert tts_privacy([NS(engine="vieneu_local", model="v"), NS(engine="fake", model="f")]) == (None, None)
    assert tts_privacy([NS(engine="gemini", model="gemini-2.5-flash-preview-tts")]) == \
        ("ShopAIKey (gemini-2.5-flash-preview-tts)", "shop")


def test_fake_va_tts_override():
    assert voice_meta("fake", conf={})["tts_mode"] == "fake"
    assert voice_meta("fake", conf={})["tts"] == "không gửi ra ngoài (chế độ giả)"
    m = voice_meta("real", conf=CHUOI, tts_engine="openai")
    assert (m["tts"], m["tts_mode"]) == ("ShopAIKey (gpt-4o-mini-tts)", "shop")
    assert voice_meta("real", conf=CHUOI, tts_engine="piper")["tts_mode"] == "local"


@pytest.mark.parametrize("bo", [["vieneu_local", "piper"], ["piper"]])
def test_chuoi_chi_trong_may_tu_config(bo):
    conf = {"tts": {"chain": [c for c in CHUOI["tts"]["chain"] if c["engine"] in bo]}}
    assert voice_meta("real", conf=conf)["tts_mode"] == "local"
