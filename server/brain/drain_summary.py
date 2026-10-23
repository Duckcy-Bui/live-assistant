"""T5.85: một dòng tổng kết LLM theo cohort dừng phiên; không nội dung/khóa."""
import asyncio
import json
import logging


class DrainSummary:
    def __init__(self, engine, session_id, emit=None):
        self.engine, self.session_id = engine, session_id
        self.emit = emit or self._log
        self.starts, self.ends, self.pool_full = set(), {}, set()
        self.tasks = {}
        self.assigned_ids = set()
        self.last_task = None

    @staticmethod
    def _log(row):
        logging.getLogger(__name__).info('LLM_DRAIN_SUMMARY %s', json.dumps(row, ensure_ascii=False))

    def record(self, event):
        rid = event.get('attempt_id')
        if not rid:
            return
        kind = event.get('type')
        if kind == 'attempt_start':
            self.starts.add(rid)
        elif kind == 'attempt_end':
            self.ends[rid] = {k: event.get(k) for k in
                              ('header_ms', 'collect_header', 'discard_reason', 'outcome')}
        if (kind == 'drain_warning' and event.get('reason') == 'pool_full') or (
                kind == 'attempt_end' and event.get('outcome') == 'pool_full'):
            self.pool_full.add(rid)

    def snapshot(self, ids, reason, phase):
        rows = self.engine.budget.cost_snapshot(ids)['requests']
        known = {rid for rid, row in rows.items() if row['status'] in {'estimated', 'final'}}
        ended = ids & self.ends.keys()
        late = {rid for rid in ended if self.ends[rid]['collect_header'] and
                self.ends[rid]['header_ms'] is not None and
                self.ends[rid]['header_ms'] >= self.engine.policy.header_timeout_s * 1000}
        recovered = {rid for rid in ended & known & self.starts if self.ends[rid]['discard_reason']}
        pending = len(ids - self.ends.keys())
        reserved = sum(row['status'] == 'reserved' for row in rows.values())
        missing = len((ids & self.starts) - rows.keys())
        return {'type': 'llm_drain_summary', 'session_id': self.session_id,
                'reason': reason, 'phase': phase, 'scope': 'llm_session_cohort',
                'attempts_sent': len(ids & self.starts), 'late_header_attempts': len(late),
                'recovered_known': len(recovered), 'late_header_recovered_known': len(late & recovered),
                'unknown': sum(row['status'] == 'unknown' for row in rows.values()),
                'pool_full': len(ids & self.pool_full), 'pending': pending,
                'reserved': reserved, 'missing_ledger': missing,
                'llm_clean': pending == reserved == missing == 0}

    def finish(self, request_ids, reason):
        # Chụp cohort ngay: mở lại phiên không kéo request mới vào bản tổng kết cũ.
        ids = (frozenset(request_ids) | self.starts | self.ends.keys()) - self.assigned_ids
        key = frozenset(ids)
        if not ids and self.last_task is not None:
            return self.last_task
        # Claim ngay, không chờ drain: cohort cũ chưa xong cũng không được đếm lại.
        self.assigned_ids.update(ids)
        cohort = len(self.tasks) + 1
        initial = self.snapshot(ids, reason, 'stopping')
        initial['cohort'] = cohort
        if not initial['llm_clean']:
            self.emit(initial)  # Chưa xong: tuyệt đối không ghi unknown=0 như đã đối soát.
        pumps = tuple(self.engine.pending)

        async def complete():
            if pumps:
                await asyncio.shield(asyncio.gather(*pumps, return_exceptions=True))
            await asyncio.sleep(0)  # Cho callback settle của task vừa xong hoàn tất.
            row = self.snapshot(ids, reason, 'drained')
            row['cohort'] = cohort
            if not row['llm_clean']:
                row['phase'] = 'incomplete'
            self.emit(row)

        task = asyncio.create_task(complete())
        self.tasks[key] = task
        self.last_task = task
        def completed(value):
            if not value.cancelled() and value.exception() is not None:
                logging.getLogger(__name__).warning('LLM_DRAIN_SUMMARY unavailable; scope=llm_session_cohort')
        task.add_done_callback(completed)
        return task
