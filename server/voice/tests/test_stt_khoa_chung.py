"""Khoá STT chung cả tiến trình (SttConfig.shared_lock, mặc định TẮT; la-lead 13:10, docs/spike/tai-stt-chung.md):
hai phiên (hai Stt, một model) không gọi model chồng nhau; chờ khoá tính vào stt_ms; lần gọi treo không làm kẹt cả
tiến trình (timeout vẫn chạy, nạp lại thì đổi khoá). Model giả, CPU, không GPU/API."""
import asyncio
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from server.voice import stt as S
from server.voice.config import SttConfig, VoiceConfig
from server.voice.session import VoiceSession
from server.voice.stt import Stt, SttError
from server.voice.tts import FakeTts

AUDIO = np.zeros(16000, np.float32)       # 1 s (≥ min_audio_ms)


class MoHinhDem:
    """Đếm số lời gọi đang chạy cùng lúc, tính cả lúc duyệt segment (faster-whisper giải mã lười)."""

    def __init__(self, ngu=0.1, treo_lan_dau=0.0):
        self.ngu, self.treo = ngu, treo_lan_dau
        self.dang = 0
        self.toi_da = 0
        self.khoa = threading.Lock()
        self.so_lan = 0

    def transcribe(self, audio, **_kw):
        with self.khoa:
            self.so_lan += 1
            lan = self.so_lan

        def gen():
            with self.khoa:
                self.dang += 1
                self.toi_da = max(self.toi_da, self.dang)
            try:
                time.sleep(self.treo if (lan == 1 and self.treo) else self.ngu)
                yield SimpleNamespace(text='Câu.', start=0.0, end=1.0, avg_logprob=-0.2, no_speech_prob=0.0,
                                      compression_ratio=1.0)
            finally:
                with self.khoa:
                    self.dang -= 1
        return gen(), None


@pytest.fixture(autouse=True)
def khoa_moi():
    S.doi_khoa_stt_chung()
    yield
    S.doi_khoa_stt_chung()


@pytest.mark.parametrize('bat,toi_da', [(True, 1), (False, 2)])
def test_hai_phien_khong_goi_chong_khi_bat(bat, toi_da):
    m = MoHinhDem(ngu=0.15)
    a, b = (Stt(SttConfig(shared_lock=bat), model=m) for _ in range(2))

    async def go():
        return await asyncio.gather(a.transcribe(AUDIO), b.transcribe(AUDIO))
    r1, r2 = asyncio.run(go())
    assert m.toi_da == toi_da
    if bat:
        cho = sorted([r1.lock_wait_ms, r2.lock_wait_ms])
        assert cho[0] < 50 and cho[1] >= 100, 'lần sau chờ lần trước (gồm cả lúc duyệt segment)'
        assert max(r1.stt_ms, r2.stt_ms) >= 250, 'chờ khoá tính vào stt_ms'
    else:
        assert r1.lock_wait_ms == r2.lock_wait_ms == 0


def test_lan_treo_khong_lam_ket_ca_tien_trinh():
    m = MoHinhDem(ngu=0.05, treo_lan_dau=1.5)
    cfg = SttConfig(shared_lock=True, timeout_s=0.3)
    a, b = Stt(cfg, model=m), Stt(cfg, model=m)

    async def go():
        ra = await asyncio.gather(a.transcribe(AUDIO), b.transcribe(AUDIO), return_exceptions=True)
        S.doi_khoa_stt_chung()                     # như reload_sync khi bật shared_lock
        t = time.monotonic()
        r3 = await b.transcribe(AUDIO)             # thread treo vẫn giữ khoá CŨ
        return ra, r3, time.monotonic() - t
    ra, r3, dt = asyncio.run(go())
    assert all(isinstance(x, SttError) and x.kind == 'timeout' for x in ra), 'cả lần treo và lần chờ khoá đều hết hạn'
    assert r3.text == 'Câu.' and dt < 0.3, 'sau khi đổi khoá, STT chạy lại ngay'
    time.sleep(1.3)                                # để thread treo kết thúc trước khi test sau


def test_cho_khoa_co_han_trong_thread():
    k = S.khoa_stt_chung()
    k.acquire()
    try:
        t = time.monotonic()
        with pytest.raises(SttError) as e:
            Stt(SttConfig(shared_lock=True, timeout_s=0.2), model=MoHinhDem()).transcribe_sync(AUDIO)
        assert e.value.kind == 'timeout' and time.monotonic() - t < 0.5
    finally:
        k.release()


class Ghi:
    def __init__(self):
        self.ev = []

    async def emit(self, e):
        self.ev.append(e)

    async def khong(self, *_a):
        return None


@pytest.mark.parametrize('bat', [False, True])
def test_truong_do_chi_co_khi_bat(bat):
    g = Ghi()

    async def go():
        s = VoiceSession(VoiceConfig(), g.emit, g.khong, g.khong,
                         stt=Stt(SttConfig(shared_lock=bat), model=MoHinhDem(ngu=0.01)), engine=FakeTts())
        from server.voice.vad import VadEvent
        ev = VadEvent('speech_end', 1000, time.monotonic_ns(), AUDIO, last_voice_ms=900)
        await s._final(ev, 16000, by='key')
    asyncio.run(go())
    u = [e for e in g.ev if e['type'] == 'user.utterance'][0]
    assert ('stt_lock_wait_ms' in u) is bat
