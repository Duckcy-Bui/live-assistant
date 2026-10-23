"""T5.70: hook đo cho harness A/B (la-brain): SentenceSplitter.on_cut, SpeechStream.telemetry, VoiceSession.speech_telemetry.
Mặc định None: không đổi hành vi. Không GPU, không API (TTS giả)."""
import asyncio

import pytest

from server.voice.config import TtsConfig
from server.voice import textnorm
from server.voice.textnorm import CUT_REASONS, SentenceSplitter
from server.voice.tests.test_speaker import Harness, SlowFake

CFG = TtsConfig()
LONG = ('ab ' * 45).strip()                     # 134 ký tự, không dấu phẩy


def cut(text, step=None, **kw):
    seen = []
    sp = SentenceSplitter(CFG.first_clause_min_chars, first_max_chars=CFG.first_segment_max_chars,
                          on_cut=lambda seg, why, info: seen.append((seg, why, info)), **kw)
    out = []
    if step:
        for i in range(0, len(text), step):
            out += sp.feed(text[i:i + step])
    else:
        out += sp.feed(text)
    out += sp.flush()
    return out, seen


# (lý do, chữ, đoạn được cắt với lý do đó)
CASES = [
    ('newline', 'Dòng thứ nhất\nDòng thứ hai', 'Dòng thứ nhất'),
    ('end_punct', 'Câu thứ nhất. Câu thứ hai', 'Câu thứ nhất.'),
    ('first_comma', 'Một mệnh đề đủ dài hơn hai lăm ký tự, rồi tiếp', 'Một mệnh đề đủ dài hơn hai lăm ký tự,'),
    ('cap_comma', 'Ừ, mình xem rồi, lỗi nằm ở dòng cấu hình cổng của máy chủ cơ sở dữ liệu đang chạy. Tiếp.',
     'Ừ, mình xem rồi,'),
    ('overlong_comma', ('cd ' * 25) + ', ' + ('ef ' * 25) + 'xong.', ('cd ' * 25).strip() + ' ,'),
    ('hard_after_token', 'Tài liệu ở https://example.com/huong-dan/cai-dat/chi-tiet/phan-mot.html có giải thích kỹ cách '
     'cấu hình biến môi trường cho dự án này đấy bạn. Đọc nhé.',
     'Tài liệu ở https://example.com/huong-dan/cai-dat/chi-tiet/phan-mot.html'),
    ('hard_space', LONG + '. Hết.', ('ab ' * 20).strip()),
    # Không có dấu chấm cuối: dấu kết câu nằm cuối bộ đệm làm _natural_cut trả None trước luật max_chars (hành vi có sẵn,
    # chỉ lộ ra khi nhận cả khối một lần; chữ đến dần thì luật max_chars chạy trước khi dấu chấm tới).
    ('max_chars_comma', 'Mở đầu. ' + ('gh ' * 60) + ', ' + ('ij ' * 20) + 'xong', ('gh ' * 60).strip() + ' ,'),
    ('max_chars_space', 'Mở đầu. ' + ('kl ' * 80) + 'xong', ('kl ' * 66).strip()),
    ('max_chars_limit', 'Mở đầu. ' + 'x' * 210 + ' xong', 'x' * 199),   # bộ đệm còn khoảng trắng đầu sau lần cắt trước
    ('flush', 'Không có dấu kết câu', 'Không có dấu kết câu'),
]


@pytest.mark.parametrize('why,text,seg', CASES, ids=[c[0] for c in CASES])
def test_each_reason_from_real_branch(why, text, seg):
    out, seen = cut(text)
    assert (seg, why) in [(s, w) for s, w, _ in seen], seen
    assert [s for s, _, _ in seen] == out, 'mỗi đoạn trả ra có đúng một on_cut'
    for s, w, info in seen:
        assert w in CUT_REASONS and set(info) == {'cut_index', 'buf_len', 'emitted_index'}
    assert [i['emitted_index'] for _, _, i in seen] == list(range(len(out)))


def test_hard_limit_label_on_defensive_branch(monkeypatch):
    """hard_limit không tới được bằng chữ thật (phần trước ≥15 ký tự luôn có khoảng trắng); ép nhánh để giữ tên."""
    monkeypatch.setattr(textnorm, '_space_before', lambda text, end: -1)
    _, seen = cut(('mn ' * 10) + 'o' * 120 + '. Hết.')
    assert seen[0][1] == 'hard_limit' and len(seen[0][0]) == CFG.first_segment_max_chars


@pytest.mark.parametrize('why,text,seg', CASES, ids=[c[0] for c in CASES])
def test_stream_3_chars_same_as_whole(why, text, seg):
    whole, seen_whole = cut(text)
    streamed, seen_stream = cut(text, step=3)
    assert streamed == whole
    if why == 'overlong_comma':
        # Cùng đoạn, khác nhánh: chữ đến dần thì dấu phẩy tới trước dấu chấm nên _natural_cut trả first_comma (đã > trần,
        # ≤ 2 × trần); overlong_comma chỉ có khi một khối chứa cả dấu chấm sau 2 × trần. Nhãn vẫn là nhánh thật.
        assert [w for _, w, _ in seen_stream][0] == 'first_comma'
    else:
        assert [w for _, w, _ in seen_stream] == [w for _, w, _ in seen_whole]


def test_on_cut_none_output_identical():
    for _, text, _ in CASES:
        sp = SentenceSplitter(CFG.first_clause_min_chars, first_max_chars=CFG.first_segment_max_chars)
        assert sp.feed(text) + sp.flush() == cut(text)[0]


TEXT = 'Bạn mở file README trước nhé. Sau đó chạy npm install, rồi chạy lại.\n```\nrm -rf x\n```'


async def _speak(telemetry, step=7, prefetch=False):
    h = Harness(SlowFake())
    s = h.stream = __import__('server.voice.speaker', fromlist=['SpeechStream']).SpeechStream(
        7, h.engine, h.cfg, send_audio=h.send_audio, send_control=h.send_control, emit=h.emit, budget=h.budget,
        on_first_audio=h._first, prefetch=prefetch, telemetry=telemetry)
    for i in range(0, len(TEXT), step):
        s.feed(TEXT[i:i + step])
        await asyncio.sleep(0)
    if prefetch:
        await s.promote()
    s.end()
    r = await s.done()
    return h, s, r


def test_telemetry_none_and_on_give_identical_output():
    async def go():
        off = await _speak(None)
        ev = []
        on = await _speak(ev.append)
        return off, on, ev
    (h0, s0, r0), (h1, s1, r1), ev = asyncio.run(go())
    strip = lambda c: [{k: v for k, v in m.items() if k != 't_ms'} for m in c]   # noqa: E731
    assert strip(h0.controls) == strip(h1.controls)
    assert [(a.seg, a.pcm) for a in h0.audio] == [(a.seg, a.pcm) for a in h1.audio]
    assert (r0.spoken_text, r0.sentences_total) == (r1.spoken_text, r1.sentences_total)
    assert sorted(s0.timing) == sorted(s1.timing)
    assert ev, 'có sự kiện đo khi bật'


def test_events_shape_offsets_and_first_ready_time():
    async def go():
        ev = []
        _, s, _ = await _speak(ev.append, prefetch=True)
        return s, ev
    s, ev = asyncio.run(go())
    assert all({'ev', 'turn_id', 'stream_id', 't_ms', 't_mono_ns'} <= set(e) for e in ev)
    assert {e['turn_id'] for e in ev} == {7} and {e['stream_id'] for e in ev} == {s.stream_id}
    kinds = [e['ev'] for e in ev]
    assert kinds[0] == 'stream_start' and ev[0]['prefetch'] is True
    assert 'promote' in kinds and kinds[-1] == 'end'
    deltas = [e for e in ev if e['ev'] == 'delta']
    assert ''.join(d['text'] for d in deltas) == TEXT                       # replay được nguyên văn
    assert [d['offset'] for d in deltas] == list(range(0, len(TEXT), 7))
    cuts = [e for e in ev if e['ev'] == 'cut']
    segs = [e for e in ev if e['ev'] == 'segment']
    assert [c['piece'] for c in cuts] == [g['piece'] for g in segs] == list(range(len(segs)))
    # dòng ``` không có chữ nên splitter bỏ, không có cut/segment
    assert [c['reason'] for c in cuts] == ['end_punct', 'end_punct', 'newline']
    assert [g['seg'] for g in segs] == [0, 1, 2] and not any(g['skipped_empty'] for g in segs)
    assert segs[0]['raw'] == 'Bạn mở file README trước nhé.' and segs[2]['say'] == 'rm gạch rf x'
    first = next(g for g in segs if g['say'])
    assert first['t_ms'] == s.timing['first_sentence_ready_ms']


def test_stream_ids_differ_per_stream_and_errors_in_callback_ignored():
    async def go():
        def boom(_e):
            raise RuntimeError('x')
        _, a, ra = await _speak(boom)
        _, b, _ = await _speak(None)
        return a, b, ra
    a, b, ra = asyncio.run(go())
    assert a.stream_id != b.stream_id and ra.completed


def test_voice_session_passes_speech_telemetry():
    from server.voice.tests.test_session import Rig

    async def go():
        r = Rig()
        s = r.make()
        ev = []
        s.speech_telemetry = ev.append
        st = s.speak(5)
        st.feed('Xin chào.')
        st.end()
        await st.done()
        return st, ev
    st, ev = asyncio.run(go())
    assert st.telemetry is not None and ev and ev[0]['turn_id'] == 5


def test_segment_skipped_empty_when_for_tts_removes_all():
    """Đoạn có chữ (\\w) theo splitter nhưng for_tts làm rỗng: vẫn có segment với skipped_empty=True, seg=None,
    không vào segs và không đặt first_sentence_ready_ms."""
    async def go():
        ev = []
        h = Harness(SlowFake())
        from server.voice.speaker import SpeechStream
        s = h.stream = SpeechStream(3, h.engine, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                    emit=h.emit, budget=h.budget, telemetry=ev.append)
        s.feed('**__**\nCâu thật.')
        s.end()
        await s.done()
        return s, ev
    s, ev = asyncio.run(go())
    segs = [e for e in ev if e['ev'] == 'segment']
    assert segs[0]['skipped_empty'] is True and segs[0]['seg'] is None and segs[0]['say'] == ''
    assert segs[1]['seg'] == 0 and s.timing['first_sentence_ready_ms'] == segs[1]['t_ms']


def test_cut_piece_matches_segment_piece_when_one_delta_yields_many():
    """Review la-qa 18:38: một delta cho nhiều đoạn thì cut.piece phải khớp segment.piece (trước đây [0, 0] vs [0, 1])."""
    async def go(text):
        ev = []
        h = Harness(SlowFake())
        from server.voice.speaker import SpeechStream
        s = h.stream = SpeechStream(4, h.engine, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                    emit=h.emit, budget=h.budget, telemetry=ev.append)
        s.feed(text)
        s.end()
        await s.done()
        return ev
    for text in ('Câu một. Câu hai. ', '**__**\nCâu thật. '):
        ev = asyncio.run(go(text))
        cuts = [e for e in ev if e['ev'] == 'cut']
        segs = [e for e in ev if e['ev'] == 'segment']
        assert [c['piece'] for c in cuts] == [g['piece'] for g in segs] == [0, 1], text
        assert [c['emitted_index'] for c in cuts] == [0, 1]
        first = next(g for g in segs if g['say'])
        assert any(c['piece'] == first['piece'] for c in cuts), 'đoạn đọc được đầu tiên có cut tương ứng'
