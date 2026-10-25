"""T6.2b offline: dumps giả/clock giả, không gọi adb thật, không dữ liệu máy thật."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'cap_pin_nhiet.py'
spec = importlib.util.spec_from_file_location('cap_pin_nhiet', SCRIPT)
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
SENTINEL = 'PRIVATE_SENTINEL_MUST_NOT_PERSIST'
BAT = '''Current Battery Service state:
  AC powered: false
  USB powered: false
  Wireless powered: false
  status: 3
  present: true
  level: 80
  scale: 100
  temperature: 321
  technology: PRIVATE_SENTINEL_MUST_NOT_PERSIST
'''
THERM = '''Thermal Status: 0
Cached temperatures:
Temperature{mValue=99.9, mType=0, mName=PRIVATE_SENTINEL_MUST_NOT_PERSIST, mStatus=6}
'''


class Clock:
    def __init__(self): self.now = 0
    def monotonic(self): return self.now
    def sleep(self, seconds): self.now += seconds


def getter(clock, *, charging=False, fail=None):
    calls = []
    def read(adb, serial, service, timeout):
        assert adb == 'FAKE' and serial == 'FAKE_SERIAL'
        calls.append(service)
        if service == fail: return None, service + '_timeout'
        bat = BAT.replace('level: 80', f'level: {80 - int(clock.now / 600)}')
        if charging: bat = bat.replace('USB powered: false','USB powered: true')
        return (bat if service == 'battery' else THERM), None
    return read, calls


def test_fields_units_and_thermal_status_are_whitelisted():
    assert P.battery(BAT) == {'battery_pct': 80.0, 'battery_temperature_c': 32.1,
                              'charging_or_powered': False, 'battery_status': 3,
                              'battery_updates_stopped': False}
    assert P.thermal(THERM) == 0  # Không dùng sensor99.9/status6 làm mức hệ thống.
    assert SENTINEL not in json.dumps(P.battery(BAT))


@pytest.mark.parametrize('text', ['', 'permission denied', BAT.replace('temperature: 321',''),
                                 BAT + 'temperature: 350\n', BAT.replace('temperature: 321','temperature: bad')])
def test_missing_or_ambiguous_temperature_stays_null(text):
    assert P.battery(text)['battery_temperature_c'] is None


@pytest.mark.parametrize('text', ['', 'Thermal Status: 7', 'Thermal Status: -1',
                                 'Thermal Status: 0\nThermal Status: 1', THERM.replace('Thermal Status: 0','')])
def test_missing_or_invalid_global_thermal_stays_null(text):
    assert P.thermal(text) is None


def test_unknown_power_and_invalid_level_never_become_zero():
    assert P.battery(BAT.replace('USB powered: false',''))['charging_or_powered'] is None
    assert P.battery(BAT + 'Dock powered: invalid\n')['charging_or_powered'] is None
    for text in (BAT.replace('scale: 100','scale: 0'), BAT.replace('level: 80','level: 101'),
                 BAT.replace('level: 80',''), BAT.replace('present: true','present: false')):
        assert P.battery(text)['battery_pct'] is None


def test_blank_field_never_borrows_numeric_value_from_next_line():
    assert P.battery('temperature:\n321\n')['battery_temperature_c'] is None
    assert P.thermal('Thermal Status:\n6\n') is None
    assert P.battery(BAT.replace('\n','\r\n'))['battery_temperature_c'] == 32.1


def test_30min_31samples_fake_clock_no_personal_values_and_private_output(tmp_path):
    clock = Clock(); read, calls = getter(clock)
    out = tmp_path / 'run'
    r = P.collect('FAKE','FAKE_SERIAL',out,clock=clock,getter=read)
    assert r['complete_duration'] and r['observed_span_s'] == 1800
    assert r['observed_samples'] == 31 and calls == ['battery','thermalservice'] * 31
    assert r['battery_drop_pp'] is None and r['battery_temperature_max_c'] == 32.1
    assert r['battery_drop_unavailable_reason'] == 'drain_measurement_deferred'
    assert r['thermal_status_max'] == 0 and r['samples_with_issues'] == 0
    assert r['measurements_complete'] is True
    assert r['active_minutes'] is None and r['idle_minutes'] is None and r['unknown_minutes'] == 30
    assert r['workload_timing_complete'] is False
    assert stat.S_IMODE(out.stat().st_mode) == 0o700
    for f in out.iterdir():
        assert stat.S_IMODE(f.stat().st_mode) == 0o600
        assert SENTINEL not in f.read_text() and 'FAKE_SERIAL' not in f.read_text()
    rows = [json.loads(s) for s in (out/'samples.jsonl').read_text().splitlines()]
    assert [r['scheduled_s'] for r in rows] == list(range(0,1801,60))


def test_usb_charging_cannot_be_reported_as_battery_drain(tmp_path):
    clock = Clock(); read, calls = getter(clock,charging=True)
    r = P.collect('FAKE','FAKE_SERIAL',tmp_path/'run',clock=clock,getter=read)
    assert r['complete_duration'] and r['battery_drop_pp'] is None
    assert r['battery_drop_unavailable_reason'] == 'charging_or_powered'


def test_explicit_initial_idle_covers_setup_before_first_block(tmp_path):
    clock=Clock();read,_=getter(clock)
    r=P.collect('FAKE','FAKE_SERIAL',tmp_path/'run',clock=clock,getter=read,initial_state='idle')
    assert r['active_minutes']==0 and r['idle_minutes']==30 and r['unknown_minutes']==0
    assert r['workload_timing_complete'] is True


@pytest.mark.parametrize('failed_service', ['battery','thermalservice'])
def test_device_timeout_keeps_unknown_and_never_zero(tmp_path,failed_service):
    clock = Clock(); read, _ = getter(clock,fail=failed_service)
    out = tmp_path/'run'
    r = P.collect('FAKE','FAKE_SERIAL',out,duration=60,clock=clock,getter=read)
    rows = [json.loads(s) for s in (out/'samples.jsonl').read_text().splitlines()]
    assert r['samples_with_issues'] == 2
    assert r['measurements_complete'] is False
    key = 'battery_temperature_c' if failed_service == 'battery' else 'thermal_status'
    assert all(row[key] is None for row in rows)
    if failed_service == 'battery': assert r['battery_drop_pp'] is None


def test_interrupt_leaves_valid_partial_report_without_drain(tmp_path):
    clock = Clock()
    def read(adb,serial,service,timeout):
        if clock.now >= 60: raise KeyboardInterrupt
        return (BAT if service == 'battery' else THERM),None
    out = tmp_path/'run'
    r = P.collect('FAKE','FAKE_SERIAL',out,clock=clock,getter=read)
    assert r['interrupted'] and not r['complete_duration'] and r['observed_samples'] == 1
    assert r['battery_drop_pp'] is None and (out/'summary.json').exists()


def test_simulated_battery_updates_stopped_never_becomes_measurement(tmp_path):
    clock = Clock()
    def read(adb,serial,service,timeout):
        return (BAT + '(UPDATES STOPPED -- use reset to restart)\n' if service=='battery' else THERM),None
    out=tmp_path/'run'
    r=P.collect('FAKE','FAKE_SERIAL',out,duration=60,clock=clock,getter=read)
    assert not r['measurements_complete'] and r['battery_drop_pp'] is None
    assert r['battery_temperature_max_c'] is None


@pytest.mark.parametrize('repeat_optional', [False,True])
def test_manual_active_idle_blocks_no_activity_or_mic_query(tmp_path,repeat_optional):
    clock=Clock();out=tmp_path/'run';calls=[]
    marks={0:'active',300:'idle'}
    if repeat_optional: marks.update({600:'active',900:'idle',1200:'active',1500:'idle'})
    def read(adb,serial,service,timeout):
        calls.append(service)
        if service=='battery' and clock.now in marks:
            P.mark(out,marks[clock.now],clock=clock)
        return (BAT if service=='battery' else THERM),None
    r=P.collect('FAKE','FAKE_SERIAL',out,clock=clock,getter=read)
    assert r['active_minutes'] == (15 if repeat_optional else 5)
    assert r['idle_minutes'] == (15 if repeat_optional else 25)
    assert r['unknown_minutes'] == 0 and r['workload_timing_complete']
    assert r['workload_label'] == 'mixed, không liên tục'
    assert set(calls)=={'battery','thermalservice'}


def test_mark_cli_is_local_only_and_refuses_finished_run(tmp_path,monkeypatch,capsys):
    out=tmp_path/'run';fd=P.new_directory(out)
    try:
        P.write_new(fd,'run.json',{'origin_monotonic_s':P.time.monotonic(),'duration_requested_s':1800})
        with P.write_new(fd,'activity.jsonl',None): pass
    finally: P.os.close(fd)
    def forbidden(*a,**kw): pytest.fail('Mark không được gọi adb')
    monkeypatch.setattr(P.subprocess,'run',forbidden)
    assert P.main(['--mark','active','--out',str(out)]) == 0
    assert json.loads(capsys.readouterr().out)['adb_called'] is False
    (out/'summary.json').write_text('{}');(out/'summary.json').chmod(0o600)
    assert P.main(['--mark','idle','--out',str(out)]) == 2


def test_unknown_or_negative_manual_marker_rejected(tmp_path):
    out=tmp_path/'run';fd=P.new_directory(out)
    try:
        P.write_new(fd,'activity.jsonl',None).close()
        (out/'activity.jsonl').write_text('{"elapsed_s":-0.5,"state":"active"}\n')
        with pytest.raises(P.CollectorError): P.marker_rows(fd)
    finally: P.os.close(fd)


def test_slow_queries_skip_lost_slots_without_burst_reads(tmp_path):
    clock = Clock(); calls=[]
    def read(adb,serial,service,timeout):
        calls.append(service); clock.now += 70
        return (BAT if service == 'battery' else THERM),None
    out=tmp_path/'run'
    r=P.collect('FAKE','FAKE_SERIAL',out,duration=180,interval=60,clock=clock,getter=read)
    assert len(calls) < r['scheduled_samples'] * 2
    assert r['battery_drop_pp'] is None
    assert any(json.loads(s)['skipped'] for s in (out/'samples.jsonl').read_text().splitlines())


@pytest.mark.parametrize('unsafe', ['existing','symlink','parent_symlink'])
def test_existing_or_symlink_output_rejected_before_device(tmp_path,unsafe):
    parent=tmp_path/'parent';parent.mkdir()
    out=parent/'run'
    if unsafe=='existing': out.mkdir()
    if unsafe=='symlink': out.symlink_to(tmp_path/'missing')
    if unsafe=='parent_symlink':
        link=tmp_path/'link';link.symlink_to(parent,target_is_directory=True);out=link/'run'
    def forbidden(*a): pytest.fail('Không được gọi máy')
    with pytest.raises((OSError,P.CollectorError)):
        P.collect('FAKE','FAKE_SERIAL',out,getter=forbidden)


@pytest.mark.parametrize('params', [{'duration':-1},{'interval':0},{'timeout':float('nan')},
                                  {'timeout':0},{'duration':True}])
def test_invalid_parameters_reject_before_device(tmp_path,params):
    def forbidden(*a): pytest.fail('Không được gọi máy')
    with pytest.raises(P.CollectorError):
        P.collect('FAKE','FAKE_SERIAL',tmp_path/'run',getter=forbidden,**params)
    assert not (tmp_path/'run').exists()


def test_query_has_exact_two_allowed_commands_and_never_shell(monkeypatch):
    calls=[]
    def fake(args,**kw):
        calls.append(args);assert 'shell' not in kw
        return subprocess.CompletedProcess(args,0,BAT,SENTINEL)
    monkeypatch.setattr(P.subprocess,'run',fake)
    for service in ('battery','thermalservice'):
        P.query('FAKE','FAKE_SERIAL',service,5)
    assert calls==[['FAKE','-s','FAKE_SERIAL','shell','dumpsys',s] for s in ('battery','thermalservice')]
    with pytest.raises(P.CollectorError): P.query('FAKE','FAKE_SERIAL','meminfo',5)
    assert len(calls)==2


def test_default_plan_never_executes_adb(monkeypatch,capsys):
    def forbidden(*a,**kw): pytest.fail('Plan không được gọi adb')
    monkeypatch.setattr(P.subprocess,'run',forbidden)
    assert P.main([])==0
    r=json.loads(capsys.readouterr().out)
    assert r['mode']=='PLAN_ONLY' and not r['adb_called'] and r['default_samples']==31


def test_cli_fake_adb_end_to_end_no_real_device(tmp_path):
    fake=tmp_path/'fake-adb';trace=tmp_path/'trace.jsonl'
    fake.write_text('#!'+sys.executable+'\nimport sys,json\n'
                    f'with open({str(trace)!r},"a") as f:f.write(json.dumps(sys.argv[1:])+"\\n")\n'
                    f'print({BAT!r} if sys.argv[-1]=="battery" else {THERM!r})\n')
    fake.chmod(0o700)
    out=tmp_path/'run'
    r=subprocess.run([sys.executable,str(SCRIPT),'--collect','--serial','FAKE_SERIAL','--adb',str(fake),
                      '--out',str(out),'--duration-s','0'],capture_output=True,text=True,timeout=5)
    assert r.returncode==2  # một mẫu không phải30phút
    assert SENTINEL not in r.stdout+r.stderr and 'FAKE_SERIAL' not in r.stdout+r.stderr
    assert json.loads(r.stdout)['battery_drop_pp'] is None
    assert [json.loads(s) for s in trace.read_text().splitlines()]==[
        ['-s','FAKE_SERIAL','shell','dumpsys','battery'],['-s','FAKE_SERIAL','shell','dumpsys','thermalservice']]


@pytest.mark.parametrize('filename', ['run.json','activity.jsonl'])
@pytest.mark.parametrize('kind', ['fifo','symlink'])
def test_mark_rejects_fifo_and_symlink_without_wait_or_target_write(tmp_path,filename,kind):
    out=tmp_path/'run';out.mkdir(mode=0o700)
    (out/'run.json').write_text(json.dumps({'origin_monotonic_s':P.time.monotonic(),'duration_requested_s':1800}))
    (out/'run.json').chmod(0o600)
    (out/'activity.jsonl').write_text('');(out/'activity.jsonl').chmod(0o600)
    victim=out/filename;victim.unlink()
    target=tmp_path/'sentinel';target.write_text(SENTINEL);target.chmod(0o600)
    if kind=='fifo': os.mkfifo(victim,0o600)
    else: victim.symlink_to(target)
    # Timeout kills/waits only this fixture child on a regression; no adb is ever invoked.
    r=subprocess.run([sys.executable,str(SCRIPT),'--mark','active','--out',str(out)],
                     capture_output=True,text=True,timeout=1)
    assert r.returncode==2 and json.loads(r.stdout)=={'error':'collection_or_output_failed'}
    assert target.read_text()==SENTINEL and SENTINEL not in r.stdout+r.stderr


def test_private_file_closes_fd_on_fstat_failure(tmp_path,monkeypatch):
    out=tmp_path/'run';out.mkdir(mode=0o700)
    (out/'run.json').write_text('{}');(out/'run.json').chmod(0o600)
    directory_fd=P.existing_directory(out);real_open=os.open;opened=[]
    def opening(*a,**k):
        fd=real_open(*a,**k);opened.append(fd);return fd
    def failed(*a): raise OSError('fake_fstat_failure')
    try:
        with monkeypatch.context() as patch:
            patch.setattr(P.os,'open',opening);patch.setattr(P.os,'fstat',failed)
            with pytest.raises(OSError):P.private_file(directory_fd,'run.json')
        assert len(opened)==1
        with pytest.raises(OSError):os.fstat(opened[0])
    finally:
        os.close(directory_fd)
        for fd in opened:
            try:os.close(fd)
            except OSError:pass


def test_nonblocking_regular_read_append_semantics_unchanged(tmp_path):
    out=tmp_path/'run';out.mkdir(mode=0o700)
    file=out/'activity.jsonl';file.write_text('abc');file.chmod(0o600)
    directory_fd=P.existing_directory(out)
    try:
        fd=P.private_file(directory_fd,'activity.jsonl')
        try:assert os.read(fd,100)==b'abc'
        finally:os.close(fd)
        fd=P.private_file(directory_fd,'activity.jsonl',os.O_WRONLY|os.O_APPEND)
        try:assert os.write(fd,b'd')==1
        finally:os.close(fd)
        assert file.read_text()=='abcd' and stat.S_IMODE(file.stat().st_mode)==0o600
    finally:os.close(directory_fd)
