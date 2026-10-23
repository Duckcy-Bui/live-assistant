"""M1 vòng đời preview: app/brain/voice thật, Event + synth giả, cấm socket."""
import asyncio
import json
import sqlite3
import tempfile
from dataclasses import fields
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import server.app.session as app_module
from server.app.session import AppSession
from server.brain.config import load_config
from server.brain.ledger import BudgetLedger
from server.brain.runtime import RuntimeFactory
from server.voice.bridge import VoiceBridge
from server.voice.config import VoiceConfig,TtsConfig
from server.voice.vad import StreamingVad
from server.voice.tts import vieneu_local as vl

ROOT=Path(app_module.__file__).resolve().parents[2]
class Provider:
    async def stream(self,*a,**k):
        raise AssertionError('LLM forbidden')
        yield
    async def aclose(self): pass

async def case(tmp,action,during):
    cfg=load_config(ROOT/'config/config.toml')
    names={getattr(cfg.policy,f.name) for f in fields(cfg.policy) if f.name.endswith('_model')}
    groups={}
    for name in names:
        group=cfg.cost['model_groups'].get(name,cfg.cost['claude_group'])
        groups.setdefault(group,[]).append(dict(name=name,quotaType=0,input=1,completion=5,cacheRead=.1,cacheWrite=1.25))
    ledger=BudgetLedger(tmp/'ledger.sqlite3',cap_vnd=100)
    bf=RuntimeFactory(cfg,dict(pricing_version='fake',groups=[dict(name=g,models=m) for g,m in groups.items()]),
                      ledger=ledger,provider_factory=Provider)
    started,first,tail,audio,closed=[asyncio.Event() for _ in range(5)]
    async def synth(self,text,meta=None):
        started.set()
        try:
            await first.wait()
            yield bytes(4800)
            await tail.wait()
            for _ in range(4): yield bytes(4800)
        finally: closed.set()
    def vf(hooks):
        return VoiceBridge(hooks,VoiceConfig(),stt=SimpleNamespace(),engine=vl.VieneuLocalTts(TtsConfig(voice='Mai Anh')))
    with patch.object(vl,'supervisor_for',return_value=SimpleNamespace(state='ready')), \
         patch.object(vl.VieneuLocalTts,'synth',synth), \
         patch('server.voice.session.StreamingVad',side_effect=lambda c,on_prob=None:StreamingVad(c,on_prob,model=False)), \
         patch('socket.socket',side_effect=AssertionError('socket forbidden')):
        s=AppSession('preview-lifecycle',vf,bf)
        packets=[];controls=[];acks=[]
        class Conn:
            def __init__(self,name): self.name=name
            def send_json(self,msg):
                controls.append((self.name,msg))
                if msg['type']=='tts_stop':
                    acks.append(asyncio.create_task(s.on_tts_state(dict(type='tts_state',turn=msg['turn'],
                        seg=0,state='stopped',played_ms=0))))
            def send_tts(self,turn,seg,rate,pcm):
                packets.append((self.name,turn,len(pcm)))
                audio.set()
        old=Conn('old');s.conn=old
        try:
            await s.on_tts_preview(dict(type='tts_preview',request_id='m1',voice=None))
            stream=s.voice.session.stream
            await asyncio.wait_for(started.wait(),1)
            if during:
                first.set()
                await asyncio.wait_for(audio.wait(),1)
            before=len(packets)
            if action=='stop':
                await s.stop_session('button')
                first.set();tail.set()
            else:
                await s.detach(old)
                # Cố ý thả byte ngay rồi attach trước khi đợi cancel hoàn tất.
                first.set();tail.set()
                await s.attach(Conn('resumed'),dict(session='active',controls=dict(vision='off',listen='on'),
                    sharing=dict(active=False)))
            result=await asyncio.wait_for(stream.done(),1)
            if acks: await asyncio.gather(*acks)
            assert len(packets)==before, (action,during,before,packets)
            assert not any(conn=='resumed' for conn,_,_ in packets)
            assert result.reason=='user_stop' and not result.completed
            assert closed.is_set()
            stops=[m for _,m in controls if m['type']=='tts_stop']
            assert all(m.get('preview') is True for m in stops)
            assert not any(m['type'] in ('cost','assistant_done','user_text') for _,m in controls)
            with sqlite3.connect(tmp/'ledger.sqlite3') as con:
                assert con.execute('SELECT COUNT(*) FROM requests').fetchone()[0]==0
            return dict(action=action,phase='playing' if during else 'before_byte',pcm_before=before,
                pcm_after=len(packets),pcm_resumed=0,reason=result.reason,synth_closed=closed.is_set(),
                stop_controls=len(stops),ledger_requests=0)
        finally: await s.close()

async def main():
    rows=[]
    for action in ('stop','detach_resume'):
        for during in (False,True):
            with tempfile.TemporaryDirectory(dir='/home/duckcy/work/live-assistant/.review-t593-tmp') as tmp:
                rows.append(await case(Path(tmp),action,during))
    print(json.dumps(rows,ensure_ascii=False,indent=2))
asyncio.run(main())
