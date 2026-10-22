"""Test SpeechStream: không gọi API thật (FakeTts), trang và sổ ngân sách đều giả."""
import asyncio

import pytest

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

    async def send_audio(self, a):
        self.audio.append(a)

    async def send_control(self, m):
        self.controls.append(m)
        if self.auto_ack and m['type'] == 'tts_end':
            self.stream.on_client({'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'start'})
            self.stream.on_client({'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'end',
                                   'played_ms': m['samples'] * 1000 // 24000})

    async def emit(self, e):
        self.events.append(e)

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
        while not any(m['type'] == 'tts_end' for m in h.controls):
            await asyncio.sleep(0.01)
        seg0 = h.controls[1]
        s.on_client({'type': 'tts_state', 'turn': 7, 'seg': 0, 'state': 'start'})
        s.on_client({'type': 'tts_state', 'turn': 7, 'seg': 0, 'state': 'stopped',
                     'played_ms': seg0['samples'] * 1000 // 24000 // 2})   # nghe được nửa câu
        n_audio = len(h.audio)
        await s.cancel('barge_in')
        await asyncio.sleep(0.05)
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
    assert [x['cost_status'] for x in costs] == ['unknown', 'unknown', 'estimated']
    assert len({x['tts_request_id'] for x in costs}) == 3
    assert r.completed and r.sentences_played == 1
    assert len(h.ev('voice.notice')) == 2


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
        return await asyncio.wait_for(s.done(), 2)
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
        self.log = []

    async def reserve(self, rid, upper):
        ok = self.day_mode or self.used + upper <= self.cap
        self.log.append(('reserve', rid, round(upper, 2), ok, self.day_mode))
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
        await asyncio.sleep(0.05)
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
        h = Harness(eng, budget=gate)
        s = h.stream = SpeechStream(3, eng, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                    emit=h.emit, budget=gate, prefetch=True)
        s.feed('Một câu.')
        s.end()
        await asyncio.sleep(0.02)
        await s.promote()                      # promote stream TRƯỚC khi gate đổi chế độ
        await asyncio.sleep(0.02)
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
