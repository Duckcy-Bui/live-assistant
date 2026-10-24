"""Chỉ log số/mã giả và adb giả; kiểm bằng tool A4 thật, không chạm thiết bị/mạng/key."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

import pytest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('a4_xuat_log', ROOT / 'android/tools/a4_xuat_log.py')
x = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x)
from bench import android_a4 as a4

PID = 4312
TEXT = 'OWNER_CONVERSATION_FIXTURE_NEVER_EXPORT'
CASES = a4.CASES


def line(body, *, pid=PID, tid=PID, tag='LA-A3', level='I'):
    return f'10-24 23:19:01.123  {pid}  {tid} {level} {tag}: {body}\n'


def sample(n=1):
    plan = dict(schema_version=1, run_id='FAKE-A4-001', device_id='FAKE-A06',
                android_apk_sha256='a' * 64, conversation_sha256='b' * 64, rubric_sha256='c' * 64, items=[])
    ledger = dict(version=1, run_id=plan['run_id'], rows=[])
    log = ''
    for i, cid in enumerate(CASES[:n], 1):
        request = f'fixture-session-{i}'
        plan['items'].append(dict(case_id=cid, request_id=request, attempt_id=f'{cid}-1',
                                  marked_before_question=False, setup_confirmed=False))
        ledger['rows'].append(dict(id=request, run_id=plan['run_id']))
        t = 20000 + (i - 1) * 1000
        log += line(f'luot_bat_dau luot={i}')
        log += line(f'khung luot={i} yeu_cau={request} gui_ms={t + 10} co_anh=true seq={i} ca={cid} '
                    f'anh={a4.FRAME_IMAGES[cid]} khung_tuoi_ms=143 khung_sau_doi_anh_ms=57 '
                    f'khop_anh=1.00000000 gan_nhat={a4.FRAME_IMAGES[cid]} khop_gan_nhat=1.00000000 '
                    'gan_thu_hai=fixture_other khop_thu_hai=0.99960069 gap=0.00039931 hoa=0', tid=5000)
        log += line(f'moc luot={i} mau=0 ly_do=xong chot_ms={t} tuong_chot_ms=1792850000000 '
                    f'chu_nhan_cuoi_ms={t} chu_dau_ms={t + 50} doan_dau_ms={t + 50} '
                    f'am_dau_cb_ms={t + 150} ket_ms={t + 160}')
    return log, plan, ledger


def export(log=None, plan=None, ledger=None):
    original = sample()
    return x.export((original[0] if log is None else log).encode(),
                    x.packed(original[1] if plan is None else plan),
                    x.packed(original[2] if ledger is None else ledger), PID)


def test_exact_schema_15_cases_mapping_sha_and_real_a4_consumer():
    log, plan, ledger = sample(15)
    fixtures = ROOT / 'tests/fixtures/android-a4'
    raws = {n: (fixtures / f'{n}.json').read_bytes() for n in ('conversation', 'rubric', 'review')}
    plan.update(conversation_sha256=a4.digest(raws['conversation']), rubric_sha256=a4.digest(raws['rubric']))
    bundle = export(log, plan, ledger)
    mapping = x.load(bundle['mapping.json']); timing = x.load(bundle['timing.json'])
    assert set(mapping) == {'schema_version', 'conversation_sha256', 'rubric_sha256', 'items'}
    assert timing['mapping_sha256'] == a4.digest(bundle['mapping.json'])
    assert len(mapping['items']) == len(timing['records']) == 15
    assert all(not b['marked_before_question'] and not b['setup_confirmed'] for b in mapping['items'])
    for bound in mapping['items']:
        assert set(bound) == {'case_id', 'session_id', 'turn', 'attempt_id', 'marked_before_question', 'setup_confirmed', 'frame_evidence'}
        assert bound['frame_evidence']['request_id'] == f"{bound['session_id']}-{bound['turn']}"
        assert a4.frame_gate(bound, bound['case_id'])['status'] == 'PASS'
    result = a4.content(raws['conversation'], raws['rubric'], bundle['mapping.json'])
    assert result['guidance']['status'] == 'INSUFFICIENT'
    assert result['limits']['status'] == 'INSUFFICIENT'
    assert all('UNMARKED' in r['issues'] and 'setup_not_confirmed' in r['issues'] for r in result['records'])
    latency = a4.latency_result(bundle['timing.json'], x.load(raws['rubric']), bundle['mapping.json'], result)
    assert latency['status'] == 'UNASSESSED' and latency['missing'] == 15
    assert all(r['raw_callback_ms'] == 150 and r['latency_ms'] is None for r in latency['rows'])
    assert all(r['method'] is None and r['clock_alignment_confirmed'] is False and
               r['useful_first_sentence_confirmed'] is False and r['uncertainty_ms'] is None for r in timing['records'])
    assert 'first_audible_ms' not in bundle['timing.json'].decode()


def test_allowlist_filters_pid_tag_level_and_state_text_never_exported():
    log, plan, ledger = sample()
    ignored = line('moc luot=1 ' + TEXT, pid=9999) + line(TEXT, tag='OTHER') + line(TEXT, level='W')
    ignored += line('TrangThaiPhien(cauHoiCuoi=' + TEXT + ')')
    bundle = export(ignored + log, plan, ledger)
    assert TEXT not in repr(bundle)
    assert x.load(bundle['source.json'])['ignored_lines'] == 4
    assert x.load(bundle['source.json'])['records'][0]['run_id'] == plan['run_id']


@pytest.mark.parametrize('changed', ['other_session', 'turn', 'run', 'row_run', 'no_ledger', 'duplicate_ledger'])
def test_request_and_run_are_joined_by_id_not_position(changed):
    log, plan, ledger = sample()
    if changed == 'other_session':
        log = log.replace('fixture-session-1', 'another-session-1')
    elif changed == 'turn':
        log = log.replace('yeu_cau=fixture-session-1', 'yeu_cau=fixture-session-2')
    elif changed == 'run':
        ledger['run_id'] = 'OTHER-RUN'
    elif changed == 'row_run':
        ledger['rows'][0]['run_id'] = 'OTHER-RUN'
    elif changed == 'no_ledger':
        ledger['rows'] = []
    else:
        ledger['rows'] *= 2
    with pytest.raises(x.Blocked):
        export(log, plan, ledger)


@pytest.mark.parametrize('changed', ['duplicate_start', 'duplicate_frame', 'duplicate_moc', 'new_session_same_turn',
                                     'no_start', 'frame_before_start', 'moc_before_frame', 'wrong_thread', 'sample'])
def test_moc_without_sid_never_zip_joined_when_ambiguous(changed):
    log, plan, ledger = sample()
    lines = log.splitlines(keepends=True)
    if changed.startswith('duplicate_'):
        index = {'duplicate_start': 0, 'duplicate_frame': 1, 'duplicate_moc': 2}[changed]
        log += lines[index]
    elif changed == 'new_session_same_turn':
        log += log.replace('fixture-session-1', 'restarted-session-1')
    elif changed == 'no_start':
        log = ''.join(lines[1:])
    elif changed == 'frame_before_start':
        log = ''.join([lines[1], lines[0], lines[2]])
    elif changed == 'moc_before_frame':
        log = ''.join([lines[0], lines[2], lines[1]])
    elif changed == 'wrong_thread':
        log = ''.join(lines[:2]) + lines[2].replace(f'  {PID}  {PID} ', f'  {PID}  6666 ')
    else:
        log = log.replace('mau=0', 'mau=1')
    with pytest.raises(x.Blocked):
        export(log, plan, ledger)


@pytest.mark.parametrize('change', [('am_dau_cb_ms=20150', 'am_dau_cb_ms=-'), ('moc ', 'ignored_moc ')])
def test_missing_callback_or_entire_moc_stays_null(change):
    log, plan, ledger = sample()
    bundle = export(log.replace(*change), plan, ledger)
    row = x.load(bundle['timing.json'])['records'][0]
    assert row['tts_on_start_ms'] is None and row['method'] is None
    assert row['clock_alignment_confirmed'] is False


@pytest.mark.parametrize('change', [('gap=0.00039931', 'gap=-'), ('seq=1', 'seq=-'),
                                  ('khung_sau_doi_anh_ms=57', 'khung_sau_doi_anh_ms=-1'),
                                  ('co_anh=true', 'co_anh=false'), ('hoa=0', 'hoa=1'),
                                  ('gap=0.00039931', 'gap=0.00009'), ('khop_anh=1.00000000', 'khop_anh=0.99989')])
def test_missing_or_insufficient_pixel_evidence_never_defaults_to_pass(change):
    log, plan, ledger = sample()
    bound = x.load(export(log.replace(*change), plan, ledger)['mapping.json'])['items'][0]
    assert a4.frame_gate(bound, bound['case_id'])['status'] == 'UNASSESSED'


@pytest.mark.parametrize('change', [('ca=A4-G01', 'ca=A4-G02'), ('gan_nhat=general-01', 'gan_nhat=general-01.png'),
                                  ('gap=0.00039931', 'gap=NaN'), ('hoa=0', 'hoa=true'),
                                  ('khop_anh=1.00000000', 'khop_anh=Infinity'),
                                  ('seq=1', 'seq=true'), ('chot_ms=20000', 'chot_ms=true'),
                                  ('gui_ms=20010', 'gui_ms=30000'), ('ket_ms=20160', 'ket_ms=19999'),
                                  ('seq=1', 'seq=1 seq=2'), ('ca=A4-G01', 'ca=A4-G01 text=' + TEXT)])
def test_invalid_fields_are_rejected_without_echoing_values(change):
    log, plan, ledger = sample()
    with pytest.raises(x.Blocked) as error:
        export(log.replace(*change), plan, ledger)
    assert TEXT not in str(error.value)


@pytest.mark.parametrize('field,value', [('marked_before_question', 1), ('setup_confirmed', 'true'),
                                       ('turn', True), ('text', TEXT), ('case_id', 'UNKNOWN')])
def test_plan_is_only_explicit_codes_and_boolean_manual_flags(field, value):
    log, plan, ledger = sample()
    plan['items'][0][field] = value
    with pytest.raises(x.Blocked):
        export(log, plan, ledger)


def test_duplicate_json_and_nonfinite_json_rejected():
    log, plan, ledger = sample()
    for raw in (b'{"schema_version":1,"schema_version":1}', b'{"schema_version":NaN}'):
        with pytest.raises(x.Blocked):
            x.export(log.encode(), raw, x.packed(ledger), PID)


def private(path, raw):
    path.write_bytes(raw); path.chmod(0o600)
    return path


def test_offline_cli_private_permissions_no_overwrite_or_raw_output(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(x, 'PROJECT', tmp_path)
    log, plan, ledger = sample()
    args = ['--log', str(private(tmp_path / 'in.log', log.encode())), '--pid', str(PID),
            '--plan', str(private(tmp_path / 'plan.json', x.packed(plan))),
            '--ledger', str(private(tmp_path / 'ledger.json', x.packed(ledger))), '--out-dir', str(tmp_path / 'out')]
    monkeypatch.setattr(x, 'collect', lambda *_: pytest.fail('offline không adb'))
    assert x.main(args) == 0
    assert json.loads(capsys.readouterr().out)['acceptance'] == 'UNASSESSED'
    assert stat.S_IMODE((tmp_path / 'out').stat().st_mode) == 0o700
    for f in (tmp_path / 'out').iterdir():
        assert stat.S_IMODE(f.stat().st_mode) == 0o600
    assert x.main(args) == 2
    (tmp_path / 'plan.json').chmod(0o644)
    assert x.main(args) == 2
    assert TEXT not in capsys.readouterr().out


@pytest.mark.parametrize('kind', ['symlink', 'hardlink', 'fifo', 'key_name', 'outside'])
def test_reject_unsafe_input_paths_before_read(tmp_path, monkeypatch, kind):
    project = tmp_path / 'project'; project.mkdir()
    monkeypatch.setattr(x, 'PROJECT', project)
    path = private(project / 'source.json', b'{}')
    if kind == 'symlink':
        alias = project / 'alias.json'; alias.symlink_to(path); path = alias
    elif kind == 'hardlink':
        os.link(path, project / 'alias.json')
    elif kind == 'fifo':
        path = project / 'pipe.json'; os.mkfifo(path, 0o600)
    elif kind == 'key_name':
        path = private(project / 'private.key', TEXT.encode())
    else:
        path = private(tmp_path / 'outside.json', b'{}')
    with pytest.raises((x.Blocked, OSError)):
        x.read_private(path)


ADB = '''#!/usr/bin/env python3
import os,sys,json
with open(os.environ['FAKE_ADB_ARGS'],'a') as f:f.write(json.dumps(sys.argv[1:])+'\\n')
if sys.argv[3:] == ['shell','pidof','vn.live.assistant']:
 print(os.environ.get('FAKE_PID','4312'))
elif sys.argv[3:4] == ['logcat']:
 print(open(os.environ['FAKE_LOG']).read(),end='')
else:sys.exit(9)
'''


def test_real_shell_with_fake_adb_only_pid_tag_and_explicit_serial():
    # Tiến trình con: fixture nằm trong dự án để kiểm đúng giới hạn PROJECT thật.
    with tempfile.TemporaryDirectory(prefix='a4-export-fake-', dir=ROOT / 'android/tools/tests') as folder:
        path = Path(folder)
        log, plan, ledger = sample()
        private(path / 'plan.json', x.packed(plan)); private(path / 'ledger.json', x.packed(ledger))
        private(path / 'input.log', log.encode())
        adb = path / 'adb'; adb.write_text(ADB); adb.chmod(0o700)
        env = {**os.environ, 'FAKE_ADB_ARGS': str(path / 'args.jsonl'), 'FAKE_LOG': str(path / 'input.log')}
        args = ['bash', str(ROOT / 'android/tools/a4-xuat-log.sh'), '--collect', '--serial', 'FAKE-A06',
                '--adb', str(adb), '--plan', str(path / 'plan.json'), '--ledger', str(path / 'ledger.json'),
                '--out-dir', str(path / 'out')]
        p = subprocess.run(args, env=env, capture_output=True, text=True, timeout=10)
        assert p.returncode == 0, p.stdout + p.stderr
        commands = [json.loads(s) for s in (path / 'args.jsonl').read_text().splitlines()]
        assert commands == [['-s', 'FAKE-A06', 'shell', 'pidof', 'vn.live.assistant'],
                            ['-s', 'FAKE-A06', 'logcat', '-d', '-v', 'threadtime', '--pid=4312', '-s', 'LA-A3:I', '*:S'],
                            ['-s', 'FAKE-A06', 'shell', 'pidof', 'vn.live.assistant']]
        assert set(f.name for f in (path / 'out').iterdir()) == {'mapping.json', 'timing.json', 'source.json'}
        assert TEXT not in p.stdout + p.stderr


def test_capture_rejects_restart_multiple_pid_and_adb_failure(monkeypatch):
    for answers in ((b'4312', b'', b'9999'), (b'4312 5555',), (b'',)):
        values = iter(answers)
        monkeypatch.setattr(x.subprocess, 'run', lambda *a, **k: subprocess.CompletedProcess(a, 0, next(values), b''))
        with pytest.raises(x.Blocked):
            x.collect('/fake/adb', 'FAKE-A06')
    monkeypatch.setattr(x.subprocess, 'run', lambda *a, **k: subprocess.CompletedProcess(a, 1, b'', TEXT.encode()))
    with pytest.raises(x.Blocked, match='adb_failed'):
        x.collect('/fake/adb', 'FAKE-A06')


def test_bad_plan_or_existing_output_does_not_collect(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(x, 'PROJECT', tmp_path)
    _, plan, ledger = sample()
    p = private(tmp_path / 'plan.json', x.packed(plan))
    l = private(tmp_path / 'ledger.json', x.packed(ledger))
    monkeypatch.setattr(x, 'collect', lambda *_: pytest.fail('preflight sai không được gọi adb'))
    args = ['--collect', '--serial', 'FAKE-A06', '--plan', str(p), '--ledger', str(l), '--out-dir', str(tmp_path / 'out')]
    (tmp_path / 'out').mkdir()
    assert x.main(args) == 2
    assert 'output_requires_new_directory' in capsys.readouterr().out
    plan['items'][0]['text'] = TEXT
    p.write_bytes(x.packed(plan))
    assert x.main(args) == 2
    assert TEXT not in capsys.readouterr().out


def test_wrong_log_format_truncation_and_output_links_are_blocked(tmp_path, monkeypatch):
    for raw in (b'moc luot=1\n', line('khung luot=1').encode()):
        with pytest.raises(x.Blocked):
            x.parse_log(raw, PID)
    monkeypatch.setattr(x, 'PROJECT', tmp_path)
    target = tmp_path / 'existing'; target.mkdir()
    link = tmp_path / 'alias'; link.symlink_to(target, target_is_directory=True)
    with pytest.raises(x.Blocked):
        x.validate_destination(link)


def test_confirmed_manual_flags_preserved_but_no_audio_or_clock_claim():
    log, plan, ledger = sample()
    plan['items'][0].update(marked_before_question=True, setup_confirmed=True)
    bundle = export(log, plan, ledger)
    row = x.load(bundle['mapping.json'])['items'][0]
    assert row['marked_before_question'] is True and row['setup_confirmed'] is True
    timing = x.load(bundle['timing.json'])['records'][0]
    assert timing['clock_alignment_confirmed'] is False and timing['method'] is None


def test_no_sid_or_turn_is_guessed_from_plan_case_order():
    log, plan, ledger = sample(2)
    plan['items'].reverse()
    rows = x.load(export(log, plan, ledger)['mapping.json'])['items']
    assert [(r['case_id'], r['session_id'], r['turn']) for r in rows] == [
        ('A4-G02', 'fixture-session', 2), ('A4-G01', 'fixture-session', 1)]
