"""Test SpeechStream: không gọi API thật (FakeTts), trang và sổ ngân sách đều giả."""
import asyncio

import pytest
from server.voice.tests.wait_helpers import Signals, TEST_WAIT_S, completed

from server.voice import speaker as speaker_mod
from server.voice.config import TtsConfig
from server.voice.speaker import SpeechStream
from server.voice.tts import FakeTts, FallbackTts, TtsError

TEXT = 'Bạn mở file README trước nhé. Rồi chạy npm install. Cuối cùng chạy npm test để kiểm tra.'


class Budget:
    def __init__(self, allow=True):
        self.allow = allow
        self.log = []

    async def reserve(self, rid, upper):
        self.log.append(('reserve', rid, upper))
        return self.allow

    def settle(self, rid, vnd, status):
        self.log.append(('settle', rid, status))

    def mark_unknown(self, rid):
        self.log.append(('unknown', rid))


class SlowFake(FakeTts):
    """FakeTts có độ trễ byte đầu theo câu, và đếm số câu đang tổng hợp cùng lúc."""

    def __init__(self, delays=None, **kw):
        super().__init__(ms_per_char=10, **kw)
        self.delays = delays or {}
        self.active = 0
        self.peak = 0
        self.n = 0

    async def synth(self, text, meta=None):
        k, self.n = self.n, self.n + 1
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(self.delays.get(k, 0.0))
            async for c in super().synth(text, meta):
                yield c
        finally:
            self.active -= 1


class Harness:
    def __init__(self, engine, cfg=None, budget=None, auto_ack=True):
        self.engine, self.cfg = engine, cfg or TtsConfig(engine='fake', timeout_s=1.0)
        self.budget = budget or Budget()
        self.auto_ack = auto_ack
        self.controls, self.audio, self.events, self.first = [], [], [], 0
        self.stream = None
        self.signals = Signals()

    async def send_audio(self, a):
        self.audio.append(a)
        self.signals.changed.set()

    async def send_control(self, m):
        self.controls.append(m)
        self.signals.changed.set()
        if self.auto_ack and m['type'] == 'tts_end':
            self.stream.on_client({'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'start'})
            self.stream.on_client({'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'end',
                                   'played_ms': m['samples'] * 1000 // 24000})

    async def emit(self, e):
        self.events.append(e)
        self.signals.changed.set()

    def start(self, turn=7):
        self.stream = SpeechStream(turn, self.engine, self.cfg, send_audio=self.send_audio,
                                   send_control=self.send_control, emit=self.emit, budget=self.budget,
                                   on_first_audio=self._first)
        return self.stream

    def _first(self):
        self.first += 1

    def ev(self, t):
        return [e for e in self.events if e['type'] == t]


def run(coro):
    return asyncio.run(coro)


def test_reads_sentences_in_order_and_completes():
    async def go():
        h = Harness(SlowFake())
        s = h.start()
        for i in range(0, len(TEXT), 7):
            s.feed(TEXT[i:i + 7])
            await asyncio.sleep(0)
        s.end()
        return h, await s.done()
    h, r = run(go())
    assert r.completed and r.sentences_total == 3 and r.sentences_played == 3
    assert r.spoken_text == TEXT
    kinds = [(m['type'], m.get('seg')) for m in h.controls]
    assert kinds == [('tts_start', 0), ('tts_end', 0), ('tts_start', 1), ('tts_end', 1), ('tts_start', 2), ('tts_end', 2)]
    assert h.controls[0]['text'] == 'Bạn mở file README trước nhé.' and h.controls[0]['rate'] == 24000
    assert all(len(a.pcm) <= 4800 and a.turn == 7 for a in h.audio)
    assert [a.seg for a in h.audio] == sorted(a.seg for a in h.audio)
    assert h.first == 1
    costs = h.ev('voice.cost')
    assert len(costs) == 3 and len({c['tts_request_id'] for c in costs}) == 3
    assert all(c['cost_status'] == 'estimated' and c['turn_id'] == 7 for c in costs)
    assert [x[0] for x in h.budget.log].count('reserve') == 3
    assert h.ev('assistant.speech_done')[0]['completed'] is True
    assert len(h.ev('assistant.speech_progress')) == 3


def test_order_kept_when_later_sentence_is_faster_and_inflight_limited():
    async def go():
        eng = SlowFake(delays={0: 0.15})  # câu đầu chậm hơn câu sau
        h = Harness(eng, TtsConfig(engine='fake', max_inflight=2, timeout_s=1.0))
        s = h.start()
        s.feed(TEXT)
        s.end()
        await s.done()
        return h, eng
    h, eng = run(go())
    assert [a.seg for a in h.audio] == sorted(a.seg for a in h.audio)
    assert eng.peak == 2


def test_cancel_midway_reports_only_heard_text():
    async def go():
        eng = SlowFake(delays={1: 5.0})   # câu 2 treo
        h = Harness(eng, TtsConfig(engine='fake', timeout_s=10.0), auto_ack=False)
        s = h.start()
        s.feed(TEXT)
        s.end()
        await h.signals.until(lambda: any(m['type'] == 'tts_end' for m in h.controls))
        seg0 = h.controls[1]
        s.on_client({'type': 'tts_state', 'turn': 7, 'seg': 0, 'state': 'start'})
        s.on_client({'type': 'tts_state', 'turn': 7, 'seg': 0, 'state': 'stopped',
                     'played_ms': seg0['samples'] * 1000 // 24000 // 2})   # nghe được nửa câu
        n_audio = len(h.audio)
        await s.cancel('barge_in')
        await h.signals.until(lambda: any(e.get('cost_status') == 'unknown' for e in h.ev('voice.cost')))
        return h, await s.done(), n_audio
    h, r, n_audio = run(go())
    assert not r.completed and r.reason == 'barge_in'
    assert r.spoken_text.endswith('…') and r.spoken_text.startswith('Bạn mở')
    assert len(r.spoken_text.split()) < len('Bạn mở file README trước nhé.'.split())
    assert h.controls[-1]['type'] == 'tts_stop' and h.controls[-1]['reason'] == 'barge_in'
    assert len(h.audio) == n_audio, 'không gửi thêm audio sau khi hủy'
    unknown = [c for c in h.ev('voice.cost') if c['cost_status'] == 'unknown']
    assert unknown and all(('unknown', c['tts_request_id']) in h.budget.log for c in unknown)
    assert h.ev('assistant.speech_done')[0]['completed'] is False


def test_budget_refused_skips_without_calling_api():
    async def go():
        eng = SlowFake()
        h = Harness(eng, budget=Budget(allow=False))
        s = h.start()
        s.feed('Một câu thôi.')
        s.end()
        return h, eng, await s.done()
    h, eng, r = run(go())
    assert eng.calls == [] and h.audio == []
    assert h.ev('voice.error')[0]['code'] == 'budget'
    assert r.sentences_played == 0 and r.spoken_text == ''


def test_fallback_chain_each_attempt_own_request_id():
    async def go():
        a = SlowFake(fail='before_first')
        b = SlowFake(fail='hang')
        c = SlowFake()
        chain = FallbackTts(a, FallbackTts(b, c))
        h = Harness(chain, TtsConfig(engine='fake', timeout_s=0.1))
        s = h.start()
        s.feed('Thử dự phòng nhé.')
        s.end()
        return h, (a, b, c), await s.done()
    h, (a, b, c), r = run(go())
    assert len(a.calls) == len(b.calls) == len(c.calls) == 1
    costs = h.ev('voice.cost')
    assert [x['attempt'] for x in costs] == [0, 1, 2]
    # T4.93: lỗi HTTP trước byte đầu = shop từ chối, chưa tạo audio -> 0đ final; treo rồi bị huỷ vẫn unknown
    assert [x['cost_status'] for x in costs] == ['final', 'unknown', 'estimated']
    assert costs[0]['rejected'] is True and costs[0]['vnd'] == 0
    assert len({x['tts_request_id'] for x in costs}) == 3
    assert r.completed and r.sentences_played == 1
    n = h.ev('voice.notice')
    assert len(n) == 1 and n[0]['engine'] == 'fake' and n[0]['seg'] == 0   # một notice: tầng thắng là dự phòng


def test_error_after_first_byte_no_fallback():
    async def go():
        a = SlowFake(fail='after_first')
        b = SlowFake()
        h = Harness(FallbackTts(a, b))
        s = h.start()
        s.feed('Một câu khá dài để có nhiều gói audio nhé.')
        s.end()
        return h, b, await s.done()
    h, b, r = run(go())
    assert b.calls == []
    assert h.ev('voice.error')[0]['code'] == 'tts_failed'
    assert [c['cost_status'] for c in h.ev('voice.cost')] == ['unknown']


def test_no_client_ack_finishes_after_grace(monkeypatch):
    monkeypatch.setattr(speaker_mod, 'ACK_GRACE_S', 0.05)

    async def go():
        h = Harness(SlowFake(), auto_ack=False)
        s = h.start()
        s.feed('Ngắn.')
        s.end()
        return await asyncio.wait_for(s.done(), TEST_WAIT_S)
    r = run(go())
    assert r.sentences_played == 0 and r.spoken_text == ''


def test_feed_after_cancel_ignored_and_markdown_normalized():
    async def go():
        eng = SlowFake()
        h = Harness(eng)
        s = h.start()
        s.feed('Xem **`node_modules`** nhé. ')
        s.end()
        await s.done()
        s.feed('không được đọc.')
        return eng
    eng = run(go())
    assert eng.calls == ['Xem node modules nhé.']


# ---------- L-27: hoãn câu soạn sẵn bị trần lượt từ chối ----------

class TurnGate:
    """Giả TurnBudgetGate: trước promote chỉ cho bucket soạn sẵn `cap`; sau gate.promote() dùng ngân sách ngày."""

    def __init__(self, cap, used=0.0):
        self.cap, self.used, self.day_mode = cap, used, False
        self.signals = Signals()
        self.log = []

    async def reserve(self, rid, upper):
        ok = self.day_mode or self.used + upper <= self.cap
        self.log.append(('reserve', rid, round(upper, 2), ok, self.day_mode))
        self.signals.changed.set()
        if ok and not self.day_mode:
            self.used += upper
        return ok

    def settle(self, rid, vnd, status):
        self.log.append(('settle', rid, status))

    def mark_unknown(self, rid):
        self.log.append(('unknown', rid))

    def promote(self):
        self.day_mode = True


def test_l27_prefetch_refused_is_deferred_not_dropped():
    async def go():
        gate = TurnGate(cap=20, used=19.9)    # LLM có ảnh đã giữ gần hết 20đ
        eng = SlowFake()
        eng.cost_vnd = lambda text, ms, usage=None: 10.5
        h = Harness(eng, budget=gate)
        s = h.stream = SpeechStream(3, eng, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                    emit=h.emit, budget=gate, prefetch=True)
        s.feed('Câu đầu soạn sẵn. Câu hai.')
        s.end()
        await gate.signals.until(lambda: bool(gate.log))
        assert eng.calls == [] and h.audio == [], 'bị từ chối lúc soạn sẵn: chưa gọi TTS'
        gate.promote()                         # brain đổi gate sang ngân sách ngày rồi promote stream
        await s.promote()
        return h, gate, eng, await s.done()
    h, gate, eng, r = run(go())
    assert r.completed and r.sentences_played == 2 and r.failed_segs == [] and r.deferred == 1
    assert sorted(eng.calls) == sorted(['Câu đầu soạn sẵn.', 'Câu hai.'])
    assert [c['seg'] for c in h.controls if c['type'] == 'tts_start'] == [0, 1]   # phát vẫn đúng thứ tự
    assert not any(e['type'] == 'voice.error' for e in h.events)
    refused = [x for x in gate.log if x[0] == 'reserve' and not x[3]]
    assert len(refused) == 1 and refused[0][4] is False


def test_l27_promote_before_gate_switch_still_retries():
    async def go():
        gate = TurnGate(cap=0)
        eng = SlowFake()
        eng.cost_vnd = lambda *_a, **_kw: 1.0  # Giá giả dương: FakeTts 0đ không thể bị quỹ0 từ chối.
        h = Harness(eng, budget=gate)
        s = h.stream = SpeechStream(3, eng, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                    emit=h.emit, budget=gate, prefetch=True)
        s.feed('Một câu.')
        s.end()
        await gate.signals.until(lambda: len(gate.log) >= 1)
        assert s.deferred == 1
        await s.promote()                      # promote stream TRƯỚC khi gate đổi chế độ
        await gate.signals.until(lambda: len(gate.log) >= 2)
        gate.promote()
        return await s.done()
    r = run(go())
    assert r.sentences_played == 1 and r.failed_segs == []


def test_after_promote_day_budget_refusal_skips_with_seg():
    async def go():
        h = Harness(SlowFake(), budget=Budget(allow=False))
        s = h.start()                          # không soạn sẵn: bị từ chối là hết tiền ngày thật
        s.feed('Một câu.')
        s.end()
        return h, await s.done()
    h, r = run(go())
    assert r.failed_segs == [0] and h.ev('voice.error')[0]['seg'] == 0


def test_tts_errors_logged_without_text(caplog):
    import logging
    caplog.set_level(logging.WARNING, logger='server.voice.tts')

    async def go():
        a = SlowFake(fail='before_first', fail_status=503)
        b = SlowFake()
        h = Harness(FallbackTts(a, b))
        s = h.start()
        s.feed('Bí mật không được vào log.')
        s.end()
        await s.done()
    run(go())
    msgs = [r.getMessage() for r in caplog.records]
    assert any('tts lỗi: engine=fake' in m and 'seg=0' in m and 'status=503' in m and 'kind=http' in m for m in msgs)
    assert any('tts chuyển dự phòng: fake -> fake' in m for m in msgs)
    assert not any('Bí mật' in m for m in msgs)


# ---------- L-29: hedge so le ----------

class Delayed(SlowFake):
    """Byte đầu sau `first_s` giây (hoặc treo nếu None)."""

    def __init__(self, name, first_s, **kw):
        super().__init__(**kw)
        self.name, self.first_s = name, first_s
        self.started = asyncio.Event()

    async def synth(self, text, meta=None):
        self.calls.append(text)
        self.started.set()
        if meta is not None:
            meta.update(engine=self.name, model=self.name)
        await asyncio.sleep(self.first_s if self.first_s is not None else 3600)
        yield b'\x01\x00' * 2400
        yield b'\x01\x00' * 2400


def hedge_cfg(**kw):
    return TtsConfig(engine='fake', timeout_s=5.0, hedge_first_s=(0.10, 0.25), hedge_rest_s=(0.30, 0.60), **kw)


def chain(*engines):
    e = engines[-1]
    for x in reversed(engines[:-1]):
        e = FallbackTts(x, e)
    return e


def run_hedge(engines, text='Một câu.', cfg=None, prefetch=False, promote_after=None):
    async def go():
        h = Harness(chain(*engines), cfg or hedge_cfg())
        st = h.stream = SpeechStream(1, h.engine, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                     emit=h.emit, budget=h.budget, prefetch=prefetch)
        t0 = asyncio.get_running_loop().time()
        st.feed(text)
        st.end()
        if promote_after is not None:
            await asyncio.sleep(promote_after)
            await st.promote()
        res = await st.done()
        first = next(i for i, m in enumerate(h.controls) if m['type'] == 'tts_start')
        return h, res, st.timing, t0
    return asyncio.run(go())


def test_hedge_seg0_gemini_at_first_mark_wins_when_primary_hangs():
    a, b, c = Delayed('openai', None), Delayed('gemini', 0.05), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([a, b, c])
    assert res.completed and res.sentences_played == 1
    assert c.calls == [], 'gemini thắng trước mốc 0,25 s nên không gọi piper'
    costs = {x['engine']: x['cost_status'] for x in h.ev('voice.cost')}
    assert costs == {'openai': 'unknown', 'gemini': 'estimated'}      # bản thua vẫn ghi tiền (mark_unknown)
    assert ('unknown', next(x['tts_request_id'] for x in h.ev('voice.cost') if x['engine'] == 'openai')) in h.budget.log
    lat = timing['tts_api_first_byte_ms'] - timing['tts_request_ms']
    assert 140 <= lat <= 400, lat                                       # ≈ 0,10 s hedge + 0,05 s gemini
    assert h.ev('voice.notice')[0]['engine'] == 'gemini'


def test_hedge_piper_at_second_mark():
    a, b, c = Delayed('openai', None), Delayed('gemini', None), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([a, b, c])
    lat = timing['tts_api_first_byte_ms'] - timing['tts_request_ms']
    assert res.completed and 240 <= lat <= 450, lat
    assert {x['engine']: x['cost_status'] for x in h.ev('voice.cost')} == {
        'openai': 'unknown', 'gemini': 'unknown', 'piper': 'estimated'}


def test_primary_fast_no_hedge():
    a, b = Delayed('openai', 0.02), Delayed('gemini', 0.0)
    h, res, _, _ = run_hedge([a, b])
    assert b.calls == [] and h.ev('voice.notice') == []


def test_primary_wins_after_hedge_started_cancels_hedge():
    a, b = Delayed('openai', 0.15), Delayed('gemini', 0.5)
    h, res, _, _ = run_hedge([a, b])
    assert len(b.calls) == 1, 'hedge đã bắn ở 0,10 s'
    assert {x['engine']: x['cost_status'] for x in h.ev('voice.cost')} == {'openai': 'estimated', 'gemini': 'unknown'}
    assert h.ev('voice.notice') == []


def test_later_segments_use_rest_marks():
    a, b = Delayed('openai', None), Delayed('gemini', 0.0)
    h, res, _, _ = run_hedge([a, b], text='Câu một. Câu hai.')
    # câu 0 hedge ở 0,10 s; câu 1 phải chờ tới 0,30 s mới hedge
    assert res.sentences_played == 2
    assert len(b.calls) == 2


def test_no_hedge_while_prefetching_clock_restarts_at_promote():
    a, b = Delayed('openai', None), Delayed('gemini', 0.0)
    h, res, timing, t0 = run_hedge([a, b], prefetch=True, promote_after=0.4)
    assert res.completed
    # chưa promote thì không hedge; hedge ở promote + 0,10 s
    wait = (timing['tts_api_first_byte_ms'] - timing['promote_ms'])
    assert 80 <= wait <= 300, wait


def test_error_before_first_byte_skips_wait():
    a = SlowFake(fail='before_first', fail_status=503)
    b = Delayed('gemini', 0.0)
    h, res, timing, _ = run_hedge([a, b])
    lat = timing['tts_api_first_byte_ms'] - timing['tts_request_ms']
    assert lat < 80, 'lỗi ngay thì sang tầng sau ngay, không chờ mốc hedge'


# ---------- đếm câu chưa phát (baseline N01: huỷ ở chốt chặn 12 s trước khi có audio) ----------

def test_cancel_before_any_audio_marks_segments_cancelled():
    async def go():
        h = Harness(Delayed('openai', None), TtsConfig(engine='fake', timeout_s=30, hedge_first_s=(), hedge_rest_s=()))
        s = h.start()
        s.feed('Câu một. Câu hai. Câu ba.')
        s.end()
        await completed(h.engine.started.wait())
        await s.cancel('timeout')          # brain huỷ ở chốt chặn 12 s
        return await s.done()
    r = run(go())
    assert r.sentences_total == 3 and r.sentences_played == 0 and r.failed_segs == []
    assert r.seg_status == ['cancelled'] * 3 and r.unplayed_segs == [0, 1, 2] and r.reason == 'timeout'


def test_seg_status_mixed():
    async def go():
        h = Harness(SlowFake(), auto_ack=False)
        s = h.start()
        s.feed('Câu một. Câu hai. Câu ba.')
        s.end()
        await h.signals.until(lambda: sum(m['type'] == 'tts_end' for m in h.controls) == 3)
        s.on_client({'type': 'tts_state', 'turn': 7, 'seg': 0, 'state': 'end', 'played_ms': 100})
        s.on_client({'type': 'tts_state', 'turn': 7, 'seg': 1, 'state': 'start'})
        await s.cancel('barge_in')
        return await s.done()
    r = run(go())
    assert r.seg_status == ['played', 'partial', 'unacked'] and r.unplayed_segs == [1, 2]


# ---------- feed_sentence (la-brain T5.6: câu quan sát là một đoạn TTS) ----------

def test_feed_sentence_is_one_segment_one_request():
    text = 'Màn hình đang báo lỗi build; dòng 42 thiếu dấu chấm phẩy, bạn sửa rồi chạy lại npm test nhé.'
    async def go():
        eng = SlowFake()
        h = Harness(eng)
        s = h.start()
        s.feed_sentence(text)
        s.end()
        return h, eng, await s.done()
    h, eng, r = run(go())
    from server.voice.textnorm import for_tts
    assert eng.calls == [for_tts(text)] and 'bốn mươi hai' in eng.calls[0]      # T4.59: số đọc thành chữ
    assert r.sentences_total == 1 and r.sentences_played == 1
    assert [m['seg'] for m in h.controls if m['type'] == 'tts_start'] == [0]
    assert len([c for c in h.ev('voice.cost')]) == 1


def test_feed_sentence_keeps_prefetch_budget_and_race():
    async def go():
        gate = TurnGate(cap=-1)                           # mọi reserve lúc soạn sẵn đều bị từ chối
        a, b = Delayed('openai', None), Delayed('piper', 0.0)
        h = Harness(chain(a, b), hedge_cfg(), budget=gate)
        s = h.stream = SpeechStream(1, h.engine, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                    emit=h.emit, budget=gate, prefetch=True)
        s.feed_sentence('Câu quan sát; có dấu chấm phẩy nhưng vẫn là một đoạn.')
        s.end()
        await gate.signals.until(lambda: bool(gate.log))
        assert a.calls == [] and h.audio == []            # đang soạn sẵn và bị trần từ chối: hoãn (L-27)
        gate.promote()
        await s.promote()
        return h, a, b, await s.done()
    h, a, b, r = run(go())
    assert r.sentences_total == 1 and r.sentences_played == 1 and r.deferred >= 1
    assert len(a.calls) == 1 and len(b.calls) == 1        # openai treo -> piper thắng ở mốc hedge (L-29)


def test_feed_sentence_after_cancel_ignored():
    async def go():
        eng = SlowFake()
        h = Harness(eng)
        s = h.start()
        await s.cancel('user_stop')
        s.feed_sentence('Không được đọc.')
        return eng
    assert run(go()).calls == []


# ---------- T4.22: request openai bị huỷ được settle theo giá đủ ----------

def test_cancelled_openai_loser_settled_full_price_not_unknown():
    from server.voice.tts.openai import OpenAiTts

    class OpenAiLike(Delayed):
        cancel_billing = 'full'

        def cost_vnd(self, text, audio_ms, usage=None):
            return audio_ms / 1000.0          # 1đ mỗi giây audio, cho dễ kiểm

        def full_cost_vnd(self, text):
            return self.cost_vnd(text, len(text) * 70)
    a, b = OpenAiLike('openai', None), Delayed('piper', 0.0)
    h, res, _, _ = run_hedge([a, b], text='Một câu ngắn.')
    costs = {x['engine']: x for x in h.ev('voice.cost')}
    assert costs['openai']['cost_status'] == 'estimated' and costs['openai']['billing_assumed'] == 'full_on_cancel'
    assert costs['openai']['vnd'] == pytest.approx(len('Một câu ngắn.') * 70 / 1000, abs=1e-3)
    statuses = [x[0] for x in h.budget.log if x[1] == costs['openai']['tts_request_id']]
    assert 'unknown' not in statuses and 'settle' in statuses
    assert res.cost_unknown == 0
    assert OpenAiTts.cancel_billing == 'full'


def test_cancelled_local_engine_settles_zero():
    class PiperLike(Delayed):
        cancel_billing = 'free'
    a, b = Delayed('openai', 0.15), PiperLike('piper', None)
    h, res, _, _ = run_hedge([a, b])          # piper bắn ở 0,10 s rồi thua openai ở 0,15 s
    rid = [x for x in h.budget.log if x[0] == 'reserve']
    assert len(rid) == 2
    piper_id = rid[1][1]
    assert ('settle', piper_id, 'final') in h.budget.log and ('unknown', piper_id) not in h.budget.log


# ---------- L-37: mốc thật của config.toml (VieNeu → shop lúc 1,0 s → Piper lúc 2,8 s cho câu đầu) ----------

def _project_tts():
    from server.voice.config import REPO_ROOT, load_voice_config
    cfg = load_voice_config(REPO_ROOT / 'config/config.toml').tts
    assert tuple(cfg.hedge_first_s) == (1.0, 2.8) and tuple(cfg.hedge_rest_s) == (-0.5, 1.5)
    return cfg


def test_l37_vieneu_fast_no_hedge():
    v, o, p = Delayed('vieneu_local', 0.1), Delayed('openai', 0.0), Delayed('piper', 0.0)
    h, res, _, _ = run_hedge([v, o, p], cfg=_project_tts())
    assert o.calls == [] and p.calls == [] and h.ev('voice.notice') == []


def test_l37_shop_at_1_0s_when_vieneu_silent():
    v, o, p = Delayed('vieneu_local', None), Delayed('openai', 0.3), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([v, o, p], cfg=_project_tts())
    lat = (timing['tts_api_first_byte_ms'] - timing['tts_request_ms']) / 1000
    assert 1.25 <= lat <= 1.6, lat                      # shop bắt đầu ở 1,0 s, ra byte đầu sau 0,3 s
    assert p.calls == [] and h.ev('voice.notice')[0]['engine'] == 'openai'


def test_l37_piper_at_2_8s_when_both_silent():
    v, o, p = Delayed('vieneu_local', None), Delayed('openai', None), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([v, o, p], cfg=_project_tts())
    lat = (timing['tts_api_first_byte_ms'] - timing['tts_request_ms']) / 1000
    assert 2.75 <= lat <= 3.1, lat
    assert res.completed and h.ev('voice.notice')[0]['engine'] == 'piper'



def test_voice_cost_has_credit_and_one_event_per_request():
    class PiperLike(Delayed):
        cancel_billing = 'free'
    a, b = Delayed('openai', 0.15), PiperLike('piper', None)
    h, res, _, _ = run_hedge([a, b])
    costs = h.ev('voice.cost')
    reserved = [x[1] for x in h.budget.log if x[0] == 'reserve']
    assert sorted(c['tts_request_id'] for c in costs) == sorted(reserved)       # đúng 1 event mỗi request
    assert all('credit_usd' in c and c['turn_id'] == 1 for c in costs if c['vnd'] is not None)
