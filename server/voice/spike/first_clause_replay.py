"""T5.70: phát lại offline luồng chữ đã ghi (sự kiện `delta` của SpeechStream.telemetry) qua SentenceSplitter thật với
ngưỡng khác (vd first_clause_min_chars 25 → 10) để biết đoạn đầu và lúc đoạn đầu sẵn sàng. Không TTS, không mạng.

Lúc sẵn sàng giả lập = t_ms của delta làm xuất hiện chỗ cắt đầu tiên có chữ đọc được (for_tts khác rỗng), vì
SpeechStream cắt và đặt first_sentence_ready_ms ngay trong feed() của delta đó. Nếu không delta nào tạo chỗ cắt thì
đoạn đầu ra lúc end() (flush): dùng `end_t_ms` (mốc sự kiện `end` của telemetry), không có thì None.

    from server.voice.spike.first_clause_replay import replay
    r = replay(deltas, first_clause_min_chars=10)   # deltas: [{'t_ms', 'text'}...] đúng thứ tự offset
"""
from __future__ import annotations

from server.voice.config import TtsConfig
from server.voice.textnorm import SentenceSplitter, for_tts


def deltas_from_telemetry(events: list[dict], stream_id: int | None = None) -> tuple[list[dict], float | None]:
    """Lọc delta của một stream (theo thứ tự offset) và mốc end. Lỗ hổng offset là log thiếu: báo lỗi, không đoán.
    Không ghép mốc giữa các stream (review la-qa 18:38): log có >1 stream_id thì bắt buộc chọn stream_id; mốc end phải
    thuộc đúng stream đó, chỉ một lần, và không sớm hơn delta cuối."""
    ids = {e.get('stream_id') for e in events}
    if stream_id is None:
        if len(ids) > 1:
            raise ValueError(f'log có {len(ids)} stream: phải chọn stream_id')
        stream_id = next(iter(ids), None)
    elif stream_id not in ids:
        raise ValueError(f'không có stream_id {stream_id} trong log')
    ev = [e for e in events if e.get('stream_id') == stream_id]
    ds = sorted((e for e in ev if e.get('ev') == 'delta'), key=lambda e: e['offset'])
    pos = 0
    for d in ds:
        if d['offset'] != pos:
            raise ValueError(f'thiếu delta: offset {d["offset"]} khác {pos}')
        pos += len(d['text'])
    ends = [e['t_ms'] for e in ev if e.get('ev') == 'end']
    if len(ends) > 1:
        raise ValueError(f'stream {stream_id} có {len(ends)} mốc end')
    end = ends[0] if ends else None
    if end is not None and ds and end < ds[-1]['t_ms']:
        raise ValueError(f'mốc end {end} sớm hơn delta cuối {ds[-1]["t_ms"]}')
    return [{'t_ms': d['t_ms'], 'text': d['text']} for d in ds], end


def replay(deltas: list[dict], first_clause_min_chars: int, first_max_chars: int | None = None,
           end_t_ms: float | None = None, any_comma: bool = False) -> dict:
    """Đoạn đầu (raw, say), lý do cắt, chỉ số delta và lúc sẵn sàng giả lập với ngưỡng cho trước."""
    if first_max_chars is None:
        first_max_chars = TtsConfig().first_segment_max_chars
    cuts: list[tuple[str, str]] = []
    sp = SentenceSplitter(first_clause_min_chars, first_max_chars=first_max_chars,
                          on_cut=lambda seg, why, info: cuts.append((seg, why)), any_comma=any_comma)
    for i, d in enumerate(deltas):
        n = len(cuts)
        sp.feed(d['text'])
        for seg, why in cuts[n:]:
            say = for_tts(seg)
            if say:
                return {'raw': seg, 'say': say, 'reason': why, 'delta_index': i, 'ready_t_ms': d['t_ms']}
    n = len(cuts)
    sp.flush()
    for seg, why in cuts[n:]:
        say = for_tts(seg)
        if say:
            return {'raw': seg, 'say': say, 'reason': why, 'delta_index': None, 'ready_t_ms': end_t_ms}
    return {'raw': None, 'say': None, 'reason': None, 'delta_index': None, 'ready_t_ms': None}
