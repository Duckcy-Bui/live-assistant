"""Xuất mapping/timing A4 từ LA-A3, không ghi log thô hoặc chữ hội thoại. Xem a4-xuat-log.md."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
LIMIT = 8 * 1024 * 1024
PACKAGE = 'vn.live.assistant'
ID = re.compile(r'[A-Za-z0-9_.:-]{1,128}')
SHA = re.compile(r'[0-9a-f]{64}')
CASES = {f'A4-G{i:02}' for i in range(1, 11)} | {f'A4-L{i:02}' for i in range(1, 6)}
IMAGES = {'general-01', 'general-05', 'docs-01', 'docs-02', 'docs-05', 'nest-02', 'nest-01',
          'code-03', 'code-02', 'docs-04', 'limit-obscured-number', 'limit-occluded-button',
          'limit-black', 'limit-tiny-text'}
THREADTIME = re.compile(r'^\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3,6}\s+(\d+)\s+(\d+)\s+([VDIWEF])\s+([^: ]+)\s*:\s?(.*)$')
MOC = {'luot', 'mau', 'ly_do', 'chot_ms', 'tuong_chot_ms', 'chu_nhan_cuoi_ms',
       'chu_dau_ms', 'doan_dau_ms', 'am_dau_cb_ms', 'ket_ms'}
FRAME = {'luot', 'yeu_cau', 'gui_ms', 'co_anh', 'seq', 'ca', 'anh', 'khung_tuoi_ms',
         'khung_sau_doi_anh_ms', 'khop_anh', 'gan_nhat', 'khop_gan_nhat', 'gan_thu_hai',
         'khop_thu_hai', 'gap', 'hoa'}


class Blocked(Exception):
    """Chỉ tạo với mã cố định, không đưa nội dung đầu vào vào exception."""


def need(ok, code):
    if not ok:
        raise Blocked(code)


def code(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def positive(value):
    return type(value) is int and 0 < value <= 2**31 - 1


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def packed(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()


def read_private(path):
    path = Path(path).absolute()
    need(path.resolve().is_relative_to(PROJECT.resolve()), 'input_outside_project')
    # Không đọc cả key trong project nếu người vận hành chọn nhầm đường dẫn.
    need('key' not in path.name.lower() and path.suffix in {'.json', '.txt', '.log'}, 'invalid_input_path')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode) == 0o600 and
             s.st_uid == os.getuid() and s.st_nlink == 1, 'input_requires_owned_regular_0600')
        need(s.st_size <= LIMIT, 'input_too_large')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(LIMIT + 1)
        need(len(raw) <= LIMIT, 'input_too_large')
        return raw
    finally:
        os.close(fd)


def load(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            need(k not in result, 'duplicate_json_field')
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(Blocked('nonfinite_json')))


def validate_plan(plan):
    fields = {'schema_version', 'run_id', 'device_id', 'android_apk_sha256',
              'conversation_sha256', 'rubric_sha256', 'items'}
    need(isinstance(plan, dict) and set(plan) == fields, 'invalid_plan_fields')
    need(type(plan['schema_version']) is int and plan['schema_version'] == 1, 'invalid_plan_version')
    need(code(plan['run_id']) and code(plan['device_id']), 'invalid_plan_identity')
    need(all(isinstance(plan[k], str) and SHA.fullmatch(plan[k]) for k in
             ('android_apk_sha256', 'conversation_sha256', 'rubric_sha256')), 'invalid_plan_sha')
    need(isinstance(plan['items'], list) and 1 <= len(plan['items']) <= 15, 'invalid_plan_items')
    requests, cases, attempts = set(), set(), set()
    item_fields = {'case_id', 'request_id', 'attempt_id', 'marked_before_question', 'setup_confirmed'}
    for item in plan['items']:
        need(isinstance(item, dict) and set(item) == item_fields, 'invalid_binding_fields')
        need(isinstance(item['case_id'], str) and item['case_id'] in CASES and
             item['case_id'] not in cases, 'duplicate_or_unknown_case')
        need(code(item['request_id']) and item['request_id'] not in requests, 'duplicate_or_invalid_request')
        need(code(item['attempt_id']) and item['attempt_id'] not in attempts, 'duplicate_or_invalid_attempt')
        need(all(type(item[k]) is bool for k in ('marked_before_question', 'setup_confirmed')), 'invalid_manual_flags')
        requests.add(item['request_id']); cases.add(item['case_id']); attempts.add(item['attempt_id'])


def request_identity(request):
    need(code(request) and '-' in request, 'invalid_request_identity')
    sid, turn = request.rsplit('-', 1)
    need(code(sid) and re.fullmatch(r'[1-9][0-9]{0,9}', turn) is not None, 'invalid_request_identity')
    need(positive(int(turn)), 'invalid_request_turn')
    return sid, int(turn)


def ledger_requests(ledger, plan):
    need(isinstance(ledger, dict) and type(ledger.get('version')) is int and ledger['version'] == 1 and
         ledger.get('run_id') == plan['run_id'] and isinstance(ledger.get('rows'), list), 'ledger_run_changed')
    result = {}
    for row in ledger['rows']:
        need(isinstance(row, dict) and code(row.get('id')) and row['id'] not in result, 'duplicate_or_invalid_ledger_id')
        need(row.get('run_id') == plan['run_id'], 'ledger_row_run_changed')
        result[row['id']] = row
    need(all(item['request_id'] in result for item in plan['items']), 'request_missing_from_ledger')
    return result


def integer(value, *, nullable=False, signed=False):
    if value == '-' and nullable:
        return None
    pattern = r'-?[0-9]{1,19}' if signed else r'[0-9]{1,19}'
    need(isinstance(value, str) and re.fullmatch(pattern, value) is not None, 'invalid_log_integer')
    n = int(value)
    need(abs(n) <= 10**18, 'log_integer_out_of_range')
    return n


def score(value):
    if value == '-':
        return None
    need(isinstance(value, str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', value) is not None,
         'invalid_frame_score')
    n = float(value)
    need(math.isfinite(n) and 0 <= n <= 1, 'invalid_frame_score')
    return n


def image(value):
    need(value == '-' or value in IMAGES, 'invalid_image_code')
    return None if value == '-' else value


def fields(text, allowed, required):
    result = {}
    for token in text.split()[1:]:
        need('=' in token, 'invalid_log_field')
        k, v = token.split('=', 1)
        need(k in allowed and k not in result, 'unknown_or_duplicate_log_field')
        result[k] = v
    need(required <= result.keys(), 'missing_log_field')
    return result


def parse_log(raw, pid):
    need(positive(pid), 'invalid_pid')
    need(len(raw) <= LIMIT, 'log_too_large')
    starts, frames, mocs = {}, {}, {}
    ignored = 0
    # Chỉ xuất trường allowlist. Log trạng thái có thể chứa chữ; không chép/log lại dòng bị bỏ qua.
    for line_no, line in enumerate(raw.decode('utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('--------- beginning of '):
            continue
        match = THREADTIME.fullmatch(line)
        need(match is not None, 'requires_threadtime_with_pid')
        actual_pid, tid, level, tag, body = match.groups()
        if int(actual_pid) != pid or tag != 'LA-A3' or level != 'I':
            ignored += 1
            continue
        kind = body.split(' ', 1)[0]
        if kind not in {'luot_bat_dau', 'khung', 'moc'}:
            ignored += 1
            continue
        if kind == 'luot_bat_dau':
            f = fields(body, {'luot'}, {'luot'})
        elif kind == 'moc':
            f = fields(body, MOC, MOC)
        else:
            f = fields(body, FRAME, {'luot', 'yeu_cau', 'gui_ms', 'co_anh'})
        turn = integer(f['luot'])
        need(positive(turn), 'invalid_log_turn')
        target = starts if kind == 'luot_bat_dau' else frames if kind == 'khung' else mocs
        need(turn not in target, 'ambiguous_pid_turn')
        target[turn] = (line_no, int(tid), f)
    need(bool(frames), 'no_request_frames')
    return starts, frames, mocs, ignored


def export(raw, plan_raw, ledger_raw, pid):
    plan = load(plan_raw); validate_plan(plan)
    ledger_requests(load(ledger_raw), plan)
    starts, frames, mocs, ignored = parse_log(raw, pid)
    indexed = {}
    for turn, frame in frames.items():
        req = frame[2]['yeu_cau']
        sid, request_turn = request_identity(req)
        need(turn == request_turn and req not in indexed, 'request_turn_changed')
        need(turn in starts and starts[turn][0] < frame[0], 'missing_turn_start')
        indexed[req] = (sid, turn, frame)
    mapping = dict(schema_version=1, conversation_sha256=plan['conversation_sha256'],
                   rubric_sha256=plan['rubric_sha256'], items=[])
    timing = dict(schema_version=1, device_id=plan['device_id'],
                  android_apk_sha256=plan['android_apk_sha256'], records=[])
    provenance = dict(schema_version=1, run_id=plan['run_id'], pid=pid, tag='LA-A3',
                      log_sha256=sha(raw), plan_sha256=sha(plan_raw), ledger_sha256=sha(ledger_raw),
                      ignored_lines=ignored, records=[], acceptance='UNASSESSED')
    for item in plan['items']:
        req = item['request_id']
        need(req in indexed, 'request_missing_from_log')
        sid, turn, (frame_line, _, f) = indexed[req]
        start_line, start_tid, _ = starts[turn]
        moc = mocs.get(turn)
        if moc:
            moc_line, moc_tid, m = moc
            need(moc_line > frame_line and moc_tid == start_tid, 'moc_not_bound_to_turn')
            need(m['mau'] == '0', 'sample_turn_not_a4')
            need(code(m['ly_do']), 'invalid_reason_code')
            stamps = {k: integer(v, nullable=True) for k, v in m.items() if k.endswith('_ms')}
            need(stamps['chot_ms'] is not None and stamps['ket_ms'] is not None and
                 stamps['ket_ms'] >= stamps['chot_ms'], 'invalid_moc_interval')
        else:
            stamps = {}; moc_line = None
        sent = integer(f['gui_ms'], nullable=True)
        if moc and sent is not None:
            need(stamps['chot_ms'] <= sent <= stamps['ket_ms'], 'frame_outside_turn')
        need(f['co_anh'] in {'true', 'false'}, 'invalid_has_image')
        if 'ca' in f:
            need(f['ca'] in {'-', item['case_id']}, 'frame_case_changed')
        evidence = dict(session_id=sid, turn=turn, attempt_id=item['attempt_id'], request_id=req,
                        seq=integer(f.get('seq', '-'), nullable=True),
                        khung_sau_doi_anh_ms=integer(f.get('khung_sau_doi_anh_ms', '-'), nullable=True, signed=True),
                        gan_nhat=image(f.get('gan_nhat', '-')),
                        hoa=integer(f.get('hoa', '-'), nullable=True),
                        gap=score(f.get('gap', '-')), khop_anh=score(f.get('khop_anh', '-')))
        # Không ảnh/không ca thì không nâng bằng chứng pixel thành đủ điều kiện.
        if f['co_anh'] == 'false' or f.get('ca', '-') == '-':
            evidence = None
        mapping['items'].append(dict(case_id=item['case_id'], session_id=sid, turn=turn,
                                     attempt_id=item['attempt_id'], marked_before_question=item['marked_before_question'],
                                     setup_confirmed=item['setup_confirmed'], frame_evidence=evidence))
        timing['records'].append(dict(case_id=item['case_id'], session_id=sid, turn=turn,
                                      attempt_id=item['attempt_id'], clock='a06_monotonic',
                                      clock_alignment_confirmed=False, turn_final_ms=stamps.get('chot_ms'),
                                      tts_on_start_ms=stamps.get('am_dau_cb_ms'), method=None,
                                      uncertainty_ms=None, useful_first_sentence_confirmed=False))
        provenance['records'].append(dict(case_id=item['case_id'], run_id=plan['run_id'], session_id=sid,
                                           turn=turn, attempt_id=item['attempt_id'], request_id=req,
                                           start_line=start_line, frame_line=frame_line, moc_line=moc_line,
                                           gui_ms=sent, missing_moc=moc is None))
    mapping_raw = packed(mapping)
    timing['mapping_sha256'] = sha(mapping_raw)
    return {'mapping.json': mapping_raw, 'timing.json': packed(timing), 'source.json': packed(provenance)}


def collect(adb, serial):
    need(code(serial) and '/' not in serial, 'invalid_serial')
    prefix = [str(adb), '-s', serial]
    def run(args):
        r = subprocess.run(prefix + args, capture_output=True, timeout=30)
        need(r.returncode == 0, 'adb_failed')
        return r.stdout
    def app_pid():
        raw = run(['shell', 'pidof', PACKAGE]).strip()
        need(re.fullmatch(rb'[1-9][0-9]{0,9}', raw) is not None and positive(int(raw)), 'requires_one_app_pid')
        return int(raw)
    pid = app_pid()
    raw = run(['logcat', '-d', '-v', 'threadtime', '--pid=' + str(pid), '-s', 'LA-A3:I', '*:S'])
    need(len(raw) <= LIMIT, 'log_too_large')
    need(app_pid() == pid, 'app_restarted_during_capture')
    return pid, raw


def write_bundle(path, bundle):
    path = Path(path).absolute()
    need(path.parent.resolve().is_relative_to(PROJECT.resolve()), 'output_outside_project')
    # Tạo mới cả thư mục, không ghi đè bundle cũ/symlink; không ghi log thô.
    path.mkdir(mode=0o700)
    for name, raw in bundle.items():
        fd = os.open(path / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)


def validate_destination(path):
    path = Path(path).absolute()
    need(path.parent.resolve().is_relative_to(PROJECT.resolve()), 'output_outside_project')
    need(path.parent.is_dir() and not os.path.lexists(path), 'output_requires_new_directory')


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, 'BLOCKED invalid_cli\n')


def main(argv=None):
    ap = Parser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--log', type=Path)
    mode.add_argument('--collect', action='store_true')
    ap.add_argument('--pid', type=int)
    ap.add_argument('--serial')
    ap.add_argument('--adb', type=Path, default=Path.home() / 'Android/Sdk/platform-tools/adb')
    ap.add_argument('--plan', type=Path, required=True)
    ap.add_argument('--ledger', type=Path, required=True)
    ap.add_argument('--out-dir', type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        plan_raw = read_private(args.plan); ledger_raw = read_private(args.ledger)
        plan = load(plan_raw); validate_plan(plan)
        ledger_requests(load(ledger_raw), plan)
        validate_destination(args.out_dir)
        if args.collect:
            need(args.serial is not None and args.pid is None, 'collect_requires_serial_not_pid')
            pid, raw = collect(args.adb, args.serial)
        else:
            need(positive(args.pid) and args.serial is None, 'offline_requires_pid')
            pid, raw = args.pid, read_private(args.log)
        bundle = export(raw, plan_raw, ledger_raw, pid)
        write_bundle(args.out_dir, bundle)
        print(json.dumps(dict(status='EXPORTED',records=len(load(bundle['timing.json'])['records']),
                              acceptance='UNASSESSED')))
        return 0
    except Blocked as error:
        print(json.dumps(dict(status='BLOCKED', code=str(error))))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError, subprocess.SubprocessError):
        print(json.dumps(dict(status='BLOCKED', code='invalid_source_or_io')))
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
