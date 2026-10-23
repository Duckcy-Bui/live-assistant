"""T5.93 'Nghe thử' giọng: chỉ VieNeu trong máy, 0đ, không tầng shop/Piper; 1 lần/3 s; chỉ khi phiên idle.
Worker VieNeu giả (--fake, CPU), Whisper giả. Không GPU, không API."""
import asyncio

from server.voice import bridge as B
from server.voice.bridge import VoiceBridge
from server.voice.config import SttConfig, VoiceConfig
from server.voice.stt import Stt
from server.voice.tests.test_session import ScriptedModel
from server.voice.tests.test_speaker import chain
from server.voice.tests.test_vieneu_local import Rec, sockdir, worker  # noqa: F401 - fixture
from server.voice.tts.vieneu_local import VieneuLocalTts

TEXT = 'Xin chào, đây là giọng đọc thử của trợ lý.'


class Hooks:
    def __init__(self):
        self.controls, self.audio, self.events = [], [], []
        self.turn = 100

    async def send_audio(self, a):
        self.audio.append(a)

    async def send_control(self, m):
        self.controls.append(m)

    async def emit(self, e):
        self.events.append(e)

    def next_turn(self):
        self.turn += 1
        return self.turn


def make(cfg):
    shop, piper = Rec('openai', [(None, 0.05, 2400)]), Rec('piper', [(None, 0.0, 2400)])
    h = Hooks()
    b = VoiceBridge(h, VoiceConfig(), stt=Stt(SttConfig(), model=ScriptedModel(['x'])),
                    engine=chain(VieneuLocalTts(cfg), shop, piper))
    return b, h, shop, piper


async def ack_all(b, h):
    """Trang giả: báo phát xong mọi đoạn đã tts_end để stream kết thúc."""
    for _ in range(200):
        for m in list(h.controls):
            if m['type'] == 'tts_end' and not m.get('_acked'):
                m['_acked'] = True
                await b.on_client({'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'end',
                                   'played_ms': 0})
        st = b.session.stream
        if st is not None and st._result.done():
            return
        await asyncio.sleep(0.02)


def test_preview_vieneu_only_zero_cost_marked_and_session_voice_unchanged(worker):
    cfg, _ = worker('p')

    async def go():
        b, h, shop, piper = make(cfg)
        b.apply_settings({'tts_voice': 'Mai Anh'})
        r = await b.preview_voice('Phạm Tuyên', TEXT)
        st = b.session.stream
        await ack_all(b, h)
        res = await st.done()
        await asyncio.sleep(0.05)
        state = b.session.state
        await b.close()
        return r, h, shop, piper, st, res, state, b
    r, h, shop, piper, st, res, state, b = asyncio.run(go())
    assert r == {'ok': True, 'turn': 101, 'voice': 'Phạm Tuyên'}
    assert res.completed and res.sentences_played == 1 and h.audio and all(a.turn == 101 for a in h.audio)
    assert shop.calls == [] and piper.calls == [], 'không bao giờ rơi sang shop/Piper'
    ctl = [m for m in h.controls if m['type'] in ('tts_start', 'tts_end')]
    assert ctl and all(m['preview'] is True for m in ctl)
    assert [e for e in h.events if e.get('type') in ('voice.cost', 'voice.notice')] == [], 'không sự kiện tiền/notice'
    assert [e.name for e in st.engines] == ['vieneu_local'] and st.engines[0].current_voice == 'Phạm Tuyên'
    assert b._local_engines()[0].current_voice == 'Mai Anh', 'giọng của phiên giữ nguyên'
    assert state == 'idle'


def test_preview_rate_limit_and_validation(worker):
    cfg, _ = worker('r')

    async def go():
        b, h, *_ = make(cfg)
        out = [await b.preview_voice('Không có giọng này', TEXT), await b.preview_voice('Mai Anh', ''),
               await b.preview_voice('Mai Anh', 'x' * (B.PREVIEW_MAX_CHARS + 1)), await b.preview_voice(3, TEXT)]
        first = await b.preview_voice('Mai Anh', TEXT)
        await ack_all(b, h)
        await asyncio.sleep(0.05)
        out.append(await b.preview_voice('Mai Anh', TEXT))          # trong 3 s: từ chối
        b._preview_at -= B.PREVIEW_MIN_INTERVAL_S                   # giả lập đã qua 3 s
        out.append(await b.preview_voice('Mai Anh', TEXT))
        await ack_all(b, h)
        await b.close()
        return first, out
    first, out = asyncio.run(go())
    assert first['ok'] is True
    assert [o.get('code') for o in out] == ['bad_voice', 'bad_text', 'bad_text', 'bad_voice', 'rate_limited', None]


def test_preview_none_uses_session_voice(worker):
    cfg, _ = worker('n')

    async def go():
        b, h, *_ = make(cfg)
        b.apply_settings({'tts_voice': 'Mai Anh'})
        r = await b.preview_voice(None, TEXT)
        st = b.session.stream
        await ack_all(b, h)
        await b.close()
        return r, st
    r, st = asyncio.run(go())
    assert r['ok'] and r['voice'] == 'Mai Anh' and st.engines[0].current_voice == 'Mai Anh'


def test_preview_refused_when_busy_or_worker_not_ready(worker):
    cfg_ready, _ = worker('b')
    cfg_down, _ = worker('d', start=False)

    async def go():
        b, h, *_ = make(cfg_ready)
        st = b.speak(5)                                             # đang có câu trả lời: busy
        st.feed('Một câu trả lời đang đọc.')
        busy = await b.preview_voice('Mai Anh', TEXT)
        await st.cancel('superseded')
        b.session._set_state('user_speaking')                       # người dùng đang nói: busy
        busy2 = await b.preview_voice('Mai Anh', TEXT)
        await b.close()
        b2, h2, shop, piper = make(cfg_down)
        down = await b2.preview_voice('Mai Anh', TEXT)
        await asyncio.sleep(0.05)
        await b2.close()
        return busy, busy2, down, shop, piper, h2
    busy, busy2, down, shop, piper, h2 = asyncio.run(go())
    assert busy['code'] == 'busy' and busy2['code'] == 'busy'
    assert down == {'ok': False, 'code': 'tts_local_unavailable'}
    assert shop.calls == [] and piper.calls == [] and h2.audio == []
