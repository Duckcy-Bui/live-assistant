"""Chính sách lỗi provider của harness; không sửa provider, drain hoặc ledger."""
import re

POLICY = {'max_failed_turns': 3, 'retry': False,
          'scope': 'all_turns_including_warmup_and_prelude',
          'continue_only_after_clean_drain_and_usage': True}

_PROVIDER_CODES = frozenset({'first_text_timeout', 'header_timeout', 'network_error',
    'stream_idle_timeout', 'total_turn_timeout', 'total_after_text_timeout',
    'upstream_error', 'invalid_text', 'invalid_sse', 'not_sse', 'sse_too_large',
    'truncated_stream', 'empty_stream'})


class ProviderFailures:
    def __init__(self, budget):
        self.budget = budget
        self.events = []

    def observe(self, origin, turn, reason):
        # Mã do BrainSession giữ, không lấy message từ trang/provider làm bằng chứng.
        # Key, admission, lỗi harness và final_audio_timeout vẫn dừng toàn run.
        if (type(turn) is not int or turn < 1 or not origin.get('session_id') or
                not isinstance(reason, str) or not (reason in _PROVIDER_CODES or
                    re.fullmatch(r'http_[1-5][0-9]{2}', reason))):
            self.budget.stop('provider_error_not_classified')
            return
        identity = (origin['session_id'], turn)
        if not any((e['session_id'], e['turn']) == identity for e in self.events):
            self.events.append({**origin, 'turn': turn, 'reason': reason})
        if len(self.events) >= POLICY['max_failed_turns']:
            self.budget.stop('provider_error_limit')

    def failure(self, row):
        return next((e for e in self.events if
            (e['session_id'], e['turn']) == (row.get('session_id'), row.get('turn'))), None)

    def annotate(self, row):
        event = self.failure(row)
        if event is not None:
            row.update(status='FAILED', error='provider_error',
                       provider_error_reason=event['reason'], measurement_valid=False)
        return event

    def update_report(self, report):
        report['provider_errors'] = [dict(e) for e in self.events]
        report['provider_error_count'] = len(self.events)
        for name in ('results', 'prelude_results', 'warmup_results'):
            for row in report.get(name, []):
                if self.annotate(row) is not None and name == 'results':
                    for scheduled in report['schedule']:
                        if (scheduled['pair'], scheduled['arm']) == (row.get('pair'), row.get('arm')):
                            scheduled.update(status='FAILED', reason='provider_error',
                                             provider_error_reason=row['provider_error_reason'])
