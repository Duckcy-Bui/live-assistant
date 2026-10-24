"""Hồi quy 4b0cd08, model giả CPU; Event xác minh waiter thật, không dùng sleep để sắp lịch."""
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
    monkeypatch.setattr(S,'_stt_khoa',S._KhoaChung(0))

async def event(e):
    assert await asyncio.to_thread(e.wait,2),'fixture event timeout'

def test_cancel_waiter_never_starts_model(monkeypatch):
    async def go():
        lock=LockSpy();lock.lock.acquire();monkeypatch.setattr(S._stt_khoa,'lock',lock)
        m=Model();stt=S.Stt(SttConfig(shared_lock=True,timeout_s=2),model=m)
        task=asyncio.create_task(stt.transcribe(AUDIO));held=True
        try:
            await event(lock.waiting);task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
            assert m.calls==0
            lock.release();held=False
            await asyncio.to_thread(stt.pool.shutdown,wait=True)
            assert m.calls==0,'canceled waiter must not start model'
            assert lock.lock.acquire(blocking=False)
            lock.release()
        finally:
            if held:lock.release()
            await asyncio.to_thread(stt.pool.shutdown,wait=True)
    asyncio.run(go())


def test_reload_waiter_moves_to_current_lock_without_overlap(monkeypatch):
    old=LockSpy();old.lock.acquire();monkeypatch.setattr(S._stt_khoa,'lock',old)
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
            fresh=LockSpy();monkeypatch.setattr(S._stt_khoa,'lock',fresh)
            current=pool.submit(c.transcribe_sync,AUDIO)
            assert entered.wait(2)
            fresh.waiting.clear()
            old.release();held=False
            assert fresh.waiting.wait(2),'waiter must migrate to current lock'
            assert model.maximum==1
            assert not both.is_set()
        finally:
            release.set()
            if held:old.release()
        waiting.result(2);current.result(2)
    assert model.maximum==1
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


def assert_same_stt_payload(row, previous, *, expected_rule):
    # W19 74de9c6 chỉ bổ sung trường này vào SttResult. Không lọc theo giao
    # hai tập khóa: mọi trường lạ hoặc thay đổi kết quả cũ vẫn phải thất bại.
    row = dict(row)
    if 'reject_rule' in row:
        assert row.pop('reject_rule') == expected_rule
    assert row == previous


@pytest.mark.parametrize('candidate_ref', [None, '74de9c6'])
def test_flag_off_matches_parent_request_and_results(candidate_ref):
    raw=subprocess.check_output(['git','show','b566ee2^:server/voice/stt.py'],text=True)
    old=types.ModuleType('server.voice._review_old_stt');old.__package__='server.voice'
    sys.modules[old.__name__]=old
    candidate = S
    try:
        if candidate_ref is not None:
            candidate = types.ModuleType('server.voice._review_w19_stt')
            candidate.__package__ = 'server.voice'
            sys.modules[candidate.__name__] = candidate
            code = subprocess.check_output(['git', 'show', candidate_ref + ':server/voice/stt.py'], text=True)
            exec(compile(code, '<pinned W19 stt.py>', 'exec'), candidate.__dict__)
        exec(compile(raw,'<pinned parent stt.py>','exec'),old.__dict__)
        for prompt,length in [(None,16000),('fixture',16000),(None,100)]:
            records=[]
            for cls in (old.Stt,candidate.Stt):
                class Capture:
                    def transcribe(self,*a,**kw):records.append(kw);return iter([SEG]),None
                stt=cls(SttConfig(shared_lock=False),model=Capture())
                try:
                    row=dataclasses.asdict(stt.transcribe_sync(AUDIO[:length],prompt))
                    row.pop('stt_ms')
                    assert row.pop('lock_wait_ms', 0) == 0
                finally:stt.close()
                if cls is old.Stt:previous=row
                else:assert_same_stt_payload(row,previous,expected_rule='min_audio' if length==100 else None)
            if records:assert records[0]==records[1]
    finally:
        sys.modules.pop(old.__name__,None)
        if candidate is not S:sys.modules.pop(candidate.__name__,None)


@pytest.mark.parametrize('mutation', ['old_value', 'extra_key', 'wrong_rule', 'missing_old_key'])
def test_equivalence_diagnostic_allowlist_still_rejects_changes(mutation):
    previous = {'text': 'Câu.', 'rejected': None, 'audio_ms': 1000}
    row = {**previous, 'reject_rule': None}
    if mutation == 'old_value':row['text'] = 'Khác.'
    elif mutation == 'extra_key':row['other_diagnostics'] = None
    elif mutation == 'wrong_rule':row['reject_rule'] = 'min_audio'
    else:row.pop('audio_ms')
    with pytest.raises(AssertionError):
        assert_same_stt_payload(row, previous, expected_rule=None)


@pytest.mark.parametrize('mode',['cancelled','timeout'])
def test_cancel_or_expired_deadline_releases_without_decode(mode):
    import time
    model=Model();stt=S.Stt(SttConfig(shared_lock=True),model=model)
    cancel=threading.Event()
    if mode=='cancelled':cancel.set()
    deadline=time.monotonic()+10 if mode=='cancelled' else time.monotonic()-1
    try:
        with pytest.raises(S.SttError) as err:
            stt.transcribe_sync(AUDIO,huy=cancel,han=deadline)
        assert err.value.kind==mode
        assert model.calls==0
        lock=S.khoa_stt_chung();assert lock.acquire(blocking=False);lock.release()
    finally:stt.close()
