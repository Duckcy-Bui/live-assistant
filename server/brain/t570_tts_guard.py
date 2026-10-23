"""Cổng chất lượng T5.70, không hủy stream hoặc sửa tiền đã giữ/chốt."""


class TtsMeasurementGuard:
    def __init__(self, budget):
        self.budget = budget
        self.events = []
        self.report = None

    def observe(self, message, origin):
        if not isinstance(message, dict):
            return
        kind, code = message.get('type'), message.get('code')
        turn = message.get('turn_id', message.get('turn'))
        engine = message.get('engine')
        if kind == 'voice.cost' and engine != 'vieneu_local':
            self.reject(origin, turn, engine, 'tts_engine', message.get('tts_request_id'))
        if kind in {'voice.notice', 'notice'} and code in {
                'provider_fallback', 'tts_fallback', 'tts_fallback_local', 'tts_text_sent'}:
            self.reject(origin, turn, engine, code, message.get('tts_request_id'))
        if kind == 'cost':
            summaries = [message.get('last'), *(message.get('rows') or [])]
            for row in summaries:
                if not isinstance(row, dict):
                    continue
                for name in (row.get('tts_by_engine') or {}):
                    if name != 'vieneu_local':
                        self.reject(origin, row.get('turn', turn), name, 'tts_by_engine', None)

    def reject(self, origin, turn, engine, reason, request_id):
        event = {**origin, 'turn':turn, 'engine':engine, 'reason':reason, 'request_id':request_id}
        if event not in self.events:
            self.events.append(event)
        self.budget.stop('tts_measurement_invalid')
        if self.report is not None:
            self.update_report(self.report)

    def invalid(self, row):
        return any(e.get('session_id') == row.get('session_id') and
                   (e['turn'] is None or e['turn'] == row.get('turn')) for e in self.events)

    def update_report(self, report):
        self.report = report
        report['tts_guard_events'] = self.events
        for row in [*report.get('results', []), *report.get('prelude_results', [])]:
            if self.invalid(row):
                row.update(measurement_valid=False)
                row.setdefault('error', 'tts_measurement_invalid')
                if row.get('status') != 'UNRUN':
                    row['status'] = 'FAILED'
        for row in report.get('schedule', []):
            if row.get('status') != 'UNRUN' and any(
                    e.get('pair') == row['pair'] and e.get('arm') == row['arm'] for e in self.events):
                row['status'] = 'FAILED'
        if self.events:
            report.update(state='stopped', stop_reason=self.budget.reason)
