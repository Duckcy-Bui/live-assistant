"""T5.93 Hub/AppSession/Brain/Voice thật; TTS giả, không socket/model/key/API."""
import asyncio
import json
import tempfile
import sqlite3
from dataclasses import fields
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from server.app.session import AppSession, TTS_PREVIEW_TEXT
from server.app.ws import Hub
from server.app.turn_log import TurnLog
from server.brain.config import load_config
from server.brain.ledger import BudgetLedger
from server.brain.runtime import RuntimeFactory
from server.voice.bridge import VoiceBridge
from server.voice.config import VoiceConfig, TtsConfig
from server.voice.vad import StreamingVad
from server.voice.tts import vieneu_local as vl

import server.app.session as app_session
ROOT=Path(app_session.__file__).resolve().parents[2]
class Provider:
    calls=0
    async def stream(self,*a,**k):
        Provider.calls += 1
        raise AssertionError('LLM forbidden')
        yield
    async def aclose(self): pass

async def run(tmp):
    cfg=load_config(ROOT/'config/config.toml')
    groups={}
    names={getattr(cfg.policy,f.name) for f in fields(cfg.policy) if f.name.endswith('_model')}
    for name in names:
        group=cfg.cost['model_groups'].get(name,cfg.cost['claude_group'])
        groups.setdefault(group,[]).append(dict(name=name,quotaType=0,input=1,completion=5,cacheRead=.1,cacheWrite=1.25))
    pricing=dict(pricing_version='fixture',groups=[dict(name=g,models=ms) for g,ms in groups.items()])
    ledger=BudgetLedger(tmp/'ledger.sqlite3',cap_vnd=100)
    factory=RuntimeFactory(cfg,pricing,ledger=ledger,provider_factory=Provider)
    synth_started,release=asyncio.Event(),asyncio.Event()
    texts=[]; sent=[]; audio=[]; ack_tasks=[]
    async def synth(self,text,meta=None):
        texts.append(text);synth_started.set()
        await release.wait()
        yield bytes(4800)
    def vf(hooks):
        return VoiceBridge(hooks,VoiceConfig(),stt=SimpleNamespace(),engine=vl.VieneuLocalTts(TtsConfig(voice='Mai Anh')))
    with patch.object(vl,'supervisor_for',return_value=SimpleNamespace(state='ready')), \
         patch.object(vl.VieneuLocalTts,'synth',synth), \
         patch('server.voice.session.StreamingVad',side_effect=lambda c,on_prob=None:StreamingVad(c,on_prob,model=False)), \
         patch('socket.socket',side_effect=AssertionError('socket forbidden')):
        s=AppSession('review-preview',vf,factory)
        s.turn_log=TurnLog(tmp/'turns')
        hub=object.__new__(Hub);hub.cfg=SimpleNamespace(notice_every_s=0);hub._notice_at={}
        async def send(m): await hub._on_text(s.conn,s,json.dumps(m))
        class Conn:
            def send_json(self,m):
                sent.append(m)
                if m['type']=='tts_end':
                    async def ack():
                        for state in ('start','end'):
                            await send(dict(type='tts_state',turn=m['turn'],seg=m['seg'],state=state,played_ms=100))
                    ack_tasks.append(asyncio.create_task(ack()))
            def send_tts(self,*args): audio.append(args)
        s.conn=Conn()
        try:
            for rid in (None,'','có dấu','x'*65,5,True,{}):
                await send(dict(type='tts_preview',request_id=rid,text='PRIVATE_SENTINEL'))
            assert len([m for m in sent if m.get('code')=='bad_packet'])==7
            assert not texts
            await send(dict(type='tts_preview',request_id='a'*64,voice=None,text='PRIVATE_SENTINEL'))
            await asyncio.wait_for(synth_started.wait(),1)
            assert texts==[TTS_PREVIEW_TEXT]
            turn=s.voice.session.stream.turn_id
            await send(dict(type='tts_preview',request_id='busy',voice=None))
            assert sent[-1]['code']=='busy'
            release.set()
            await asyncio.wait_for(s.voice.session.stream.done(),1)
            await asyncio.gather(*ack_tasks)
            voice=s.voice
            await s.detach(s.conn)
            await s.attach(Conn(),dict(session='active',controls=dict(vision='off',listen='on'),sharing=dict(active=False)))
            assert s.voice is voice
            await send(dict(type='tts_preview',request_id='reconnect',voice=None))
            assert sent[-1]['code']=='rate_limited'
            # Lượt thứ hai: chỉ giả lập mốc rate, không chờ 3 s; kiểm interrupt qua chính Hub.
            s.voice._preview_at -= 3
            release.clear(); synth_started.clear()
            await send(dict(type='tts_preview',request_id='interrupt-before-byte',voice=None))
            await asyncio.wait_for(synth_started.wait(),1)
            packets_before=len(audio)
            await send(dict(type='interrupt'))
            cancelled=await s.voice.session.stream.done()
            assert cancelled.reason=='user_stop' and not cancelled.completed
            assert len(audio)==packets_before
            history=next(x for x in s.brain.resume_messages() if x['type']=='history')
            assert not history['items']
            with sqlite3.connect(tmp/'ledger.sqlite3') as conn:
                assert conn.execute('SELECT COUNT(*) FROM requests').fetchone()[0] == 0
            assert not list((tmp/'turns').glob('turns-*.jsonl'))
            assert not [m for m in sent if m['type'] in ('assistant_done','cost','user_text')]
            assert 'PRIVATE_SENTINEL' not in json.dumps(sent)
            assert Provider.calls==0
            print(json.dumps(dict(invalid_ids=7,accepted=2,interrupt_before_byte='user_stop',voice=s.voice.session.stream.engines[0].current_voice,
                 fixed_text=True,audio_packets=len(audio),rate_after_reconnect='rate_limited',
                 history_items=0,ledger_requests=0,turn_log_files=0,provider_calls=0),ensure_ascii=False,indent=2))
        finally: await s.close()

async def main():
    with tempfile.TemporaryDirectory(dir='/home/duckcy/work/live-assistant/.review-t593-tmp') as tmp:
        await run(Path(tmp))
asyncio.run(main())
