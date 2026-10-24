"""Review pin 041e94b. ASGI/WS/STT giả, không socket/model/GPU/token thật."""
import asyncio
import json
from unittest.mock import patch

from starlette.datastructures import Headers
from starlette.websockets import WebSocketState
from server.voice import usb_stt as U
from server.voice.config import VoiceConfig

TOKEN='fixture-only-stt-token-012345678901234567890'

class FakeVoice:
    def __init__(self,*args,**kwargs):self.closed=False
    def set_stt_prompt(self,p):pass
    def set_listening(self,on):pass
    async def feed_mic(self,b):pass
    async def commit(self,by):pass
    async def close(self):self.closed=True

class Ws:
    def __init__(self,messages):
        self.messages=iter(messages);self.sent=[];self.closes=[]
        self.application_state=WebSocketState.CONNECTED
    async def receive(self):return next(self.messages,{'type':'websocket.disconnect'})
    async def send_text(self,text):self.sent.append(json.loads(text))
    async def close(self,code,reason=''):self.closes.append((code,reason));self.application_state=WebSocketState.DISCONNECTED


def owner():return U.UsbStt(VoiceConfig(),token=TOKEN,prompts={'chung':'fixture'},stt_factory=lambda _:object(),clock=lambda:1.0)
def text(m):return {'type':'websocket.receive','text':json.dumps(m,ensure_ascii=False)}

def test_header_rejection_and_constant_time_primitive():
    base=[(b'host',b'127.0.0.1:8771'),(b'x-la-stt-token',TOKEN.encode())]
    for field in [b'origin',b'sec-fetch-site']:
        assert U.check_handshake(Headers(raw=base+[(field,b'')]),TOKEN,8771)=='browser'
    for host in ['localhost:8771','127.0.0.1:8770','evil.test','127.0.0.1:8771.evil']:
        assert U.check_handshake(Headers({'host':host,U.TOKEN_HEADER:TOKEN}),TOKEN,8771)=='host'
    with patch.object(U.hmac,'compare_digest',return_value=False) as digest:
        assert U.check_handshake(Headers(raw=base),TOKEN,8771)=='bad_token'
        digest.assert_called_once_with(TOKEN.encode(),TOKEN.encode())


def test_only_stt_route_and_no_text_trace_config():
    o=U.UsbStt(VoiceConfig(log_text=True,vad_trace_path='should-not-be-opened'),token=TOKEN,prompts={})
    assert o.cfg.log_text is False and o.cfg.vad_trace_path is None
    assert [r.path for r in o.app().routes]==['/stt']
    async def request(path):
        sent=[]
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        async def send(m):sent.append(m)
        await o.app()({'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':'GET',
                       'scheme':'http','path':path,'raw_path':path.encode(),'root_path':'','query_string':b'',
                       'headers':[],'server':('127.0.0.1',8771),'client':('127.0.0.1',1234)},receive,send)
        return sent[0]['status']
    for path in ['/ws','/control','/stt','/']:
        assert asyncio.run(request(path))==404


def run_frames(frames):
    ws=Ws([text({'type':'hello','proto':1}),*frames,text({'type':'bye'})])
    with patch.object(U,'VoiceSession',FakeVoice):asyncio.run(U._Phien(owner(),ws).run())
    return ws


def test_utf8_4096_boundary_and_old_counterexample():
    prefix='{"type":"ping","extra":"'
    suffix='"}'
    base=prefix+'ặ'*1300
    frame=base+'a'*(4096-len((base+suffix).encode()))+suffix
    assert len(frame.encode())==4096
    assert U._json({'text':frame})['type']=='ping'
    assert run_frames([{'text':frame}]).closes==[(1000,'bye')]
    too_long=frame[:-2]+'a'+frame[-2:]
    assert len(too_long.encode())==4097
    assert U._json({'text':too_long}) is None
    assert run_frames([{'text':too_long}]).closes[0][0]==4400
    original=text({'type':'ping','extra':'ế'*2000})
    assert len(original['text'].encode())>4096
    assert run_frames([original]).closes[0][0]==4400


def test_binary_min_max_even_and_original_empty():
    for n in [0,2,638,639,641,7999,8001,8002]:
        assert run_frames([{'bytes':bytes(n)}]).closes[0][0]==4400,n
    for n in [640,642,7998,8000]:
        assert run_frames([{'bytes':bytes(n)}]).closes==[(1000,'bye')],n


def test_frame_count_exact_boundary_and_endpoint():
    p=U._Phien(owner(),Ws([]))
    assert all(not p.qua_nhanh(0) for _ in range(1000))
    assert p.qua_nhanh(0) is True
    assert len(p.am)==1001
    assert run_frames([{'bytes':bytes(640)}]*1000).closes==[(1000,'bye')]
    assert run_frames([{'bytes':bytes(640)}]*1001).closes[0][0]==4429


def test_running_sample_window_expiration_and_exact_rate():
    now=[0.0];o=owner();o.clock=lambda:now[0];p=U._Phien(o,Ws([]))
    assert all(not p.qua_nhanh(4000) for _ in range(80))
    assert p.mau_cua_so==320000
    assert p.qua_nhanh(320) is True
    now[0]=10.0
    assert p.qua_nhanh(320) is True
    now[0]=10.001
    assert p.qua_nhanh(320) is False
    assert p.mau_cua_so==640 and len(p.am)==2
    now[0]=21.0
    assert p.qua_nhanh(4000) is False
    assert p.mau_cua_so==4000 and len(p.am)==1


def test_proto_exact_integer():
    for proto in [True,False,1.0,'1',None,0,2]:
        ws=Ws([text({'type':'hello','proto':proto})])
        with patch.object(U,'VoiceSession',FakeVoice):asyncio.run(U._Phien(owner(),ws).run())
        assert ws.closes[0][0]==4400 and not ws.sent,repr(proto)
    assert run_frames([]).sent[0]['type']=='ready'
