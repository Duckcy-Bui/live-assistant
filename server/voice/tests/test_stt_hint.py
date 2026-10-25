"""L-57 STT tạm sớm (cờ vad.stt_hint_ms, mặc định 0 = tắt): VAD Silero thật trên fixture tổng hợp, Whisper giả.
Tắt cờ: không có speech_hint, các sự kiện VAD và phiên y như cũ (off-equivalence). Bật cờ: STT chạy ở mốc im stt_hint_ms,
được dùng lại ở speech_pause hoặc khi chốt nếu chưa có tiếng mới; có tiếng mới thì bỏ. Không GPU, không API."""
import asyncio
import time
from dataclasses import replace

import numpy as np
import pytest
from conftest import load16k, to_pcm16
from server.voice.tests.wait_helpers import TEST_WAIT_S
from test_session import SENT, Rig, ScriptedModel, true_bounds

from server.voice.config import SttConfig, VadConfig
from server.voice.stt import Stt
from server.voice.vad import StreamingVad
from server.voice.tts import FakeTts

HINT = 250


def cau() -> np.ndarray:
    """Câu mẫu đã cắt đuôi im lặng của file (file có ~0,45 s im ở cuối)."""
    x = load16k(SENT)
    _, t_end = true_bounds(x)
    return x[: (t_end + 40) * 16]


def im(s):
    return np.zeros(int(s * 16000), np.float32)


def su_kien(x: np.ndarray, **kw):
    v = StreamingVad(VadConfig(end_silence_ms=5000, **kw))
    pcm = to_pcm16(x)
    out = []
    for i in range(0, len(pcm), 640):
        out += v.push(pcm[i:i + 640])
    return [(e.kind, e.t_audio_ms) for e in out]


@pytest.mark.parametrize('dong', [
    [im(0.3), 'cau', im(1.0)],
    [im(0.3), 'cau', im(0.15), 'cau', im(1.0)],     # ngừng ngắn (VAD thấy im ~270 ms: ≥ 250, < 450) rồi nói tiếp
    [im(0.3), 'cau', im(0.6), 'cau', im(5.5)],      # ngừng 0,6 s rồi nói tiếp, cuối cùng hết lượt
])
def test_vad_tat_co_y_nhu_cu_bat_co_chi_them_speech_hint(dong):
    x = np.concatenate([cau() if isinstance(d, str) else d for d in dong])
    tat = su_kien(x)
    bat = su_kien(x, stt_hint_ms=HINT)
    assert all(k != 'speech_hint' for k, _ in tat)
    assert [e for e in bat if e[0] != 'speech_hint'] == tat, 'cờ chỉ thêm speech_hint, không đổi sự kiện khác'
    so_im = sum(1 for d in dong[2:] if not isinstance(d, str))          # mỗi lần im sau khi nói: một hint
    assert sum(1 for k, _ in bat if k == 'speech_hint') == so_im


def test_vad_hint_truoc_pause_va_cung_voice_sample():
    v = StreamingVad(VadConfig(end_silence_ms=5000, stt_hint_ms=HINT))
    pcm = to_pcm16(np.concatenate([im(0.3), cau(), im(1.0)]))
    ev = []
    for i in range(0, len(pcm), 640):
        ev += v.push(pcm[i:i + 640])
    h = next(e for e in ev if e.kind == 'speech_hint')
    p = next(e for e in ev if e.kind == 'speech_pause')
    assert h.t_audio_ms < p.t_audio_ms and p.t_audio_ms - h.t_audio_ms <= 450 - HINT + 32
    assert h.voice_sample == p.voice_sample and len(h.audio) < len(p.audio)


def _rig(texts, hint=HINT, delay=0.0, **kw):
    r = Rig(texts=texts, vad=VadConfig(stt_hint_ms=hint), **kw)
    if delay:
        m = r.model
        goc = m.transcribe

        def cham(audio, **k):
            time.sleep(delay)
            return goc(audio, **k)
        m.transcribe = cham
    return r


def test_bat_co_mot_lan_whisper_dung_lai_o_pause_va_chot():
    async def go():
        r = _rig(['Câu thứ nhất.'])
        r.make()
        await r.silence(0.3)
        await r.feed(cau())
        await r.silence(1.2)
        await r.drain()
        return r
    r = asyncio.run(go())
    u = r.ev('user.utterance')
    assert len(u) == 1 and u[0]['text'] == 'Câu thứ nhất.'
    assert len(r.model.prompts) == 1, 'STT tạm sớm được dùng lại ở speech_pause, không chạy lần hai'
    assert u[0]['stt_source'] == 'early' and u[0]['stt_hint_used'] is True
    assert len(r.ev('user.transcript_preview')) == 1


def test_bat_co_noi_tiep_sau_hint_thi_bo_hint():
    async def go():
        r = _rig(['phần đầu (bỏ)', 'Cả câu.'], end_of_turn_silence_ms=5000)
        r.make()
        await r.silence(0.3)
        await r.feed(cau())
        await r.silence(0.15)             # VAD thấy im ~270 ms: có hint, chưa tới pause 450 ms
        await r.feed(cau())               # nói tiếp: hint cũ hết giá trị
        await r.silence(5.5)
        await r.drain()
        return r
    r = asyncio.run(go())
    u = r.ev('user.utterance')
    assert len(u) == 1 and u[0]['text'] == 'Cả câu.'
    assert len(r.model.prompts) == 2, 'hint 1 chạy phí, hint 2 dùng lại ở pause'
    assert r.ev('user.speech_resume') == [] and u[0]['stt_hint_used'] is True


def test_bat_co_chot_bang_phim_giua_hint_va_pause_dung_hint():
    async def go():
        r = _rig(['Câu gửi bằng phím.'], end_of_turn_silence_ms=5000)
        s = r.make()
        await r.silence(0.3)
        await r.feed(cau())
        await r.silence(0.35)             # đã có hint (250), chưa có pause (450)
        await r.drain()
        await s.on_client({'type': 'turn_commit', 'by': 'key'})
        await r.drain()
        return r
    r = asyncio.run(go())
    u = r.ev('user.utterance')
    assert len(u) == 1 and u[0]['commit_by'] == 'key' and u[0]['text'] == 'Câu gửi bằng phím.'
    assert u[0]['stt_source'] == 'hint' and u[0]['stt_hint_used'] is True and len(r.model.prompts) == 1


def test_tat_co_khong_them_truong_va_khong_doi_so_lan_whisper():
    async def go(r):
        s = r.make()
        await r.silence(0.3)
        await r.feed(cau())
        await r.silence(0.35)
        await r.drain()
        await s.on_client({'type': 'turn_commit', 'by': 'key'})
        await r.drain()
        return r
    r = asyncio.run(go(_rig(['Câu.'], hint=0, end_of_turn_silence_ms=5000)))
    u = r.ev('user.utterance')[0]
    assert 'stt_hint_used' not in u and u['stt_source'] == 'full' and len(r.model.prompts) == 1


def test_bat_co_ban_tam_toi_brain_som_hon():
    """Thời gian thực, Whisper giả chậm 300 ms: transcript_preview (STT tạm cho brain) đến sớm hơn khoảng
    early_stt_ms − stt_hint_ms = 200 ms."""
    async def do(hint):
        r = _rig(['Câu thứ nhất.'], hint=hint, delay=0.3)
        r.make()
        t = {}

        async def emit(e, _goc=r.emit):
            if e['type'] == 'user.transcript_preview' and 'p' not in t:
                t['p'] = time.monotonic()
            await _goc(e)
        r.s.emit = emit
        await r.silence(0.3, realtime=True)
        await r.feed(cau(), realtime=True)
        t0 = time.monotonic()
        await r.silence(1.5, realtime=True)
        await asyncio.sleep(0.1)
        return (t['p'] - t0) * 1000
    tat, bat = asyncio.run(do(0)), asyncio.run(do(HINT))
    assert 120 <= tat - bat <= 320, (tat, bat)


# ---------- review la-qa 7a9a23c ----------

@pytest.mark.parametrize('h', [-1, -250, 450, 451, True, 250.0, '250'])
def test_stt_hint_ms_ngoai_khoang_bi_tu_choi(h):
    from server.voice.config import VoiceConfigError
    with pytest.raises(VoiceConfigError):
        VadConfig(stt_hint_ms=h)
    VadConfig(stt_hint_ms=0)
    VadConfig(stt_hint_ms=449)


def test_khong_co_im_thi_khong_co_hint():
    v = StreamingVad(VadConfig(stt_hint_ms=HINT), model=False)
    ev = [v.replay(0.9) for _ in range(40)]
    assert not any(e is not None and e.kind == 'speech_hint' for e in ev)


def _phien(hint=HINT):
    r = _rig(['Câu.'], hint=hint)
    return r, r.make()


def test_huy_early_khi_dang_cho_hint_khong_chay_stt_moi_khong_preview():
    async def go():
        r, s = _phien()
        started = asyncio.Event()
        class Pending(asyncio.Future):
            def __await__(self):
                started.set()
                return super().__await__()
        cho = Pending()          # hint chưa xong
        s.utt_id = 1
        t = asyncio.create_task(s._early_stt(1, 1, np.zeros(16000, np.float32), 0, cho))
        await asyncio.wait_for(started.wait(), TEST_WAIT_S)
        t.cancel()
        try:
            await t
            huy = False
        except asyncio.CancelledError:
            huy = True
        await r.drain()
        return huy, len(r.model.prompts), r.ev('user.transcript_preview')
    huy, n, pv = asyncio.run(go())
    assert huy and n == 0 and pv == [], 'task cha bị huỷ phải dừng, không chạy Whisper mới, không phát preview'


def test_chi_hint_bi_huy_thi_chay_stt_nhu_thuong():
    async def go():
        r, s = _phien()
        started = asyncio.Event()
        class Pending(asyncio.Future):
            def __await__(self):
                started.set()
                return super().__await__()
        cho = Pending()
        s.utt_id = 1
        t = asyncio.create_task(s._early_stt(1, 1, np.zeros(16000, np.float32), 0, cho))
        await asyncio.wait_for(started.wait(), TEST_WAIT_S)
        cho.cancel()
        res = await t
        return res, len(r.model.prompts)
    res, n = asyncio.run(go())
    assert n == 1 and res.text == 'Câu.'
