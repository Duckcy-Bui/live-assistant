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
