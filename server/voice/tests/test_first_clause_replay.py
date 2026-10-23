"""T5.70: phát lại 25 → 10 trên luồng chữ giả bằng hook đo (SpeechStream.telemetry + SentenceSplitter.on_cut).
CPU, TTS giả, không GPU/API."""
import asyncio

import pytest

from server.voice.spike.first_clause_replay import deltas_from_telemetry, replay
from server.voice.speaker import SpeechStream
from server.voice.tests.test_speaker import Harness, SlowFake


def stream(text, step=3, t0=1000.0, ms_per_delta=12.5):
    """Luồng delta giả: mỗi delta `step` ký tự, cách nhau ms_per_delta (≈ 240 ký tự/s với step 3)."""
    return [{'t_ms': t0 + k * ms_per_delta, 'text': text[i:i + step]} for k, i in enumerate(range(0, len(text), step))]


# (tên, chữ, đoạn đầu ở 25, đoạn đầu ở 10)
CASES = [
    # phẩy ở ký tự 12: 25 chờ hết câu, 10 cắt ở phẩy
    ('phay_som', 'Mình xem rồi, lỗi nằm ở dòng cấu hình cổng của máy chủ. Bạn mở file nhé.',
     'Mình xem rồi, lỗi nằm ở dòng cấu hình cổng của máy chủ.', 'Mình xem rồi,'),
    # phẩy ở ký tự 30: cả hai cắt ở đó
    ('phay_xa', 'Lỗi này do thiếu thư viện requests, bạn cài thêm bằng pip là xong.',
     'Lỗi này do thiếu thư viện requests,', 'Lỗi này do thiếu thư viện requests,'),
    # không phẩy, câu ngắn: như nhau
    ('khong_phay', 'Được rồi. Mình mở terminal ngay đây.', 'Được rồi.', 'Được rồi.'),
    # phẩy dưới 10 ký tự ("Ừ,"): cả hai không cắt ở đó
    ('phay_qua_ngan', 'Ừ, để mình kiểm tra lại dòng lệnh trong terminal. Xong ngay.',
     'Ừ, để mình kiểm tra lại dòng lệnh trong terminal.', 'Ừ, để mình kiểm tra lại dòng lệnh trong terminal.'),
    # hai phẩy: luật cắt sớm chỉ xét dấu phẩy ĐẦU TIÊN (ký tự 20 < 25), nên ở 25 phẩy thứ hai (ký tự 40) chỉ được cắt
    # khi chữ vượt first_segment_max_chars 60 (cap_comma), muộn hơn ~20 ký tự; 10 cắt ở phẩy thứ nhất
    ('hai_phay', 'Bạn mở file cấu hình, tìm dòng cổng mạng, rồi đổi thành 8080 nhé.',
     'Bạn mở file cấu hình, tìm dòng cổng mạng,', 'Bạn mở file cấu hình,'),
]


@pytest.mark.parametrize('name,text,at25,at10', CASES, ids=[c[0] for c in CASES])
def test_replay_25_vs_10_first_segment_and_time(name, text, at25, at10):
    ds = stream(text)
    r25, r10 = replay(ds, 25), replay(ds, 10)
    assert (r25['raw'], r10['raw']) == (at25, at10)
    # lúc sẵn sàng = t_ms của delta chứa ký tự làm lộ chỗ cắt; ngưỡng thấp hơn không bao giờ muộn hơn
    assert r10['ready_t_ms'] <= r25['ready_t_ms']
    for r, seg in ((r25, at25), (r10, at10)):
        if r['reason'] == 'cap_comma':
            seen = 60 + 1                                  # cần thấy ký tự thứ first_max + 1
        else:
            seen = text.index(seg) + len(seg)              # cần thấy ký tự ngay sau đoạn (khoảng trắng)
        assert r['delta_index'] == min(len(ds) - 1, seen // 3), (name, r)
    saved = r25['ready_t_ms'] - r10['ready_t_ms']
    assert (saved > 0) == (at25 != at10)
    if name == 'hai_phay':
        assert (r25['reason'], r10['reason']) == ('cap_comma', 'first_comma')


def test_replay_matches_live_stream_at_25():
    """Ghi telemetry từ SpeechStream thật (ngưỡng 25 của config), phát lại ở 25: cùng đoạn đầu; mốc sẵn sàng live
    (first_sentence_ready_ms) nằm trong khoảng delta làm lộ chỗ cắt."""
    text = CASES[0][1]

    async def go():
        ev = []
        h = Harness(SlowFake())
        s = h.stream = SpeechStream(9, h.engine, h.cfg, send_audio=h.send_audio, send_control=h.send_control,
                                    emit=h.emit, budget=h.budget, telemetry=ev.append)
        for i in range(0, len(text), 3):
            s.feed(text[i:i + 3])
            await asyncio.sleep(0.002)
        s.end()
        await s.done()
        return s, ev
    s, ev = asyncio.run(go())
    ds, end = deltas_from_telemetry(ev, s.stream_id)
    assert ''.join(d['text'] for d in ds) == text
    r = replay(ds, h_cfg_min := s.cfg.first_clause_min_chars, end_t_ms=end)
    live_first = next(e for e in ev if e['ev'] == 'segment' and e['say'])
    assert r['raw'] == live_first['raw'] and h_cfg_min == 25
    i = r['delta_index']
    assert ds[i]['t_ms'] <= s.timing['first_sentence_ready_ms'] < (ds[i + 1]['t_ms'] if i + 1 < len(ds) else float('inf'))


def test_flush_only_uses_end_time_and_gap_is_error():
    ds = stream('Không có dấu kết câu nào ở đây')
    r = replay(ds, 10, end_t_ms=5000.0)
    assert r['reason'] == 'flush' and r['delta_index'] is None and r['ready_t_ms'] == 5000.0
    ev = [{'ev': 'delta', 'stream_id': 1, 'offset': 0, 't_ms': 1.0, 'text': 'abc'},
          {'ev': 'delta', 'stream_id': 1, 'offset': 5, 't_ms': 2.0, 'text': 'def'}]
    with pytest.raises(ValueError, match='thiếu delta'):
        deltas_from_telemetry(ev, 1)
