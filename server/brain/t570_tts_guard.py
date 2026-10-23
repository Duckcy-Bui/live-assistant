"""Cổng chất lượng T5.70, không hủy stream hoặc sửa tiền đã giữ/chốt."""


class TtsMeasurementGuard:
    def __init__(self, budget):
        self.budget = budget
        self.events = []
        self.pending = {}
        self.unresolved = []
        self.local_evidence = set()
        self.report = None

    def observe(self, message, origin):
        if not isinstance(message, dict):
            return
        kind, code = message.get('type'), message.get('code')
        turn = message.get('turn_id', message.get('turn'))
        engine = message.get('engine')
        if kind == 'voice.cost':
            rid = message.get('tts_request_id')
            key = ('voice.cost', origin.get('session_id'), turn, rid)
            if not engine or engine == 'unknown':
                self.pending[key] = {**origin, 'turn':turn, 'request_id':rid, 'source':'voice.cost'}
            else:
                self.pending.pop(key, None)
                if engine != 'vieneu_local':
                    self.reject(origin, turn, engine, 'tts_engine', rid)
                else:
                    self.local_evidence.add((origin.get('session_id'), turn))
        if kind in {'voice.notice', 'notice'} and code in {
                'provider_fallback', 'tts_fallback', 'tts_fallback_local', 'tts_text_sent'}:
            self.reject(origin, turn, engine, code, message.get('tts_request_id'))
        if kind == 'cost':
            summaries = [message.get('last'), *(message.get('rows') or [])]
            for row in summaries:
                if not isinstance(row, dict):
                    continue
                row_turn = row.get('turn', turn)
                key = ('cost', origin.get('session_id'), row_turn, None)
                engines = row.get('tts_by_engine') or {}
                # 'unknown' ở bảng tiền có thể chỉ là giữ chỗ chưa nhận voice.cost.
                # Chưa có tên engine không chứng minh đã dùng tầng dự phòng.
                if any(not name or name == 'unknown' for name in engines):
                    self.pending[key] = {**origin, 'turn':row_turn, 'request_id':None, 'source':'cost'}
                else:
                    self.pending.pop(key, None)
                for name in engines:
                    if name and name not in {'vieneu_local', 'unknown'}:
                        self.reject(origin, row_turn, name, 'tts_by_engine', None)
                    elif name == 'vieneu_local':
                        self.local_evidence.add((origin.get('session_id'), row_turn))
        if self.report is not None:
            self.update_report(self.report)

    def check_complete(self, phase):
        """Không tự đợi thêm: dùng cổng drain/admission hiện có; thiếu chứng cứ thì dừng."""
        if self.report is not None:
            for row in [*self.report.get('results', []), *self.report.get('prelude_results', []),
                        *self.report.get('warmup_results', [])]:
                identity = (row.get('session_id'), row.get('turn'))
                if (row.get('received_audio_samples', 0) > 0 and identity not in self.local_evidence
                        and not self.invalid(row)):
                    self.pending[('missing', *identity)] = {
                        'session_id':identity[0], 'turn':identity[1], 'pair':row.get('pair'),
                        'arm':row.get('arm'), 'case_id':row.get('case_id', row.get('id')),
                        'source':'missing_tts_evidence', 'request_id':None}
        if self.pending:
            for pending in self.pending.values():
                if pending not in self.unresolved:
                    self.unresolved.append(dict(pending))
            self.budget.stop('tts_evidence_incomplete')
            if self.report is not None:
                self.report.setdefault('tts_evidence_stop_phases', []).append(phase)
                self.update_report(self.report)

    def reject(self, origin, turn, engine, reason, request_id):
        event = {**origin, 'turn':turn, 'engine':engine, 'reason':reason, 'request_id':request_id}
        if event not in self.events:
            self.events.append(event)
        self.budget.stop('tts_measurement_invalid')
        if self.report is not None:
            self.update_report(self.report)

    @staticmethod
    def matches(event, row):
        return (event.get('session_id') == row.get('session_id') and
                (event['turn'] is None or event['turn'] == row.get('turn')))

    def invalid(self, row):
        return any(self.matches(e, row) for e in [*self.events, *self.unresolved])

    def update_report(self, report):
        self.report = report
        report['tts_guard_events'] = self.events
        report['tts_pending_evidence'] = list(self.pending.values())
        report['tts_unresolved_evidence'] = self.unresolved
        for row in [*report.get('results', []), *report.get('prelude_results', []), *report.get('warmup_results', [])]:
            if self.invalid(row):
                row.update(measurement_valid=False)
                known_fallback = any(self.matches(e, row) for e in self.events)
                row.setdefault('error', 'tts_measurement_invalid' if known_fallback else 'tts_evidence_incomplete')
                if row.get('status') != 'UNRUN':
                    row['status'] = 'FAILED'
        for row in report.get('schedule', []):
            if row.get('status') != 'UNRUN' and any(
                    e.get('pair') == row['pair'] and e.get('arm') == row['arm']
                    for e in [*self.events, *self.unresolved]):
                row['status'] = 'FAILED'
        if self.events or self.unresolved:
            report.update(state='stopped', stop_reason=self.budget.reason)
