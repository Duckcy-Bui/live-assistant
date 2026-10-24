"""Probe ghim b566ee2, CPU/model giả. Không tự collect trong bộ main."""
import asyncio
import dataclasses
import subprocess
import sys
import threading
import types
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from server.voice import stt as S
from server.voice.config import SttConfig

AUDIO=np.zeros(16000,np.float32)
SEG=types.SimpleNamespace(text='Câu.',start=0.,end=1.,avg_logprob=-.2,no_speech_prob=0.,compression_ratio=1.)

class LockSpy:
    def __init__(self):self.lock=threading.Lock();self.waiting=threading.Event()
    def acquire(self,**kw):self.waiting.set();return self.lock.acquire(**kw)
    def release(self):self.lock.release()

class Model:
    def __init__(self):self.calls=0
    def transcribe(self,*a,**kw):self.calls+=1;return iter([SEG]),None

@pytest.fixture(autouse=True)
def reset(monkeypatch):
    monkeypatch.setattr(S,'_stt_lock',threading.Lock())

async def event(e):
    assert await asyncio.to_thread(e.wait,2),'fixture event timeout'

def test_counterexample_cancel_waiter_still_starts_model(monkeypatch):
    async def go():
        lock=LockSpy();lock.lock.acquire();monkeypatch.setattr(S,'_stt_lock',lock)
        m=Model();stt=S.Stt(SttConfig(shared_lock=True,timeout_s=2),model=m)
        task=asyncio.create_task(stt.transcribe(AUDIO));held=True
        try:
            await event(lock.waiting);task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
            assert m.calls==0
            lock.release();held=False
            await asyncio.to_thread(stt.pool.shutdown,wait=True)
            assert m.calls==1,'repro: canceled waiter still starts Whisper after cancel returned'
            assert lock.lock.acquire(blocking=False)
            lock.release()
        finally:
            if held:lock.release()
            await asyncio.to_thread(stt.pool.shutdown,wait=True)
    asyncio.run(go())


def test_counterexample_reload_old_waiter_overlaps_same_model(monkeypatch):
    old=LockSpy();old.lock.acquire();monkeypatch.setattr(S,'_stt_lock',old)
    entered=threading.Event();both=threading.Event();release=threading.Event()
    class SharedModel:
        def __init__(self):self.active=0;self.maximum=0;self.lock=threading.Lock()
        def transcribe(self,*a,**kw):
            def gen():
                with self.lock:
                    self.active+=1;self.maximum=max(self.maximum,self.active)
                    entered.set()
                    if self.active==2:both.set()
                try:
                    assert release.wait(2)
                    yield SEG
                finally:
                    with self.lock:self.active-=1
            return gen(),None
    model=SharedModel();cfg=SttConfig(shared_lock=True,timeout_s=2)
    a,b,c=[S.Stt(cfg,model=model) for _ in range(3)]
    monkeypatch.setattr(S,'get_model',lambda cfg:Model())
    with ThreadPoolExecutor(2) as pool:
        held=True
        try:
            waiting=pool.submit(b.transcribe_sync,AUDIO)
            assert old.waiting.wait(2)
            a.reload_sync() # model giả, không CUDA; đổi lock thật của production
            assert S.khoa_stt_chung() is not old
            current=pool.submit(c.transcribe_sync,AUDIO)
            assert entered.wait(2)
            old.release();held=False
            assert both.wait(2),'repro: waiter old-generation + fresh call share old model concurrently'
            assert model.maximum==2
        finally:
            release.set()
            if held:old.release()
        waiting.result(2);current.result(2)
    for stt in (a,b,c):stt.close()


@pytest.mark.parametrize('phase',['call','iterate','attribute'])
def test_model_exception_always_releases_lock(phase):
    class Bad:
        def transcribe(self,*a,**kw):
            if phase=='call':raise RuntimeError('fixture')
            def gen():
                if phase=='iterate':raise RuntimeError('fixture')
                yield object() # không đủ thuộc tính SegStat
            return gen(),None
    stt=S.Stt(SttConfig(shared_lock=True),model=Bad());lock=S.khoa_stt_chung()
    try:
        with pytest.raises((RuntimeError,AttributeError)):stt.transcribe_sync(AUDIO)
        assert lock.acquire(blocking=False);lock.release()
    finally:stt.close()


def test_flag_off_matches_parent_request_and_results():
    raw=subprocess.check_output(['git','show','b566ee2^:server/voice/stt.py'],text=True)
    old=types.ModuleType('server.voice._review_old_stt');old.__package__='server.voice'
    sys.modules[old.__name__]=old
    try:
        exec(compile(raw,'<pinned parent stt.py>','exec'),old.__dict__)
        for prompt,length in [(None,16000),('fixture',16000),(None,100)]:
            records=[]
            for cls in (old.Stt,S.Stt):
                class Capture:
                    def transcribe(self,*a,**kw):records.append(kw);return iter([SEG]),None
                stt=cls(SttConfig(shared_lock=False),model=Capture())
                try:
                    row=dataclasses.asdict(stt.transcribe_sync(AUDIO[:length],prompt))
                    row.pop('stt_ms');row.pop('lock_wait_ms',None)
                finally:stt.close()
                if cls is old.Stt:previous=row
                else:assert row==previous
            if records:assert records[0]==records[1]
    finally:sys.modules.pop(old.__name__,None)
