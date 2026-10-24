"""So protocol profile với cf3e793 bằng WS/STT/voice giả; không socket/model/GPU."""
import ast,asyncio,json,subprocess
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from starlette.websockets import WebSocketState
from server.voice import usb_stt as U
from server.voice.config import VoiceConfig,SttConfig,CableRecordingConfig

PROMPTS={'chung':'fixture-common','code':'fixture-code','tai-lieu':'fixture-doc'}
def text(m):return {'type':'websocket.receive','text':json.dumps(m)}

async def scenario(klass,frames,*,record=False,directory=''):
    trail=[];voices=[];factories=[]
    class Voice:
        def __init__(self,cfg,emit,*a,stt,**kw):
            self.prompt=None;self.emit=emit;self.stt=stt;self.listening=True;self.closed=False
            trail.append(('voice',None));voices.append(self)
        def set_stt_prompt(self,p):self.prompt=p;trail.append(('prompt',p))
        def set_listening(self,on):self.listening=on
        async def feed_mic(self,b):
            assert self.prompt in PROMPTS.values();trail.append(('audio',self.prompt))
            await self.emit({'type':'user.speech_start','turn':1})
        async def commit(self,by):
            trail.append(('commit',self.prompt));await self.emit({'type':'user.utterance','turn':1,'text':'fixture','commit_by':by,'stt_ms':1})
        async def close(self):self.closed=True;trail.append(('close',None))
    class WS:
        application_state=WebSocketState.CONNECTED
        def __init__(self):self.messages=iter(frames);self.sent=[];self.closes=[]
        async def receive(self):return next(self.messages,{'type':'websocket.disconnect'})
        async def send_text(self,t):
            m=json.loads(t);self.sent.append(m);trail.append(('send',m['type']))
        async def close(self,code,reason=''):
            self.closes.append((code,reason));self.application_state=WebSocketState.DISCONNECTED
    def stt(c):factories.append(True);return SimpleNamespace(cfg=SttConfig())
    cfg=VoiceConfig(cable_recording=CableRecordingConfig(enabled=record,owner_q6_approved=record,directory=directory))
    owner=U.UsbStt(cfg,token='FIXTURE_ONLY_TOKEN_01234567890123456789',prompts=PROMPTS,default_profile='code',stt_factory=stt)
    ws=WS()
    with patch.object(U,'VoiceSession',Voice):
        if klass=='legacy':
            src=subprocess.check_output(['git','show','cf3e793d9e1d601cb650a0c51580766c896ecbd9:server/voice/usb_stt.py'],text=True)
            node=next(n for n in ast.parse(src).body if isinstance(n,ast.ClassDef) and n.name=='_Phien')
            namespace=dict(vars(U));namespace['VoiceSession']=Voice
            exec(compile(ast.Module(body=[node],type_ignores=[]),'_Phien_before_c642561','exec'),namespace)
            cls=namespace['_Phien']
        else:cls=U._Phien
        p=cls(owner,ws);await p.run()
    result={'wire':ws.sent,'closes':ws.closes,'trail':trail,'factory_calls':len(factories),
            'voices_closed':all(v.closed for v in voices),'selected_profile':p.profile if voices else 'UNUSED',
            'record_profiles':[x[1] for x in p.record_context.values()]}
    return result

@pytest.mark.parametrize('profile',[None,'chung','code','tai-lieu','unknown',True,[],{}])
def test_hello_missing_or_invalid_profile_matches_legacy_default(profile):
    h={'type':'hello','proto':1}
    if profile is not None:h['profile']=profile
    frames=[text(h),{'type':'websocket.receive','bytes':bytes(640)},text({'type':'commit'}),text({'type':'bye'})]
    a=asyncio.run(scenario('legacy',frames));b=asyncio.run(scenario('current',frames));assert a==b
    expected=profile if isinstance(profile,str) and profile in PROMPTS else 'code'
    assert b['selected_profile']==expected and b['voices_closed']
    trail=b['trail'];assert trail.index(('prompt',PROMPTS[expected]))<trail.index(('send','ready'))<trail.index(('audio',PROMPTS[expected]))

@pytest.mark.parametrize('first',[{'type':'websocket.receive','bytes':bytes(640)},text({'type':'profile','profile':'chung'}),text({'type':'listen','on':True})])
def test_audio_or_controls_before_hello_close_without_stt(first):
    a=asyncio.run(scenario('legacy',[first]));b=asyncio.run(scenario('current',[first]));assert a==b
    assert b['factory_calls']==0 and b['wire']==[] and b['closes']==[(U.CLOSE_BAD_FRAME,'hello')]

def test_profile_change_then_invalid_profile_returns_to_configured_default():
    frames=[text({'type':'hello','proto':1}),text({'type':'profile','profile':'tai-lieu'}),{'type':'websocket.receive','bytes':bytes(640)},
            text({'type':'profile','profile':'missing'}),{'type':'websocket.receive','bytes':bytes(640)},text({'type':'bye'})]
    a=asyncio.run(scenario('legacy',frames));b=asyncio.run(scenario('current',frames));assert a==b
    assert [v for k,v in b['trail'] if k=='audio']==[PROMPTS['tai-lieu'],PROMPTS['code']]

def test_record_context_captures_default_profile_before_first_speech(tmp_path):
    frames=[text({'type':'hello','proto':1,'record_test':True}),text({'type':'profile','case_id':'W19'}),
            {'type':'websocket.receive','bytes':bytes(640)},text({'type':'bye'})]
    a=asyncio.run(scenario('legacy',frames,record=True,directory=str(tmp_path/'private')))
    b=asyncio.run(scenario('current',frames,record=True,directory=str(tmp_path/'private')))
    assert a==b and b['record_profiles']==['code']
    assert not (tmp_path/'private').exists() # Fake/no recorder.start, không âm thật hoặc disk recording.
