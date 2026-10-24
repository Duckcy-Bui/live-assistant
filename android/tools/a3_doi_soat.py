"""L-60: GO A3 + export ledger tiền + đối soát snapshot lead, không HTTP/key."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import tempfile
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
ZONE = ZoneInfo('Asia/Bangkok')
PACKAGE = 'vn.live.assistant'
DB_PATH = 'databases/brain-ledger-v1.db'
COLUMNS = ('id', 'day', 'reserved', 'amount', 'status', 'run_id', 'run_cap_vnd', 'wall_ms')
DB_COLUMNS = set(COLUMNS) | {'bucket', 'speculative', 'mono_ms'}
ID = re.compile(r'[A-Za-z0-9_.:-]{1,64}')
ENDPOINT = '/v1/dashboard/billing/usage'


class Blocked(Exception):
    pass


def need(ok, code):
    if not ok:
        raise Blocked(code)


def now():
    return datetime.now().astimezone()


def timestamp(value):
    try:
        need(isinstance(value, str), 'timestamp_type')
        result = datetime.fromisoformat(value)
        need(result.tzinfo is not None, 'timestamp_timezone')
        return result
    except ValueError:
        raise Blocked('timestamp_invalid') from None


def money(value):
    need(not isinstance(value, bool) and isinstance(value, (str, Decimal, int)), 'money_type')
    text = str(value)
    need(len(text) <= 64 and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', text), 'money_invalid')
    try:
        result = Decimal(text)
    except InvalidOperation:
        raise Blocked('money_invalid') from None
    need(result.is_finite() and result >= 0, 'money_invalid')
    return result


def decimal_text(value):
    return format(value, 'f')


def pairs(items):
    result = {}
    for k, v in items:
        need(k not in result, 'json_duplicate')
        result[k] = v
    return result


def read_json(path):
    try:
        return json.loads(Path(path).read_text(), parse_float=Decimal, object_pairs_hook=pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(Blocked('json_nonfinite')))
    except (OSError, ValueError):
        raise Blocked('json_unreadable') from None


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def save(path, value):
    path = Path(path)
    # Chỉ ghi vào repo/worktree hiện tại; không ghi đè file/handoff của peer.
    need(path.resolve().is_relative_to(ROOT), 'output_outside_worktree')
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(dump(value))


def go_payload(run_id, at, *, cap_vnd=300):
    cap = money(cap_vnd)
    need(0 < cap <= 5000, 'expected_cap_invalid')
    need(isinstance(run_id, str) and ID.fullmatch(run_id), 'run_id_invalid')
    expiry = at + timedelta(hours=2)
    need(at.astimezone(ZONE).date() == expiry.astimezone(ZONE).date(), 'go_crosses_midnight')
    return {'version': 1, 'run_id': run_id, 'cap_vnd': decimal_text(cap), 'go_ref': 'L-60',
            'het_han': expiry.isoformat(timespec='seconds')}


def validate_go(go, *, expected_cap_vnd=300, max_requests=5):
    cap = money(expected_cap_vnd)
    need(0 < cap <= 5000, 'expected_cap_invalid')
    need(type(max_requests) is int and max_requests > 0, 'max_requests_invalid')
    need(isinstance(go, dict) and set(go) == {'version', 'run_id', 'cap_vnd', 'go_ref', 'het_han'}, 'go_shape')
    need(type(go['version']) is int and go['version'] == 1, 'go_version')
    need(isinstance(go['run_id'], str) and ID.fullmatch(go['run_id']), 'run_id_invalid')
    need(go['cap_vnd'] == decimal_text(cap) and go['go_ref'] == 'L-60', 'go_scope')
    timestamp(go['het_han'])
    return go


class Adb:
    def __init__(self, executable, serial):
        need(bool(serial) and re.fullmatch(r'[A-Za-z0-9_.:-]+', serial), 'serial_required')
        self.prefix = [executable, '-s', serial]

    def run(self, args, input=None):
        try:
            result = subprocess.run(self.prefix + args, input=input, capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            raise Blocked('adb_unavailable') from None
        need(result.returncode == 0, 'adb_failed')  # không in stderr/argv/nội dung app ngoài allowlist.
        return result.stdout

    def put_go(self, go):
        raw = dump(go).encode()
        script = ('umask 077; test ! -L files/go && mkdir -p files/go && '
                  'test ! -e files/go/a3-run.json && test ! -L files/go/a3-run.json && '
                  'test ! -e files/go/a3-run.json.pending && test ! -L files/go/a3-run.json.pending && '
                  'cat > files/go/a3-run.json.pending && chmod 600 files/go/a3-run.json.pending && '
                  'mv files/go/a3-run.json.pending files/go/a3-run.json')
        self.run(['shell', 'run-as', PACKAGE, 'sh', '-c', shlex.quote(script)], input=raw)
        echoed = self.run(['exec-out', 'run-as', PACKAGE, 'cat', 'files/go/a3-run.json'])
        need(echoed == raw, 'go_readback_mismatch')

    def ledger_pair(self):
        # Chỉ hai đường cố định; KHÔNG pull cả databases/files/noBackupFilesDir/logcat.
        check = ('test ! -L '+DB_PATH+' && test ! -L '+DB_PATH+'-wal && '
                 'if test -e '+DB_PATH+'-wal; then printf present; else printf absent; fi')
        marker = self.run(['shell', 'run-as', PACKAGE, 'sh', '-c', shlex.quote(check)]).strip()
        need(marker in (b'present', b'absent'), 'wal_state_invalid')
        db = self.run(['exec-out', 'run-as', PACKAGE, 'cat', DB_PATH])
        wal = self.run(['exec-out', 'run-as', PACKAGE, 'cat', DB_PATH+'-wal']) if marker == b'present' else None
        need(0 < len(db) <= 32_000_000 and (wal is None or len(wal) <= 32_000_000), 'ledger_size_invalid')
        return db, wal


def extract(path, run_id, *, drained=False, captured_at=None):
    need(ID.fullmatch(run_id), 'run_id_invalid')
    need(Path(path).is_file(), 'ledger_missing')
    try:
        with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True) as con:
            con.execute('PRAGMA query_only=ON')
            con.execute('BEGIN')
            need(con.execute('PRAGMA quick_check').fetchall() == [('ok',)], 'ledger_integrity_error')
            need(con.execute('PRAGMA user_version').fetchone()[0] == 2, 'ledger_schema_not_v2')
            cols = {r[1] for r in con.execute('PRAGMA table_info(requests)')}
            need(cols == DB_COLUMNS, 'ledger_columns_invalid')
            rows = [dict(zip(COLUMNS, r)) for r in con.execute('SELECT '+','.join(COLUMNS)+' FROM requests ORDER BY id')]
    except sqlite3.Error:
        raise Blocked('ledger_sqlite_error') from None
    for row in rows:
        need(isinstance(row['id'], str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', row['id']), 'request_id_invalid')
        need(row['status'] in {'reserved', 'unknown', 'estimated', 'final'}, 'status_invalid')
        row['amount'] = decimal_text(money(row['amount'])); row['reserved'] = decimal_text(money(row['reserved']))
        if row['run_cap_vnd'] is not None:
            row['run_cap_vnd'] = decimal_text(money(row['run_cap_vnd']))
        need(type(row['wall_ms']) is int and row['wall_ms'] >= 0, 'wall_ms_invalid')
        if row['status'] in {'reserved', 'unknown'}:
            need(money(row['amount']) == money(row['reserved']), 'unknown_reserve_mismatch')
    selected = [r for r in rows if r['run_id'] == run_id]
    return {'version': 1, 'run_id': run_id, 'captured_at': (captured_at or now()).isoformat(),
            'drain_confirmed_by_operator': drained, 'rows': selected,
            'other_pending_count': sum(r['status'] == 'reserved' for r in rows if r['run_id'] != run_id),
            'total_vnd': decimal_text(sum((money(r['amount']) for r in selected), Decimal(0))),
            'by_status': {status: {'count': sum(r['status'] == status for r in selected),
                'vnd': decimal_text(sum((money(r['amount']) for r in selected if r['status'] == status), Decimal(0)))}
                for status in ('reserved', 'unknown', 'estimated', 'final')}}


def collect_remote(adb, scratch, run_id, drained):
    need(drained, 'drain_confirmation_required')
    scratch = Path(scratch)
    need(scratch.resolve().is_relative_to(ROOT), 'scratch_outside_worktree')
    scratch.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(prefix='a3-ledger-', dir=scratch) as folder:
        os.chmod(folder, 0o700)
        first = adb.ledger_pair(); second = adb.ledger_pair()
        need(first == second, 'ledger_changed_during_capture')
        target = Path(folder)/'ledger.db'
        for dest, data in [(target, second[0]), (Path(str(target)+'-wal'), second[1])]:
            if data is not None:
                dest.write_bytes(data); dest.chmod(0o600)
        result = extract(target, run_id, drained=drained)
        result['capture_method'] = 'two_identical_db_wal_copies_after_operator_drain'
        result['db_sha256'] = hashlib.sha256(second[0]).hexdigest()
        result['wal_sha256'] = hashlib.sha256(second[1]).hexdigest() if second[1] is not None else None
        return result  # TemporaryDirectory xoá CHỈ bản sao do script vừa tạo, giữ JSON whitelist.


def compare(ledger, before, after, go, *, expected_cap_vnd=300, max_requests=5):
    go = validate_go(go, expected_cap_vnd=expected_cap_vnd, max_requests=max_requests)
    cap = money(expected_cap_vnd)
    need(ledger.get('version') == 1 and ledger.get('run_id') == go['run_id'], 'ledger_run_mismatch')
    start, end = timestamp(before.get('at')), timestamp(after.get('at'))
    need(start < end, 'usage_order_invalid')
    need(start.astimezone(ZONE).date() == end.astimezone(ZONE).date(), 'usage_crosses_midnight')
    need(start < timestamp(go['het_han']), 'go_expired_before_run')
    captured = timestamp(ledger.get('captured_at'))
    need(start <= captured.replace(microsecond=0) <= end, 'ledger_snapshot_outside_usage_window')
    need(before.get('endpoint') == ENDPOINT and after.get('endpoint') == ENDPOINT, 'usage_endpoint_invalid')
    rate = money(before.get('vnd_per_usd'))
    need(rate > 0 and rate == money(after.get('vnd_per_usd')), 'usage_rate_mismatch')
    a, b = money(before.get('total_usage_cents')), money(after.get('total_usage_cents'))
    need(b >= a, 'usage_decreased')
    # Dùng cents gốc, không nhân lại trường vnd vốn đã quy đổi/làm tròn của shop_usage.
    shop = (b-a)/100*rate
    rows = ledger.get('rows')
    need(isinstance(rows, list) and rows, 'empty_run')
    seen = set(); total = Decimal(0); pending = unknown = 0
    for row in rows:
        need(isinstance(row, dict) and set(row) == set(COLUMNS), 'row_shape_invalid')
        need(row['id'] not in seen, 'duplicate_request_id'); seen.add(row['id'])
        need(row['run_id'] == go['run_id'] and money(row['run_cap_vnd']) == cap, 'row_run_mismatch')
        need(row['day'] == start.astimezone(ZONE).date().isoformat(), 'ledger_day_mismatch')
        need(type(row['wall_ms']) is int and int(start.timestamp()*1000) <= row['wall_ms'] <= int(end.timestamp()*1000), 'request_outside_usage_window')
        status = row['status']; need(status in {'reserved','unknown','estimated','final'}, 'status_invalid')
        amount, reserve = money(row['amount']), money(row['reserved'])
        if status in {'reserved','unknown'}:
            need(amount == reserve, 'unknown_reserve_mismatch')
        total += amount; pending += status == 'reserved'; unknown += status == 'unknown'
    need(total == money(ledger.get('total_vnd')), 'ledger_total_mismatch')
    need(type(ledger.get('other_pending_count')) is int and ledger['other_pending_count'] >= 0, 'other_pending_invalid')
    reasons = []
    if ledger.get('drain_confirmed_by_operator') is not True: reasons.append('drain_not_confirmed')
    if pending or ledger['other_pending_count']: reasons.append('pending_reserved')
    if unknown: reasons.append('unknown_retained')
    if len(rows) > max_requests:
        reasons.append('more_than_five_requests' if max_requests == 5 else 'more_than_max_requests')
    if total > cap or shop > cap: reasons.append('run_cap_exceeded')
    diff = total-shop
    within = abs(diff) <= shop*Decimal('0.10') if shop else total == 0
    if not within: reasons.append('outside_10pct')
    if shop == 0: reasons.append('no_paid_usage_evidence')
    return {'run_id': go['run_id'], 'requests':len(rows),'ledger_vnd': decimal_text(total),
            'shop_delta_vnd': decimal_text(shop), 'diff_vnd': decimal_text(diff),
            'diff_pct': decimal_text(diff/shop*100) if shop else None,
            'within_10pct_arithmetic_only': within, 'pending':pending, 'unknown':unknown,
            'status':'MATCH' if not reasons else 'BLOCKED', 'reasons': reasons,
            'note':'Cần lead xác nhận cùng key + PC HOLD + shop đã cập nhật; JSON không chứng minh danh tính key/EOF.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    g=sub.add_parser('go'); g.add_argument('--run-id',required=True); g.add_argument('--out',type=Path,required=True)
    g.add_argument('--cap-vnd',default='300',help='Trần đã được lead duyệt, dương và không quá 5000đ')
    c=sub.add_parser('collect'); c.add_argument('--run-id',required=True); c.add_argument('--out',type=Path,required=True)
    c.add_argument('--sqlite',type=Path,help='DB fixture local, readonly; không adb')
    c.add_argument('--drain-clean',action='store_true',help='Người chạy xác nhận mọi transport/settlement đã xong, không tự suy từ ledger')
    c.add_argument('--scratch',type=Path,default=ROOT/'.scratch/a3-doi-soat')
    for parser in (g,c):
        parser.add_argument('--apply',action='store_true'); parser.add_argument('--serial')
        parser.add_argument('--adb',default=str(Path.home()/'Android/Sdk/platform-tools/adb'))
    d=sub.add_parser('compare')
    d.add_argument('--expected-cap-vnd',default='300',help='Trần trong GO đã duyệt; chỉ đối soát, không cấp GO')
    d.add_argument('--max-requests',type=int,default=5,help='Số request tối đa theo plan đã ghim')
    for name in ('ledger','usage-before','usage-after','go','out'): d.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args(argv)
    try:
        if args.command=='go':
            result=go_payload(args.run_id,now(),cap_vnd=args.cap_vnd); save(args.out,result)
            print(dump(result),end='')
            if args.apply: Adb(args.adb,args.serial).put_go(result)
            else: print('DRY_RUN: không adb; dùng --apply khi lead giao lượt.')
        elif args.command=='collect':
            need(not(args.sqlite and args.apply),'fixture_and_apply_conflict')
            if args.sqlite:
                result=extract(args.sqlite,args.run_id,drained=args.drain_clean)
                result['capture_method']='local_readonly_fixture'
            elif args.apply: result=collect_remote(Adb(args.adb,args.serial),args.scratch,args.run_id,args.drain_clean)
            else:
                print('DRY_RUN: chỉ sẽ đọc '+DB_PATH+' và -wal qua run-as; chưa tạo snapshot.'); return 0
            save(args.out,result); print(dump(result),end='')
        else:
            result=compare(read_json(args.ledger),read_json(args.usage_before),read_json(args.usage_after),read_json(args.go),
                           expected_cap_vnd=args.expected_cap_vnd,max_requests=args.max_requests)
            save(args.out,result); print(dump(result),end='')
            return 0 if result['status']=='MATCH' else 2
        return 0
    except (Blocked,OSError,TypeError,KeyError) as e:
        print(dump({'status':'BLOCKED','reason':str(e) if isinstance(e,Blocked) else type(e).__name__}),end='')
        return 2


if __name__=='__main__':
    raise SystemExit(main())
