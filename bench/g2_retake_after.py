"""Hậu kiểm G2 bù; mặc định fixture/0 GET. --live chỉ theo GO của lead."""
import argparse
from datetime import datetime
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from statistics import median
import sys

from bench import drain_check as D, owner_content as C, owner_turns as T

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT/'tests/fixtures'
DEFAULT = FIXTURES/'g2-retake-after/manifest.json'
COUNTS = ('attempts_sent', 'late_header_attempts', 'recovered_known',
          'late_header_recovered_known', 'unknown', 'pool_full', 'pending', 'reserved', 'missing_ledger')


class Blocked(ValueError):
    pass


def require(condition, code):
    if not condition:
        raise Blocked(code)


def stamp():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def write(path, value):
    C.private_write(path, value)
    return D.sha(path.read_bytes())


def source(base, spec, *, fixture=False, private=False):
    require(isinstance(spec, dict) and set(spec) == {'path', 'sha256'}, 'invalid_source_spec')
    path = D.inside(base/spec['path'])
    require(not fixture or path.resolve().is_relative_to(FIXTURES.resolve()), 'fixture_source_outside_fixtures')
    raw = D.pinned(path, spec['sha256'])
    if private and not fixture:
        require(C.private_read(path) == raw, 'private_source_changed')
    return raw


def usage_valid(value):
    require(isinstance(value, dict), 'invalid_usage')
    moment = datetime.fromisoformat(value['at'])
    require(moment.tzinfo is not None, 'usage_timezone_missing')
    require(D.number(value.get('vnd')) and value['vnd'] >= 0, 'invalid_usage_amount')
    ledger = value.get('ledger')
    require(isinstance(ledger, dict), 'usage_ledger_missing')
    require(D.number(ledger.get('total_vnd')) and ledger['total_vnd'] >= 0 and
            D.number(ledger.get('unknown_vnd')) and 0 <= ledger['unknown_vnd'] <= ledger['total_vnd'],
            'invalid_usage_ledger')
    require(ledger.get('day') == moment.astimezone().date().isoformat(), 'usage_ledger_day_mismatch')
    by = ledger.get('by_status')
    require(isinstance(by, dict) and all(isinstance(r, dict) and D.number(r.get('vnd')) and r['vnd'] >= 0 and
            type(r.get('count')) is int and r['count'] >= 0 for r in by.values()), 'invalid_usage_status')
    require(abs(sum(r['vnd'] for r in by.values())-ledger['total_vnd']) <= .0003 and
            abs(by.get('unknown', {}).get('vnd', 0)-ledger['unknown_vnd']) <= .0003, 'usage_ledger_sum_mismatch')
    return moment


def read_summaries(raw, sid):
    """Chỉ lưu allowlist số/ID, không sao chép phần log hoặc nội dung hội thoại."""
    groups = {}
    for line in raw.splitlines(keepends=True):
        if b'LLM_DRAIN_SUMMARY' not in line:
            continue
        require(line.endswith(b'\n'), 'partial_drain_summary')
        payload = line.split(b'LLM_DRAIN_SUMMARY', 1)[1].strip()
        row = D.decode(payload)
        require(isinstance(row, dict), 'invalid_drain_summary')
        if row.get('session_id') != sid:
            continue
        require(row.get('type') == 'llm_drain_summary' and row.get('scope') == 'llm_session_cohort', 'invalid_summary_scope')
        require(type(row.get('cohort')) is int and row['cohort'] > 0, 'summary_cohort_missing')
        require(row.get('phase') in ('stopping', 'drained', 'incomplete') and
                all(type(row.get(k)) is int and row[k] >= 0 for k in COUNTS), 'invalid_summary_counts')
        require(type(row.get('llm_clean')) is bool and row['llm_clean'] ==
                (row['pending'] == row['reserved'] == row['missing_ledger'] == 0), 'summary_clean_conflict')
        require(row['recovered_known'] <= row['attempts_sent'] and
                row['late_header_attempts'] <= row['attempts_sent'] and
                row['late_header_recovered_known'] <= min(row['recovered_known'], row['late_header_attempts']),
                'summary_counts_conflict')
        clean = {k: row[k] for k in ('cohort', 'phase', 'llm_clean')+COUNTS}
        slots = groups.setdefault(row['cohort'], {})
        key = 'stopping' if row['phase'] == 'stopping' else 'final'
        require(key not in slots or slots[key] == clean, 'conflicting_summary_cohort')
        slots[key] = clean
    require(bool(groups) and all('final' in g for g in groups.values()) and
            min(groups) == 1 and max(groups) == len(groups), 'drain_summary_missing_final')
    finals = [g['final'] for _, g in sorted(groups.items())]
    result = dict(session_id=sid, scope='llm_session_cohort', cohorts=finals,
                  totals={k: sum(r[k] for r in finals) for k in COUNTS},
                  llm_clean=all(r['llm_clean'] and r['phase'] == 'drained' for r in finals),
                  note='LLM-only; không thay drain_check LLM+TTS/toàn buổi; unknown vẫn tính tiền.')
    return result


def shutdown_is_clean(port, pids):
    """Đọc proc, không kết nối cổng, không gửi signal hoặc dừng tiến trình."""
    require(type(port) is int and 1 <= port <= 65535 and isinstance(pids, list) and pids and
            all(type(pid) is int and pid > 1 for pid in pids), 'shutdown_identity_missing')
    for filename in ('/proc/net/tcp', '/proc/net/tcp6'):
        for line in Path(filename).read_text().splitlines()[1:]:
            fields = line.split()
            if fields[3] == '0A' and int(fields[1].rsplit(':', 1)[1], 16) == port:
                return False
    return all(not Path(f'/proc/{pid}').exists() for pid in pids)


def confirm_shutdown(gate_hash, live):
    require(sys.stdin.isatty(), 'shutdown_needs_interactive_terminal')
    token = 'SHUTDOWN '+gate_hash[:16]
    print('Cổng sạch SHA256='+gate_hash+'; tắt đúng launcher bằng Ctrl+C, kiểm/dọn worker của phiên.')
    answer = input('Sau khi đã tắt, nhập '+token+': ')
    require(answer == token, 'shutdown_not_confirmed')
    require(shutdown_is_clean(live['port'], live['pids']), 'shutdown_port_or_pid_still_alive')
    return dict(confirmed=True, checked_at=stamp(), port=live['port'], pids=live['pids'], clean=True)


def live_snapshot(config, ledger):
    from server.voice.spike import shop_usage as shop
    cfg = shop.shop_config(config)
    require(Path(cfg.key_path).expanduser().resolve() ==
            Path('~/.config/shopaikey/live-assistant.key').expanduser().resolve(), 'wrong_live_key_path')
    return shop.snapshot(ledger_path=ledger, config=config)  # đúng một GET, không retry


def timing_stats(rows):
    values = sorted(r['final_to_playback_ms'] for r in rows
                    if D.number(r.get('final_to_playback_ms')))
    measured = [r for r in rows if r['latency']['eligible_for_measured_check']]
    return dict(turns=len(rows), raw_p50_ms=median(values) if values else None,
                raw_p90_ms=values[math.ceil(.9*len(values))-1] if values else None,
                measured=len(measured), measured_over_6s=sum(r['latency']['within_target'] is False for r in measured),
                note='Số thô không thay L-21; không cộng thiếu calibration thành0.')


def table(report, timing=None, content=None, diff=None):
    items = [dict(id=f'G2-0{i}', status='CHƯA ĐỦ BẰNG CHỨNG', detail='UNRUN') for i in range(1, 6)]
    if timing:
        items[0]['detail'] = dict(observed_turns=timing['turns'],
            note='Cần health/thời lượng dùng thật, không rớt/treo/mất câu/restart; không suy từ hai mốc turns.')
        items[1]['detail'] = timing
    if diff:
        items[2].update(status='KHÔNG ĐẠT' if diff['within_10pct'] is False else 'CHƯA CHỐT', detail=diff)
    if content:
        items[3]['detail'] = dict(cards=content['summary'], unmarked=content['unmarked_exchanges'],
            auxiliary=content['auxiliary_summary'], note='30 thẻ owner không thay bộ20guidance/10limits hoặc WER; chấm nghĩa do người duyệt.')
    items[4]['detail'] = 'Cần kiểm Firefox/cửa sổ/con trỏ/điều khiển/riêng tư thật; tool không tự nghiệm thu.'
    if report['mode'] == 'DRY_RUN_FIXTURE':
        for row in items:
            row['status'] = 'FIXTURE — KHÔNG NGHIỆM THU'
    return items


def run(manifest_path, out_dir, *, live=False, manifest_sha256=None, max_run_vnd=None,
        usage_fetch=None, shutdown_confirm=None):
    """Mọi output mới0600; fixture tạo SQLite riêng, live ledger chỉ đọc. Không subprocess."""
    out_dir = D.inside(out_dir)
    out_dir.mkdir(mode=0o700)  # exclusive: không ghi đè một đợt hậu kiểm trước
    report = dict(schema_version=1, mode='LIVE' if live else 'DRY_RUN_FIXTURE', acceptance='DRAFT_UNASSESSED',
                  started_at=stamp(), steps=[], status='RUNNING', get_count=0)
    timing = content = difference = None
    stage = 'preflight'
    def save(name, value):
        digest = write(out_dir/name, value)
        report['steps'].append(dict(step=stage, status='COMPLETE', file=name, sha256=digest))
        return digest
    try:
        manifest_path = D.inside(manifest_path)
        raw = D.pinned(manifest_path, manifest_sha256) if live else manifest_path.read_bytes()
        spec = D.decode(raw); fixture = not live
        require(isinstance(spec, dict) and type(spec.get('schema_version')) is int and spec['schema_version'] == 1,
                'manifest_schema')
        require(spec.get('mode') == ('live' if live else 'fixture'), 'manifest_mode_requires_explicit_live')
        sid, run_id = spec.get('session_id'), spec.get('run_id')
        require(all(isinstance(x, str) and re.fullmatch(C.ID_PATTERN, x) for x in (sid, run_id)), 'invalid_session_or_run')
        require(spec.get('requests_stopped_confirmed') is True, 'requests_not_stopped')
        report.update(session_id=sid, run_id=run_id, manifest_sha256=D.sha(raw))
        sources = spec['sources']; base = manifest_path.parent
        loaded = {k: source(base, v, fixture=fixture, private=k in ('conversation', 'turns', 'mapping', 'review'))
                  for k, v in sources.items()}
        require({'trace', 'turns', 'conversation', 'before', 'server_log'} <= loaded.keys(), 'missing_sources')
        before = D.decode(loaded['before']); before_at = usage_valid(before)
        mapping = D.decode(loaded['mapping']) if 'mapping' in loaded else []
        calibration = D.decode(loaded['calibration']) if 'calibration' in loaded else None
        cohort = D.decode(loaded['cohort']) if 'cohort' in loaded else None
        if live:
            control = spec['live']
            require(isinstance(control.get('go_ref'), str) and bool(control['go_ref'].strip()), 'go_reference_missing')
            require(D.number(max_run_vnd) and max_run_vnd > 0, 'live_cap_required')
            require(before_at.astimezone().date() == datetime.now().astimezone().date(), 'usage_date_changed_before_get')
            config = D.inside(base/control['config']); ledger = D.inside(base/spec['ledger'])
            require(type(control.get('port')) is int and isinstance(control.get('pids'), list) and control['pids'],
                    'shutdown_identity_missing')
        else:
            require('after' in loaded and 'ledger_rows' in loaded, 'fixture_sources_missing')
            ledger = out_dir/'fixture-ledger.sqlite3'
            rows = D.decode(loaded['ledger_rows'])
            with sqlite3.connect(ledger) as con:
                con.execute('CREATE TABLE requests(id TEXT PRIMARY KEY,day TEXT,reserved TEXT,amount TEXT,status TEXT,bucket TEXT)')
                con.execute('CREATE TABLE request_clock(id TEXT PRIMARY KEY,wall REAL)')
                for row in rows:
                    con.execute('INSERT INTO requests VALUES(?,?,?,?,?,?)', tuple(row[k] for k in
                        ('request_id', 'day', 'reserved_vnd', 'amount_vnd', 'status', 'bucket')))
                    con.execute('INSERT INTO request_clock VALUES(?,?)', (row['request_id'], row['created_wall_s']))
            ledger.chmod(0o600)
            # Dữ liệu tổng hợp đã commit không phải hội thoại chủ dự án; copy0600 để kiểm reader như khi dùng thật.
            fd = os.open(out_dir/'fixture-conversation.json', os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as f:
                f.write(loaded['conversation'])
            require(C.private_read(out_dir/'fixture-conversation.json') == loaded['conversation'], 'fixture_copy_changed')
        report['source_sha256'] = {k: D.sha(v) for k, v in loaded.items()}

        stage = 'drain_check'
        rows, ledger_pin = D.ledger_snapshot(ledger)
        drain = D.inspect(rows, [loaded['trace']], [sid], before_at.timestamp()*1000,
                          turn_logs=[loaded['turns']], cohort=cohort)
        drain['sources'] = dict(ledger=ledger_pin, sha256=report['source_sha256'])
        gate_hash = save('01-drain-check.json', drain)
        require(drain['gate']['clean'], 'drain_gate_blocked')

        stage = 'shutdown'
        if live:
            print(drain['checked_at'], drain['gate']['status'], 'pending=[] reserved=0 SHA256='+gate_hash)
            for row in drain['requests']:
                print(row['request_id'], row['ledger_status'], row['reason'], row['amount_vnd'])
            proof = (shutdown_confirm or confirm_shutdown)(gate_hash, control)
            require(isinstance(proof, dict) and proof.get('clean') is True and proof.get('confirmed') is True,
                    'shutdown_not_confirmed')
            _, after_shutdown_pin = D.ledger_snapshot(ledger)
            require(after_shutdown_pin['logical_sha256'] == ledger_pin['logical_sha256'], 'ledger_changed_after_gate')
        else:
            proof = dict(confirmed=True, clean=True, fixture=True, checked_at=stamp())
        save('02-shutdown.json', proof)

        stage = 'shop_usage_after'
        if live:
            require(before_at.astimezone().date() == datetime.now().astimezone().date(), 'usage_date_changed_before_get')
            report['get_count'] = 1  # số lần thử, lỗi cũng không retry
            after = (usage_fetch or live_snapshot)(config, ledger)
        else:
            after = D.decode(loaded['after'])
        save('03-usage-after.json', after)
        after_at = usage_valid(after)
        require(after_at >= before_at and after_at.astimezone().date() == before_at.astimezone().date(), 'usage_date_changed')
        require(after['vnd'] >= before['vnd'] and after['ledger']['total_vnd'] >= before['ledger']['total_vnd'],
                'usage_counter_regressed')
        if live:
            # shop_usage.at có độ phân giải GIÂY; cùng giây với gate không phải ảnh chụp trước gate.
            require(after_at.timestamp()*1000+1000 > ledger_pin['read_finished_at_ms'], 'usage_before_drain_gate')
            from server.voice.spike.shop_usage import ledger_snapshot
            current = ledger_snapshot(ledger, day=after['ledger']['day'])
            require(current == after['ledger'], 'usage_ledger_snapshot_mismatch')

        stage = 'diff'
        from server.voice.spike.shop_usage import diff
        difference = diff(before, after)
        save('04-cost-diff.json', difference)
        require(abs(difference['ledger_delta_vnd']-float(drain['totals']['ledger_vnd'])) <= .001,
                'ledger_delta_outside_session_scope')
        require(not live or difference['shop_delta_vnd'] <= max_run_vnd, 'real_run_cap_exceeded')

        stage = 'owner_turns'
        turns = T.collect(loaded['turns'], mapping, calibration, allowed_sessions=[sid])
        require(not turns['diagnostics'], 'turn_log_diagnostics')
        save('05-owner-turns.json', turns)
        observed = [r for r in turns['rows'] if r['status'] == 'OBSERVED'] + turns['unmapped_turns']
        timing = timing_stats(observed)

        stage = 'owner_content'
        content = C.assess(loaded['conversation'], sid, run_id, turn_raw=loaded['turns'],
                           review=D.decode(loaded['review']) if 'review' in loaded else None)
        require(not content['turn_log_bad_lines'], 'content_log_diagnostics')
        save('06-owner-content.json', content)

        stage = 'llm_drain_summary'
        summary = read_summaries(loaded['server_log'], sid)
        save('07-llm-drain-summary.json', summary)
        require(summary['llm_clean'], 'llm_summary_incomplete')
        report['status'] = 'COMPLETE_DRAFT'
    except (Blocked, ValueError, OSError, TypeError, KeyError, sqlite3.Error, RuntimeError, EOFError,
            OverflowError, AttributeError) as exc:
        report['status'] = 'BLOCKED'
        # Chỉ exception có mã do tool định nghĩa mới được ghi; không chép HTTP/SQL/text nguồn vào output.
        report['steps'].append(dict(step=stage, status='BLOCKED', code=str(exc) if isinstance(exc, Blocked) else 'invalid_or_unavailable_source'))
    report.update(finished_at=stamp(), table=table(report, timing, content, difference))
    write(out_dir/'result.json', report)
    return report


def brief(row):
    detail = row['detail']
    if not isinstance(detail, dict):
        return detail
    keys = {'G2-01': ('observed_turns',), 'G2-02': ('turns', 'raw_p50_ms', 'raw_p90_ms', 'measured', 'measured_over_6s'),
            'G2-03': ('shop_delta_vnd', 'ledger_delta_vnd', 'ledger_unknown_delta_vnd', 'within_10pct'),
            'G2-04': ('cards', 'unmarked', 'auxiliary')}
    return json.dumps({k: detail[k] for k in keys[row['id']] if k in detail}, ensure_ascii=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true', help='mặc định: chỉ fixture,0GET')
    mode.add_argument('--live', action='store_true', help='chỉ khi lead cấp GO; đúng1GET sau cổng/cleanup')
    parser.add_argument('--manifest', type=Path, default=DEFAULT)
    parser.add_argument('--manifest-sha256', help='bắt buộc với --live')
    parser.add_argument('--max-run-vnd', type=float, help='trần của GO buổi, bắt buộc với --live')
    parser.add_argument('--out-dir', type=Path, required=True, help='thư mục project MỚI,0700')
    args = parser.parse_args(argv)
    if not args.live:
        from bench.run_g2_checks import OFFLINE_GUARD
        exec(OFFLINE_GUARD, {})
    try:
        report = run(args.manifest, args.out_dir, live=args.live, manifest_sha256=args.manifest_sha256,
                     max_run_vnd=args.max_run_vnd)
    except (ValueError, OSError):
        parser.error('Output/phạm vi không hợp lệ hoặc đã tồn tại; không ghi đè.')
    print(report['mode'], report['status'], 'GET_attempts='+str(report['get_count']))
    print('| Tiêu chí | Bản nháp | Số liệu/chỗ còn thiếu |\n|---|---|---|')
    for row in report['table']:
        print('| '+row['id']+' | '+row['status']+' | '+brief(row)+' |')
    return 0 if report['status'] == 'COMPLETE_DRAFT' else 3


if __name__ == '__main__':
    raise SystemExit(main())
