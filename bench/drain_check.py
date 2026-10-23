"""T5.89: cổng sạch và bảng request từ ledger RO/trace ghim SHA; không mạng/shutdown."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
ID = r'[A-Za-z0-9_.:-]{1,160}'
REASONS = ('header_timeout', 'pool_full', 'idle_30s', 'drain_90s', 'other', 'missing', 'pending')
TRACE_TYPES = {'attempt_start', 'attempt_end', 'drain_warning'}
TRACE_FIELDS = ('type', 'attempt_id', 'request_id', 'at_ms', 'outcome', 'reason',
                'discard_reason', 'cost', 'usage', 'collect_header', 'effective_header_timeout_s')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(ID, value) is not None


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def money(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError('invalid_amount')
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise ValueError('invalid_amount') from None
    if not result.is_finite() or result < 0:
        raise ValueError('invalid_amount')
    return result


def decode(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate_key')
            out[key] = value
        return out
    def bad_constant(_):
        raise ValueError('nonfinite_json')
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError('invalid_json') from None


def inside(path):
    path = Path(path).absolute()
    if not path.resolve().is_relative_to(PROJECT.resolve()) or path.is_symlink():
        raise ValueError('path_outside_project_or_symlink')
    return path


def pinned(path, expected):
    if not isinstance(expected, str) or re.fullmatch(r'[0-9a-f]{64}', expected) is None:
        raise ValueError('required_sha256')
    path = inside(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 64*1024*1024:
            raise ValueError('source_not_regular_or_too_large')
        with os.fdopen(fd, 'rb', closefd=False) as file:
            raw = file.read(64*1024*1024+1)
        if len(raw) > 64*1024*1024 or sha(raw) != expected:
            raise ValueError('source_sha256_mismatch')
        return raw
    finally:
        os.close(fd)


def ledger_snapshot(path):
    """Transaction đọc nhất quán, không immutable=1 (phải thấy WAL của server)."""
    path = inside(path)
    if not path.is_file():
        raise ValueError('missing_ledger')
    read_started = time.time()*1000
    conn = sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=2)
    try:
        conn.execute('PRAGMA query_only=ON')
        conn.execute('BEGIN')
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        columns = {r[1] for r in conn.execute('PRAGMA table_info(requests)')}
        if not {'id', 'day', 'reserved', 'amount', 'status', 'bucket'} <= columns:
            raise ValueError('unsupported_ledger')
        clock_cols = {r[1] for r in conn.execute('PRAGMA table_info(request_clock)')} if 'request_clock' in tables else set()
        clock = {'id', 'wall'} <= clock_cols
        sql = ('SELECT r.id,r.day,r.reserved,r.amount,r.status,r.bucket,' +
               ('c.wall FROM requests r LEFT JOIN request_clock c ON c.id=r.id' if clock else 'NULL FROM requests r'))
        rows = [dict(zip(('request_id', 'day', 'reserved_vnd', 'amount_vnd', 'status', 'bucket', 'created_wall_s'), r))
                for r in conn.execute(sql)]
        return rows, dict(clock_available=clock, read_started_at_ms=read_started,
            read_finished_at_ms=time.time()*1000, logical_sha256=sha(json.dumps(
            sorted(rows, key=lambda r: r['request_id']), sort_keys=True, allow_nan=False).encode()))
    finally:
        conn.close()


def json_lines(raw, source, issues):
    for n, line in enumerate(raw.splitlines(keepends=True), 1):
        try:
            value = decode(line)
            if not line.endswith(b'\n') or not isinstance(value, dict):
                raise ValueError()
            yield value
        except ValueError:
            issues.append(dict(source=source, line=n, code='invalid_or_partial_jsonl'))


def inspect(rows, traces, sessions, since_ms, *, turn_logs=(), cohort=None, checked_ms=None):
    """Hàm thuần: bytes đã ghim, ledger snapshot giả/thật; không gọi runtime/provider."""
    checked_ms = time.time()*1000 if checked_ms is None else checked_ms
    if (not sessions or any(not valid_id(s) for s in sessions) or not number(since_ms) or
            not number(checked_ms) or since_ms > checked_ms):
        raise ValueError('invalid_scope')
    selected = set(sessions)
    issues, mappings, kinds = [], defaultdict(set), defaultdict(set)
    def bind(rid, sid, kind=None):
        if not valid_id(rid) or not valid_id(sid) or kind not in (None, 'llm', 'tts'):
            raise ValueError('invalid_cohort_identity')
        mappings[rid].add(sid)
        if kind:
            kinds[rid].add(kind)
    if cohort is not None:
        if (not isinstance(cohort, dict) or type(cohort.get('schema_version')) is not int or
                cohort['schema_version'] != 1 or cohort.get('confirmed') is not True or
                not isinstance(cohort.get('entries'), list)):
            raise ValueError('cohort_requires_confirmation')
        for entry in cohort['entries']:
            if not isinstance(entry, dict):
                raise ValueError('invalid_cohort_entry')
            bind(entry.get('request_id'), entry.get('session_id'), entry.get('kind'))
    for index, raw in enumerate(turn_logs):
        for event in json_lines(raw, 'turn_log_'+str(index), issues):
            if type(event.get('v')) is not int or event['v'] != 1:
                issues.append(dict(source='turn_log_'+str(index), code='unsupported_turn_log')); continue
            if event.get('type') != 'cost':
                continue
            last = (event.get('cost') or {}).get('last')
            if last is None:
                continue
            if (not isinstance(last, dict) or not isinstance(last.get('llm_attempts', []), list)
                    or not isinstance(last.get('tts_requests', []), list)):
                raise ValueError('invalid_turn_cost')
            for attempt in last.get('llm_attempts', []):
                if not isinstance(attempt, dict):
                    raise ValueError('invalid_turn_attempt')
                bind(attempt.get('request_id'), event.get('session_id'), 'llm')
            # Chỉ lấy danh tính/kind; ledger vẫn là nguồn tiền và trạng thái.
            # Trường absent ở log cũ không chứng minh không có TTS: row thiếu
            # kind/SID vẫn bị gate giữ lại, không đoán từ số tiền 0 hay ID.
            for request in last.get('tts_requests', []):
                if (not isinstance(request, dict)
                        or not isinstance(request.get('engine'), str) or not request['engine']
                        or not number(request.get('vnd')) or request['vnd'] < 0
                        or request.get('cost_status') not in ('reserved', 'estimated', 'final', 'unknown')):
                    raise ValueError('invalid_turn_tts_request')
                bind(request.get('request_id'), event.get('session_id'), 'tts')
    events = defaultdict(lambda: defaultdict(list))
    for index, raw in enumerate(traces):
        for event in json_lines(raw, 'trace_'+str(index), issues):
            if event.get('type') not in TRACE_TYPES:
                continue
            rid = event.get('attempt_id', event.get('request_id'))
            if not valid_id(rid) or not number(event.get('at_ms')) or event['at_ms'] < 0:
                issues.append(dict(source='trace_'+str(index), code='invalid_trace_identity_or_time')); continue
            if event.get('request_id') not in (None, rid):
                issues.append(dict(source='trace_'+str(index), code='conflicting_request_id')); continue
            usage = event.get('usage')
            if event['type'] == 'attempt_end' and (
                    not valid_id(event.get('outcome')) or
                    (event.get('cost') is not None and not isinstance(event['cost'], dict)) or
                    (usage is not None and (not isinstance(usage, dict) or any(
                        type(usage.get(key)) is not int or usage[key] < 0
                        for key in ('input_tokens', 'output_tokens'))))):
                issues.append(dict(source='trace_'+str(index), code='invalid_attempt_end')); continue
            if (event.get('collect_header') is not None and type(event['collect_header']) is not bool) or (
                    event.get('effective_header_timeout_s') is not None and (
                    not number(event['effective_header_timeout_s']) or event['effective_header_timeout_s'] <= 0)):
                issues.append(dict(source='trace_'+str(index), code='invalid_effective_header_policy'))
            clean = {key: event[key] for key in TRACE_FIELDS if key in event}
            # Chỉ allowlist vào bộ nhớ/tính dedup; không xuất raw usage/cost/text.
            if clean not in events[rid][event['type']]:
                events[rid][event['type']].append(clean)
            kinds[rid].add('llm')
    ledger = {}
    for row in rows:
        rid = row.get('request_id')
        if not valid_id(rid) or rid in ledger or row.get('status') not in ('reserved', 'unknown', 'estimated', 'final'):
            raise ValueError('invalid_ledger_row')
        money(row.get('amount_vnd')); money(row.get('reserved_vnd'))
        clock = row.get('created_wall_s')
        if clock is not None and (not number(clock) or clock < 0):
            raise ValueError('invalid_ledger_clock')
        ledger[rid] = row
        bucket = row.get('bucket')
        if isinstance(bucket, str):
            parts = bucket.split(':', 2)
            if len(parts) == 3 and parts[1].isdigit() and int(parts[1]) > 0:
                bind(rid, parts[0])
    result, old, foreign = [], [], []
    all_ids = set(ledger) | set(events) | set(mappings)
    for rid in sorted(all_ids):
        row = ledger.get(rid)
        data = events[rid]
        starts, ends, warnings = data['attempt_start'], data['attempt_end'], data['drain_warning']
        owners, types = mappings[rid], kinds[rid]
        sid = next(iter(owners)) if len(owners) == 1 else None
        ledger_clock = row['created_wall_s']*1000 if row and number(row.get('created_wall_s')) else None
        clocks = ([ledger_clock] if ledger_clock is not None else []) + [e['at_ms'] for e in starts]
        # End/late cost không phải giờ tạo. Không có giờ tạo thì giữ trong phạm vi bảo thủ.
        created = ledger_clock if ledger_clock is not None else max(clocks) if clocks else None
        state = row['status'] if row else None
        amount = str(money(row['amount_vnd'])) if row else None
        detail = dict(request_id=rid, session_id=sid, ownership='ASSIGNED' if sid else 'UNASSIGNED',
                      kind=next(iter(types)) if len(types) == 1 else None,
                      ledger_status=state, amount_vnd=amount,
                      reserved_vnd=str(money(row['reserved_vnd'])) if row else None,
                      created_at_ms=created, start_at_ms=starts[0]['at_ms'] if starts else None,
                      end_at_ms=ends[0]['at_ms'] if ends else None, checked_at_ms=checked_ms, issues=[])
        # End trước baseline chứng minh request đã tồn tại trước baseline,
        # không suy ngược giờ tạo từ một end tới muộn sau baseline.
        definitely_old = (ledger_clock is not None and ledger_clock < since_ms) or (
            ledger_clock is None and bool(clocks) and all(t < since_ms for t in clocks)) or (
            not clocks and bool(ends) and all(e['at_ms'] < since_ms for e in ends+warnings))
        if definitely_old:
            detail['scope'] = 'BEFORE_BASELINE'; old.append(detail); continue
        if sid is not None and sid not in selected and len(owners) == 1:
            detail['scope'] = 'OTHER_SESSION'; foreign.append(detail); continue
        detail['scope'] = 'IN_SCOPE' if created is not None else 'TIME_UNKNOWN_INCLUDED'
        bad = detail['issues']
        if len(owners) > 1:
            bad.append('conflicting_session_mapping')
        if len(types) > 1:
            bad.append('conflicting_request_kind')
        if len(starts) > 1 or len(ends) > 1:
            bad.append('conflicting_start_or_end')
        if any(t > checked_ms for t in clocks):
            bad.append('future_clock')
        end = ends[0] if len(ends) == 1 else None
        outcome = end.get('outcome') if end else None
        discard = end.get('discard_reason') if end else None
        # Chỉ mã token không phải nội dung tuỳ ý đi vào report.
        detail.update(outcome=outcome if valid_id(outcome) else None,
                      discard_reason=discard if valid_id(discard) else None,
                      trace_started=bool(starts), trace_ended=end is not None,
                      has_usage=isinstance(end.get('usage'), dict) if end else False)
        limits = [e['effective_header_timeout_s'] for e in starts+ends
                  if number(e.get('effective_header_timeout_s')) and e['effective_header_timeout_s'] > 0]
        flags = [e['collect_header'] for e in starts+ends if type(e.get('collect_header')) is bool]
        if len(set(limits)) > 1 or len(set(flags)) > 1:
            bad.append('conflicting_effective_header_policy')
        detail['effective_header_timeout_s'] = limits[0] if limits and len(set(limits)) == 1 else None
        detail['collect_header'] = flags[0] if flags and len(set(flags)) == 1 else None
        detail['deadline_unknown'] = outcome == 'header_timeout' and not limits
        pending = state == 'reserved' or (bool(starts or warnings) and not end)
        nonsent = outcome in ('cancelled_before_send', 'budget_denied', 'missing_rate', 'key_unavailable', 'invalid_key', 'invalid_key_path') and not starts
        missing = (state is None and not nonsent) or (detail['kind'] != 'tts' and not end)
        if row and detail['kind'] == 'llm' and end and not starts and not nonsent:
            bad.append('end_without_start')
        if end and isinstance(end.get('cost'), dict) and row:
            cost = end['cost'].get('vnd')
            if cost is not None and money(cost) != money(amount):
                bad.append('ledger_trace_cost_mismatch')
        if state == 'unknown' and end and isinstance(end.get('cost'), dict):
            bad.append('unknown_ledger_with_known_trace')
        known = state in ('estimated', 'final')
        if known and end and not nonsent and outcome != 'complete':
            bad.append('known_ledger_with_failed_trace')
        if known and detail['kind'] == 'llm' and money(amount) > 0 and end and (
                not isinstance(end.get('cost'), dict) or not detail['has_usage']):
            bad.append('known_ledger_missing_billing_evidence')
        normalized = 'idle_30s' if outcome == 'stream_idle_timeout' else outcome
        warn_reasons = {e.get('reason') for e in warnings if e.get('reason') in REASONS}
        if end and any(reason != normalized for reason in warn_reasons):
            bad.append('warning_end_reason_conflict')
        financial = 'known' if known else 'unknown' if state == 'unknown' else 'pending' if state == 'reserved' else 'not_reserved' if nonsent else 'missing'
        reason = ('pending' if pending else 'missing' if missing or bad else
                  'idle_30s' if outcome == 'stream_idle_timeout' else
                  outcome if outcome in REASONS else 'other')
        detail.update(financial=financial, reason=reason, pending=pending,
                      recovered_known=known and bool(discard) and detail['has_usage'] and not bad)
        result.append(detail)
    pending_ids = [r['request_id'] for r in result if r['pending']]
    reserved = [r['request_id'] for r in result if r['ledger_status'] == 'reserved']
    unresolved = [r['request_id'] for r in result if not r['session_id']]
    incomplete = [r['request_id'] for r in result if r['reason'] == 'missing' or r['issues']]
    clean = not (issues or pending_ids or reserved or unresolved or incomplete)
    def total(items):
        return str(sum((money(r['amount_vnd']) for r in items if r['amount_vnd'] is not None), Decimal(0)))
    def groups(items):
        return {reason: dict(count=sum(r['reason'] == reason for r in items),
            vnd=total([r for r in items if r['reason'] == reason])) for reason in REASONS}
    unknown = [r for r in result if r['financial'] == 'unknown']
    return dict(schema_version=1, mode='READ_ONLY_DRAIN_CHECK', acceptance='UNASSESSED',
        checked_at=datetime.fromtimestamp(checked_ms/1000, timezone.utc).astimezone().isoformat(),
        checked_at_ms=checked_ms, since_ms=since_ms, session_ids=sorted(selected),
        gate=dict(clean=clean, status='CLEAN_AT_SNAPSHOT' if clean else 'BLOCKED',
                  pending=pending_ids, reserved=reserved, reserved_count=len(reserved),
                  unassigned=unresolved, incomplete=incomplete, source_issues=issues),
        requests=result, before_baseline=old, other_sessions=foreign,
        totals=dict(ledger_vnd=total(result), unknown_vnd=total(unknown),
                    known_vnd=total([r for r in result if r['financial'] == 'known']),
                    reserved_vnd=total([r for r in result if r['ledger_status'] == 'reserved']),
                    unassigned_vnd=total([r for r in result if not r['session_id']]),
                    before_baseline_vnd=total(old),
                    unknown_by_reason=groups(unknown), requests_by_reason=groups(result),
                    recovered_known_count=sum(r['recovered_known'] for r in result)),
        sessions={sid:dict(clean=not (issues or unresolved or any(
                            r['pending'] or r['reason'] == 'missing' or r['issues']
                            for r in result if r['session_id'] == sid)),
                          pending=[r['request_id'] for r in result if r['session_id'] == sid and r['pending']],
                          reserved_count=sum(r['session_id'] == sid and r['ledger_status'] == 'reserved' for r in result),
                          ledger_vnd=total([r for r in result if r['session_id'] == sid])) for sid in sorted(selected)},
        limitations=['Cổng chỉ đúng tại snapshot; dừng sinh lượt mới trước kiểm, không tự shutdown/GET usage.',
                     'Không biết giờ tạo thì giữ trong phạm vi; migration request_clock có thể tính dư bảo thủ.',
                     'Unknown không phải 0đ; known theo ledger, không suy từ discard hoặc usage đơn lẻ.',
                     'CLEAN chưa chứng minh shop hết cập nhật hoặc G2-03 đạt.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--trace', type=Path, action='append', required=True)
    parser.add_argument('--trace-sha256', action='append', required=True)
    parser.add_argument('--turn-log', type=Path, action='append', default=[])
    parser.add_argument('--turn-log-sha256', action='append', default=[])
    parser.add_argument('--cohort', type=Path)
    parser.add_argument('--cohort-sha256')
    parser.add_argument('--session-id', action='append', required=True)
    parser.add_argument('--since', required=True, help='ISO có múi giờ, mốc usage-before của buổi')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        moment = datetime.fromisoformat(args.since)
        if moment.tzinfo is None:
            raise ValueError('since_requires_timezone')
        if len(args.trace) != len(args.trace_sha256) or len(args.turn_log) != len(args.turn_log_sha256):
            raise ValueError('missing_source_pins')
        if bool(args.cohort) != bool(args.cohort_sha256):
            raise ValueError('missing_cohort_pin')
        traces = [pinned(p, h) for p, h in zip(args.trace, args.trace_sha256)]
        turns = [pinned(p, h) for p, h in zip(args.turn_log, args.turn_log_sha256)]
        cohort_raw = pinned(args.cohort, args.cohort_sha256) if args.cohort else None
        rows, ledger_pin = ledger_snapshot(args.ledger)
        result = inspect(rows, traces, args.session_id, moment.timestamp()*1000, turn_logs=turns,
                         cohort=decode(cohort_raw) if cohort_raw is not None else None)
        result['sources'] = dict(trace_sha256=[sha(x) for x in traces], turn_log_sha256=[sha(x) for x in turns],
            trace_paths=[str(p.absolute()) for p in args.trace],
            turn_log_paths=[str(p.absolute()) for p in args.turn_log],
            cohort_path=str(args.cohort.absolute()) if args.cohort else None,
            cohort_sha256=sha(cohort_raw) if cohort_raw is not None else None,
            ledger_path=str(args.ledger.absolute()), ledger=ledger_pin)
        out = inside(args.out)
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w') as file:
            os.fchmod(file.fileno(), 0o600)
            json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write('\n')
    except (ValueError, OSError, sqlite3.Error, TypeError, KeyError, OverflowError, AttributeError):
        parser.error('Nguồn/schema/SHA/phạm vi không hợp lệ; không in nội dung nguồn, không sửa ledger.')
    print(result['checked_at'], result['gate']['status'])
    for r in result['requests']:
        print(r['session_id'] or 'UNASSIGNED', r['request_id'], r['ledger_status'], r['reason'], r['amount_vnd'])
    print('pending='+json.dumps(result['gate']['pending'])+' reserved='+str(result['gate']['reserved_count']))
    print('unassigned='+json.dumps(result['gate']['unassigned'])+' incomplete='+json.dumps(result['gate']['incomplete'])+
          ' source_issues='+str(len(result['gate']['source_issues'])))
    raise SystemExit(0 if result['gate']['clean'] else 3)


if __name__ == '__main__':
    main()
