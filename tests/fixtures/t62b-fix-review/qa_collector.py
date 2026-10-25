import importlib.util, json, os, subprocess, sys
from pathlib import Path
import pytest

SOURCE=Path('/tmp/laqa-t62b-fix-2566938/android/tools/cap_pin_nhiet.py')
spec=importlib.util.spec_from_file_location('qa_t62b',SOURCE)
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)

def test_fifo_run_file_must_reject_without_waiting_for_writer(tmp_path):
    out=tmp_path/'out';out.mkdir(mode=0o700);os.mkfifo(out/'run.json',mode=0o600)
    code='''import importlib.util,sys
s=importlib.util.spec_from_file_location('collector',sys.argv[1]);p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
try:p.mark(sys.argv[2],'active')
except (OSError,p.CollectorError):raise SystemExit(0)
raise SystemExit(9)
'''
    # subprocess.run timeout kills and waits ONLY our fixture child.
    r=subprocess.run([sys.executable,'-c',code,str(SOURCE),str(out)],capture_output=True,text=True,timeout=1)
    assert r.returncode==0

def test_only_two_services_and_no_retained_raw_or_serial(tmp_path,monkeypatch):
    seen=[]
    def run(argv,**kw):
        seen.append(argv)
        assert not kw.get('shell',False)
        raw='level: 70\nscale: 100\nstatus: 2\npresent: true\nAC powered: false\nUSB powered: true\nWireless powered: false\ntemperature: 310\nSERIAL_OWNER_SENTINEL'
        return subprocess.CompletedProcess(argv,0,raw if argv[-1]=='battery' else 'Thermal Status: 0\nSENSOR_OWNER_SENTINEL','')
    monkeypatch.setattr(P.subprocess,'run',run)
    class Clock:
        t=0
        def monotonic(self):return self.t
        def sleep(self,n):self.t+=n
    out=tmp_path/'run'
    result=P.collect('FAKE_ADB','SERIAL_OWNER_SENTINEL',out,duration=60,clock=Clock(),initial_state='idle')
    assert seen==[['FAKE_ADB','-s','SERIAL_OWNER_SENTINEL','shell','dumpsys',s] for s in ['battery','thermalservice']*2]
    assert result['battery_drop_pp'] is None and result['battery_drop_unavailable_reason']=='charging_or_powered'
    assert out.stat().st_mode&0o777==0o700
    for f in out.iterdir():
        assert f.stat().st_mode&0o777==0o600
        assert 'OWNER_SENTINEL' not in f.read_text()

def test_private_file_hardlink_and_symlink_unchanged(tmp_path):
    out=tmp_path/'run';out.mkdir(mode=0o700)
    target=tmp_path/'sentinel';target.write_text('fixture');target.chmod(0o600)
    fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
    try:
        (out/'s').symlink_to(target)
        os.link(target,out/'h')
        for name in ('s','h'):
            with pytest.raises((P.CollectorError,OSError)):P.private_file(fd,name)
        assert target.read_text()=='fixture' and target.stat().st_mode&0o777==0o600
    finally:os.close(fd)
