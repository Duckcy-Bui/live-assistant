"""T5.68: chỉ metadata đo, không suy từ độ trễ và không lưu transcript."""
import math

FIELDS = ('stt_source', 'stt_wait_ms', 'stt_early_busy_at_commit', 'voice_after_pause_ms')
SOURCES = {'given', 'full', 'early', 'early_short_tail', 'hint'}


def stt_metadata(event):
    source = event.get('stt_source')
    wait = event.get('stt_wait_ms')
    busy = event.get('stt_early_busy_at_commit')
    tail = event.get('voice_after_pause_ms')
    try:
        valid_wait = type(wait) in (int,float) and wait >= 0 and math.isfinite(wait)
    except OverflowError:
        valid_wait = False  # Metadata lỗi không được phá hoàn tất lượt.
    result=dict(stt_source=source if isinstance(source,str) and source in SOURCES else None,
        stt_wait_ms=wait if valid_wait else None,
        stt_early_busy_at_commit=busy if type(busy) is bool else None,
        voice_after_pause_ms=tail if type(tail) is int and tail >= 0 else None)
    # Flag-off producers omit this field: preserve their exact old shape.
    if 'stt_hint_used' in event or source=='hint':
        hint=event.get('stt_hint_used')
        result['stt_hint_used']=hint if type(hint) is bool else None
    return result


class SttMeasurements:
    """Nguồn thuộc voice/session gốc; không gán event muộn sang arm đang active."""
    def __init__(self):
        self.rows = []

    def observe(self, event, origin):
        if event.get('type') not in {'user.utterance','user.utterance_rejected'}:
            return
        turn = event.get('turn')
        if type(turn) is not int or turn < 0:
            return
        self.rows.append({**{k:origin.get(k) for k in ('pair','arm','case_id','session_id')},
            'turn':turn,'event_type':event['type'],**stt_metadata(event)})

    def update_report(self, report):
        report['stt_measurements'] = list(self.rows)
        for section in ('results','prelude_results','warmup_results'):
            for row in report.get(section,[]):
                matches=[r for r in self.rows if r['session_id'] is not None and
                    (r['session_id'],r['turn'])==(row.get('session_id'),row.get('turn'))]
                metadata=[stt_metadata(r) for r in matches]
                # Không đoán theo case/arm hoặc ghép số mâu thuẫn khi thiếu SID/turn.
                row['stt_metadata_status']=('missing' if not metadata else
                    'matched' if all(m==metadata[0] for m in metadata) else 'conflict')
                row['stt_metadata'] = metadata[0] if row['stt_metadata_status']=='matched' else stt_metadata({})
