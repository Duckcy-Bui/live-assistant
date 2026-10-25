"""T5.83 CPU: main/supervisor thật, backend/serve/process giả; không model/GPU/socket."""
import sys
from types import SimpleNamespace

import pytest

from server.voice import vieneu_worker as W
from server.voice.tts import vieneu_local as V


def install_fake_real_backend(monkeypatch, events, *, fail=False):
    made=[]
    class Backend:
        def __init__(self,device,voice):
            self.warmed=False;self.number=len(made)+1;made.append(self)
            events.append(('load',self.number,device,voice))
        def synth(self,text,voice,stop):
            assert text=='Xin chào.' and voice is None and not stop.is_set()
            events.append(('warmup_start',self.number))
            yield b'WARMUP_PCM_SENTINEL_NOT_FOR_USER'
            if fail:raise RuntimeError('fake_warmup_error')
            yield b'\x00\x00'
            self.warmed=True;events.append(('warmup_done',self.number))
    async def serving(backend,path,parent):
        assert backend.warmed
        events.append(('serve_ready_boundary',backend.number))
    monkeypatch.setattr(W,'RealBackend',Backend)
    monkeypatch.setattr(W,'serve',serving)
    monkeypatch.setattr(sys,'argv',['vieneu_worker.py','--socket','/FIXTURE/no_socket.sock','--voice','Ngọc Huyền'])
    return made


def test_startup_fully_discards_warmup_before_any_serve_ready_boundary(monkeypatch,capsys):
    events=[];made=install_fake_real_backend(monkeypatch,events)
    assert W.main()==0
    assert events==[('load',1,'cuda','Ngọc Huyền'),('warmup_start',1),
                    ('warmup_done',1),('serve_ready_boundary',1)]
    assert made[0].warmed and 'WARMUP_PCM_SENTINEL' not in capsys.readouterr().out


def test_actual_supervisor_restart_path_reenters_main_and_rewarms(monkeypatch):
    events=[];made=install_fake_real_backend(monkeypatch,events)
    sup=V.VieneuSupervisor(sys.executable,'/FIXTURE/no_socket.sock')
    notices=[]
    monkeypatch.setattr(V,'_notify',lambda code,info:notices.append(code))
    monkeypatch.setattr(V.time,'sleep',lambda seconds:None)
    class Proc:
        stdout=['{"ready": true}\n']
        def __init__(self,number):self.number=number;self.pid=900000+number
        def wait(self):
            assert sup.state=='ready' and sup._ready.is_set()
            events.append(('supervisor_ready',self.number))
            if self.number==2:sup._stop=True
            return 3
    def spawn():
        assert W.main()==0  # real worker entrypoint, fake backend/serve only
        return Proc(len(made))
    monkeypatch.setattr(sup,'_spawn',spawn)
    sup._run()  # synchronous fake loop, no thread/process/socket
    assert len(made)==2 and all(b.warmed for b in made) and sup.restarts==1
    for number in (1,2):
        assert events.index(('warmup_done',number)) < events.index(('serve_ready_boundary',number))
        assert events.index(('serve_ready_boundary',number)) < events.index(('supervisor_ready',number))
    assert notices==['tts_local_recovering','tts_local_ready']


def test_warmup_failure_never_enters_serve_or_emits_ready(monkeypatch,capsys):
    events=[];made=install_fake_real_backend(monkeypatch,events,fail=True)
    with pytest.raises(RuntimeError,match='fake_warmup_error'):W.main()
    assert len(made)==1 and not made[0].warmed
    assert not any(e[0]=='serve_ready_boundary' for e in events)
    output=capsys.readouterr()
    assert '"ready": true' not in output.out and 'WARMUP_PCM_SENTINEL' not in output.out+output.err


def test_supervisor_spawn_points_to_same_nonfake_entrypoint_every_generation(monkeypatch):
    calls=[]
    monkeypatch.setattr(V,'cleanup_stale',lambda path:[])
    monkeypatch.setattr(V,'_write_pidfile',lambda *a:None)
    def popen(argv,**kwargs):
        calls.append((argv,kwargs));return SimpleNamespace(pid=900001)
    monkeypatch.setattr(V.subprocess,'Popen',popen)
    sup=V.VieneuSupervisor(sys.executable,'/FIXTURE/no_socket.sock')
    sup._spawn();sup._spawn()
    assert len(calls)==2
    for argv,kwargs in calls:
        assert argv[1]==str(V.WORKER) and V.WORKER.resolve()==__import__('pathlib').Path(W.__file__).resolve()
        assert '--fake' not in argv and '--voice' in argv
        assert kwargs['env']['HF_HUB_OFFLINE']=='1'


def test_fake_worker_mode_does_not_pretend_to_test_real_warmup(monkeypatch):
    calls=[]
    backend=SimpleNamespace()
    monkeypatch.setattr(W,'FakeBackend',lambda:backend)
    def forbidden(*a):pytest.fail('fake worker không được nạp RealBackend')
    monkeypatch.setattr(W,'RealBackend',forbidden)
    async def serving(got,*a):assert got is backend;calls.append('serve_fake')
    monkeypatch.setattr(W,'serve',serving)
    monkeypatch.setattr(sys,'argv',['vieneu_worker.py','--socket','/FIXTURE/no_socket.sock','--fake'])
    assert W.main()==0 and calls==['serve_fake']
