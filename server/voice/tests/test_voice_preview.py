"""T5.93 'Nghe thử' giọng: chỉ VieNeu trong máy, 0đ, không tầng shop/Piper; 1 lần/3 s; chỉ khi phiên idle.
Worker VieNeu giả (--fake, CPU), Whisper giả. Không GPU, không API."""
import asyncio
from server.voice.tests.wait_helpers import Signals, TEST_WAIT_S, completed

from server.voice import bridge as B
from server.voice.bridge import VoiceBridge
from server.voice.config import SttConfig, VoiceConfig
from server.voice.stt import Stt
from conftest import load16k

from server.voice.tests.test_session import SENT, Rig, ScriptedModel
from server.voice.tests.test_speaker import chain
from server.voice.tests.test_vieneu_local import Rec, sockdir, worker  # noqa: F401 - fixture
from server.voice.tts.vieneu_local import VieneuLocalTts

TEXT = 'Xin chào, đây là giọng đọc thử của trợ lý.'


class Hooks:
    def __init__(self):
        self.controls, self.audio, self.events = [], [], []
        self.turn = 100
        self.signals = Signals()

    async def send_audio(self, a):
        self.audio.append(a)
        self.signals.changed.set()

    async def send_control(self, m):
        self.controls.append(m)
        self.signals.changed.set()

    async def emit(self, e):
        self.events.append(e)
        self.signals.changed.set()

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
    st = b.session.stream
    assert st is not None
    st._result.add_done_callback(lambda _: h.signals.changed.set())
    def pending():
        return st._result.done() or any(m['type'] == 'tts_end' and not m.get('_acked') for m in h.controls)
    while not st._result.done():
        await h.signals.until(pending)
        for m in list(h.controls):
            if m['type'] == 'tts_end' and not m.get('_acked'):
                m['_acked'] = True
                await b.on_client({'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'end',
                                   'played_ms': 0})
    await h.signals.until(lambda: b.session.state == 'idle')


def test_preview_vieneu_only_zero_cost_marked_and_session_voice_unchanged(worker):
    cfg, _ = worker('p')

    async def go():
        b, h, shop, piper = make(cfg)
        b.apply_settings({'tts_voice': 'Mai Anh'})
        r = await b.preview_voice('Phạm Tuyên', TEXT)
        st = b.session.stream
        await ack_all(b, h)
        res = await st.done()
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
    # V1 (review la-voice 17:3x): tin state của lượt preview có preview: true để trang không báo "Đang trả lời"
    states = [m for m in h.controls if m['type'] == 'state']
    assert [m['state'] for m in states] == ['speaking', 'idle']
    assert all(m['turn'] == 101 and m['preview'] is True for m in states)


def test_state_after_preview_without_preview_flag(worker):
    """Sau preview, state của lượt thường (người dùng nói, trợ lý trả lời) không mang cờ preview."""
    cfg, _ = worker('s')

    async def go():
        b, h, *_ = make(cfg)
        await b.preview_voice('Mai Anh', TEXT)
        await ack_all(b, h)
        n = len(h.controls)
        st = b.speak(200)
        st.feed('Câu trả lời thường.')
        st.end()
        await ack_all(b, h)
        await st.done()
        await b.close()
        return h.controls[n:]
    after = asyncio.run(go())
    states = [m for m in after if m['type'] == 'state']
    assert states and all('preview' not in m for m in states), states


def test_preview_rate_limit_and_validation(worker):
    cfg, _ = worker('r')

    async def go():
        b, h, *_ = make(cfg)
        out = [await b.preview_voice('Không có giọng này', TEXT), await b.preview_voice('Mai Anh', ''),
               await b.preview_voice('Mai Anh', 'x' * (B.PREVIEW_MAX_CHARS + 1)), await b.preview_voice(3, TEXT)]
        first = await b.preview_voice('Mai Anh', TEXT)
        await ack_all(b, h)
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
        await b2.close()
        return busy, busy2, down, shop, piper, h2
    busy, busy2, down, shop, piper, h2 = asyncio.run(go())
    assert busy['code'] == 'busy' and busy2['code'] == 'busy'
    assert down == {'ok': False, 'code': 'tts_local_unavailable'}
    assert shop.calls == [] and piper.calls == [] and h2.audio == []


def test_speech_while_preview_waits_first_byte_cancels_preview():
    """Review la-brain 17:29: preview chờ byte đầu (state còn idle) mà người dùng nói thì phải hủy preview; byte đến
    muộn không được phát và không đưa state từ user_speaking sang speaking. Dùng loa (half_duplex mặc định)."""
    async def go():
        r = Rig()
        s = r.make()
        started, release, closed = asyncio.Event(), asyncio.Event(), asyncio.Event()
        slow = Rec('vieneu_local', [(None, 0.0, 24000)])
        original = slow.synth
        async def synth(text, meta=None):
            started.set()
            try:
                await release.wait()
                async for chunk in original(text, meta):
                    yield chunk
            finally:
                closed.set()
        slow.synth = synth
        st = s.preview(7, slow, TEXT)
        await completed(started.wait())
        state_waiting = s.state
        await r.feed(load16k(SENT))                            # người dùng nói trong lúc chờ
        res = await asyncio.wait_for(st.done(), TEST_WAIT_S)
        release.set()
        await completed(closed.wait())  # synth đã đóng, byte muộn không còn đường phát
        return r, s, res, state_waiting
    r, s, res, state_waiting = asyncio.run(go())
    assert state_waiting == 'idle'
    assert r.ev('user.speech_start'), 'micro vẫn nghe khi preview chưa có tiếng'
    assert res.reason == 'barge_in' and not res.completed
    assert [a for a in r.audio if a.turn == 7] == [], 'không phát tiếng preview sau khi người dùng nói'
    assert s.state != 'speaking'


def test_m1_brain_repro_speech_start_before_first_byte():
    """Script tái hiện M1 của la-brain (server/brain/reviews/t593_preview_review.py, main d054151) chuyển thành test:
    synth/VAD giả theo Event, không worker/socket/API. speech_start lúc preview còn chờ byte đầu thì preview bị hủy
    (barge_in), byte thả sau đó không xuống trang, state không sang speaking, không chạm ngân sách/tiền."""
    import time
    from types import SimpleNamespace
    from unittest.mock import patch

    from server.voice import session as session_mod
    from server.voice.config import TtsConfig
    from server.voice.tts import vieneu_local as vl
    from server.voice.vad import StreamingVad, VadEvent

    class BombBudget:
        def __init__(self):
            self.calls = []

        async def reserve(self, *a):
            self.calls.append('reserve')
            raise AssertionError('preview chạm budget.reserve')

        def settle(self, *a):
            self.calls.append('settle')

        def mark_unknown(self, *a):
            self.calls.append('mark_unknown')

    async def go():
        started, release, closed = asyncio.Event(), asyncio.Event(), asyncio.Event()

        async def synth(self, text, meta=None):
            started.set()
            try:
                await release.wait()
                yield bytes(4800)
            finally:
                closed.set()
        h = Hooks()
        with patch.object(vl, 'supervisor_for', return_value=SimpleNamespace(state='ready')), \
             patch.object(vl.VieneuLocalTts, 'synth', synth), \
             patch.object(session_mod, 'StreamingVad',
                          side_effect=lambda cfg, on_prob=None: StreamingVad(cfg, on_prob, model=False)):
            budget = BombBudget()
            b = VoiceBridge(h, VoiceConfig(), stt=SimpleNamespace(),
                            engine=vl.VieneuLocalTts(TtsConfig(voice='Mai Anh')), budget=budget)
            assert (await b.preview_voice(None, 'Đây là câu nghe thử.'))['voice'] == 'Mai Anh'
            st = b.session.stream
            await asyncio.wait_for(started.wait(), TEST_WAIT_S)
            initial = b.state
            await b.session._on_vad(VadEvent('speech_start', 0, time.monotonic_ns()))
            res = await asyncio.wait_for(st.done(), TEST_WAIT_S)
            release.set()
            await completed(closed.wait())
            out = dict(initial=initial, state=b.state, audio=list(h.audio), res=res, closed=closed.is_set(),
                       budget=budget.calls, cost=[e for e in h.events if e.get('type') == 'voice.cost'],
                       speech_start=[e for e in h.events if e.get('type') == 'user.speech_start'])
            await b.close()
            return out
    o = asyncio.run(go())
    assert o['initial'] == 'idle'
    assert o['res'].reason == 'barge_in' and not o['res'].completed and o['closed']
    assert o['audio'] == [], 'không phát tiếng preview sau speech_start'
    assert o['state'] == 'user_speaking'
    assert o['budget'] == [] and o['cost'] == []
    assert len(o['speech_start']) == 1


def _preview_rig(chunks_after_release: int):
    """VoiceBridge với VieneuLocalTts có synth giả theo Event (không worker/socket/API): chờ `release` rồi phát
    `chunks_after_release` khối 0,1 s, mỗi khối chờ thêm `step`."""
    from types import SimpleNamespace
    from unittest.mock import patch

    from server.voice import session as session_mod
    from server.voice.config import TtsConfig
    from server.voice.tts import vieneu_local as vl
    from server.voice.vad import StreamingVad

    ev = SimpleNamespace(started=asyncio.Event(), release=asyncio.Event(), step=asyncio.Event(), closed=asyncio.Event())

    async def synth(self, text, meta=None):
        ev.started.set()
        try:
            await ev.release.wait()
            for _ in range(chunks_after_release):
                yield bytes(4800)
                await ev.step.wait()
                ev.step.clear()
        finally:
            ev.closed.set()
    patches = [patch.object(vl, 'supervisor_for', return_value=SimpleNamespace(state='ready')),
               patch.object(vl.VieneuLocalTts, 'synth', synth),
               patch.object(session_mod, 'StreamingVad',
                            side_effect=lambda cfg, on_prob=None: StreamingVad(cfg, on_prob, model=False))]
    for p in patches:
        p.start()
    h = Hooks()
    b = VoiceBridge(h, VoiceConfig(), stt=SimpleNamespace(), engine=vl.VieneuLocalTts(TtsConfig(voice='Mai Anh')))
    return b, h, ev, patches


def test_stop_session_while_preview_waits_first_byte_no_pcm():
    """Review la-brain 17:53: Dừng phiên / mất kết nối (app gọi set_listening(False)) lúc preview chờ byte đầu thì hủy
    preview; byte thả sau đó không xuống trang."""
    async def go():
        b, h, ev, patches = _preview_rig(3)
        try:
            await b.preview_voice(None, TEXT)
            st = b.session.stream
            await asyncio.wait_for(ev.started.wait(), TEST_WAIT_S)
            b.set_listening(False)                                  # như AppSession.stop_session / detach
            ev.release.set()
            ev.step.set()
            res = await asyncio.wait_for(st.done(), TEST_WAIT_S)
            await completed(ev.closed.wait())
            again = b.cancel_preview()
            out = (res, list(h.audio), ev.closed.is_set(), b.session.state, again)
            await b.close()
            return out
        finally:
            for p in patches:
                p.stop()
    res, audio, closed, state, again = asyncio.run(go())
    assert res.reason == 'user_stop' and not res.completed and closed
    assert audio == []
    assert state == 'idle'
    assert again is False, 'không còn preview để hủy'


def test_stop_session_while_preview_playing_no_more_pcm():
    """Preview đang phát (đã có PCM): set_listening(False) chặn PCM ngay từ lúc gọi, stream kết thúc user_stop."""
    async def go():
        b, h, ev, patches = _preview_rig(5)
        try:
            await b.preview_voice(None, TEXT)
            st = b.session.stream
            ev.release.set()
            await h.signals.until(lambda: bool(h.audio))
            n = len(h.audio)
            assert b.session.state == 'speaking'
            b.set_listening(False)
            for _ in range(5):
                ev.step.set()
                await asyncio.sleep(0)
            # trang giả xác nhận dừng để cancel không phải chờ hết 0,3 s
            await b.on_client({'type': 'tts_state', 'turn': st.turn_id, 'seg': 0, 'state': 'stopped', 'played_ms': 0})
            res = await asyncio.wait_for(st.done(), TEST_WAIT_S)
            await completed(ev.closed.wait())
            out = (n, list(h.audio), res, b.session.state,
                   [m for m in h.controls if m['type'] == 'tts_stop'])
            await b.close()
            return out
        finally:
            for p in patches:
                p.stop()
    n, audio, res, state, stops = asyncio.run(go())
    assert n >= 1
    assert len(audio) == n, f'có thêm {len(audio) - n} gói PCM sau khi dừng'
    assert res.reason == 'user_stop' and not res.completed
    assert stops and stops[0]['reason'] == 'user_stop' and stops[0]['preview'] is True
    assert state == 'idle'


def test_cancel_preview_does_not_touch_normal_answer(worker):
    """cancel_preview chỉ hủy preview; set_listening(False) không hủy câu trả lời thường (giữ hành vi cũ)."""
    cfg, _ = worker('c')

    async def go():
        b, h, *_ = make(cfg)
        st = b.speak(300)
        st.feed('Một câu trả lời thường đang đọc.')
        r = b.cancel_preview()
        b.set_listening(False)
        await h.signals.until(lambda: any(m.get('state') == 'thinking' for m in h.controls))
        live = not st._result.done() or (await st.done()).reason != 'user_stop'
        await st.cancel('superseded')
        await b.close()
        return r, live
    r, live = asyncio.run(go())
    assert r is False and live
