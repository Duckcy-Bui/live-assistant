"""Nối VoiceSession → recorder /stt: CPU/model giả, không listener/GPU/âm owner."""
import asyncio
import json
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from server.voice.cap_audio import RecordingError
from server.voice.config import CableRecordingConfig, SttConfig, VoiceConfig
from server.voice.session import VoiceSession
from server.voice.stt import SttResult
from server.voice.tts import FakeTts
from server.voice.usb_stt import UsbStt, _Phien
from server.voice.vad import VadEvent

AUDIO = np.zeros(16000, np.float32)


async def rig(tmp_path, *, enabled=True, approved=True, test=True, case='W19'):
    cfg=VoiceConfig(cable_recording=CableRecordingConfig(enabled=enabled,owner_q6_approved=approved,
                    directory=str(tmp_path/'audio')))
    usb=UsbStt(cfg,token='x'*40,prompts={'code':'branch.', 'chung':'micro.'},default_profile='code')
    await usb.recorder.start()
    p=_Phien(usb,None);messages=[]
    async def gui(m):messages.append(m)
    async def noop(*a):pass
    p.gui=gui;p.record_test=test;p.case_id=case;p.profile='code'
    stt=SimpleNamespace(cfg=SttConfig(),close=lambda:None)
    s=VoiceSession(usb.cfg,p.emit,noop,noop,stt=stt,engine=FakeTts(),record_utterance=p.record_utterance)
    p.voice=s;s.utt_turn=1;s.utt_id=1;s.prompt='branch.'
    await p.emit({'type':'user.speech_start','turn':1})
    return usb,p,s,messages


@pytest.mark.parametrize('reason',[None,'hallucination'])
def test_final_and_rejected_wav_metadata_match_wire(tmp_path,reason):
    async def go():
        usb,p,s,messages=await rig(tmp_path)
        try:
            # Client đổi profile/case sau speech_start: metadata vẫn phải ghim câu cũ.
            p.case_id='W20';p.profile='chung'
            result=SttResult('OWNER_TEXT',1000,10,-.2,0,1,reason,reject_rule='echo' if reason else None)
            await s._final(VadEvent('speech_end',1000,1_000_000_000,audio=AUDIO),16000,by='key',result=result)
            stems=usb.recorder.store.records();assert len(stems)==1
            audio,meta=usb.recorder.store.load(stems[0])
            assert len(audio)==16000 and meta['case_id']=='W19' and meta['profile']=='code'
            assert meta['reason']==reason
            assert 'OWNER_TEXT' not in json.dumps(meta)
            assert messages[-1]['type']==('rejected' if reason else 'final')
            if reason:assert set(messages[-1])=={'type','turn','reason'}
        finally:
            await s.close();await usb.recorder.close()
    asyncio.run(go())


@pytest.mark.parametrize('kw',[{'enabled':False},{'approved':False},{'test':False},{'case':None},{'case':'../../W19'}])
def test_all_gates_skip_recording_but_final_still_emits(tmp_path,kw):
    async def go():
        usb,p,s,messages=await rig(tmp_path,**kw)
        try:
            await s._final(VadEvent('speech_end',1000,1_000_000_000,audio=AUDIO),16000,
                           result=SttResult('ok',1000,1,-.2,0,1))
            assert messages[-1]['type']=='final'
            assert not list((tmp_path/'audio').glob('*'))
        finally:await s.close();await usb.recorder.close()
    asyncio.run(go())


def test_storage_failure_does_not_change_rejected_wire_or_log_text(tmp_path,caplog):
    async def go():
        usb,p,s,messages=await rig(tmp_path)
        async def fail(*a,**kw):raise OSError('OWNER_PRIVATE_ERROR')
        usb.recorder.save=fail
        try:
            await s._final(VadEvent('speech_end',1000,1_000_000_000,audio=AUDIO),16000,
                           result=SttResult('OWNER_TEXT',1000,1,-1.3,0,1,'low_confidence',reject_rule='avg_logprob'))
            assert messages[-1]=={'type':'rejected','turn':1,'reason':'low_confidence'}
        finally:await s.close();await usb.recorder.close()
    asyncio.run(go())
    assert 'cap_recording_write_failed' in caplog.text
    assert 'OWNER_PRIVATE_ERROR' not in caplog.text and 'OWNER_TEXT' not in caplog.text


@pytest.mark.parametrize('requested,enabled,approved,expected',[
    (None,False,False,None),(True,False,False,False),(True,True,False,False),
    (True,True,True,True),(False,True,True,None),('true',True,True,None),
])
def test_ready_ack_only_for_boolean_opt_in(tmp_path,requested,enabled,approved,expected):
    from starlette.websockets import WebSocketState
    async def go():
        cfg=VoiceConfig(cable_recording=CableRecordingConfig(enabled=enabled,owner_q6_approved=approved,
                        directory=str(tmp_path/'private')))
        usb=UsbStt(cfg,token='x'*40,prompts={'chung':'micro.'},
                   stt_factory=lambda c:SimpleNamespace(cfg=c.stt,close=lambda:None))
        await usb.recorder.start()
        hello={'type':'hello','proto':1}
        if requested is not None:hello['record_test']=requested
        incoming=iter([{'text':json.dumps(hello)},{'text':json.dumps({'type':'bye'})}]);messages=[]
        class WS:
            application_state=WebSocketState.CONNECTED
            async def receive(self):return next(incoming)
            async def send_text(self,t):messages.append(json.loads(t))
            async def close(self,**kw):pass
        p=_Phien(usb,WS())
        try:
            await p._run()
            ready=messages[0]
            if expected is None:assert 'record_test' not in ready
            else:assert ready['record_test'] is expected
        finally:
            if p.voice:await p.voice.close()
            await usb.recorder.close()
    asyncio.run(go())


def test_cancelled_usb_start_drains_server_and_closes_recorder_under_repeated_cancel(monkeypatch):
    import uvicorn
    from server.voice import usb_stt as U
    async def go():
        entered=asyncio.Event();cleanup_started=asyncio.Event();release=asyncio.Event();calls=[];running=[]
        class Recorder:
            async def start(self):calls.append('start')
            async def close(self):calls.append('close')
        class Server:
            def __init__(self,c):self.started=False;self.should_exit=False
            async def serve(self):
                running.append(asyncio.current_task());entered.set()
                try:await asyncio.Future()
                finally:cleanup_started.set();await release.wait()
        monkeypatch.setattr(U,'ensure_token',lambda p:'fixture')
        monkeypatch.setattr(U,'load_prompts',lambda p:({},'chung'))
        monkeypatch.setattr(U,'CableRecorder',lambda cfg:Recorder())
        monkeypatch.setattr(uvicorn,'Server',Server)
        task=asyncio.create_task(U.start_usb_stt(VoiceConfig()))
        await entered.wait();task.cancel();await cleanup_started.wait()
        for _ in range(2):task.cancel();await asyncio.sleep(0)
        assert not task.done() and calls==['start']
        release.set()
        with pytest.raises(asyncio.CancelledError):await task
        assert calls==['start','close'] and running[0].done()
        assert not [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()]
    asyncio.run(go())


def test_usb_constructor_failure_after_recorder_start_always_closes(monkeypatch):
    import uvicorn
    from server.voice import usb_stt as U
    async def go():
        calls=[]
        class Recorder:
            async def start(self):calls.append('start')
            async def close(self):calls.append('close')
        class Server:
            def __init__(self,c):raise RuntimeError('fixture')
        monkeypatch.setattr(U,'ensure_token',lambda p:'fixture')
        monkeypatch.setattr(U,'load_prompts',lambda p:({},'chung'))
        monkeypatch.setattr(U,'CableRecorder',lambda cfg:Recorder())
        monkeypatch.setattr(uvicorn,'Server',Server)
        with pytest.raises(RuntimeError):await U.start_usb_stt(VoiceConfig())
        assert calls==['start','close']
    asyncio.run(go())
