"""T4.55: WS/AppSession thật, voice/brain giả; không STT/TTS/model/key/API."""
import asyncio
from array import array
import json

from bench import live_selftest as live
from server.app import protocol as P
from server.app.fakes import FakeBrain
from server.app.tests.conftest import run_server
from tests.test_live_selftest import seed_ledger


def test_all_limits_send_correct_setup_and_server_drops_old_frame(tmp_path, monkeypatch):
    observed=[]
    class Brain(FakeBrain):
        async def _reply(self, turn, text):
            frame=await self.ctx.request_frame('final',timeout=.3)
            observed.append({'session_id':self.ctx.id,'turn':turn,'has_frame':frame is not None,
                'controls':dict(self.ctx.controls),'sharing':dict(self.ctx.sharing or {}),
                'history_before':len(self.history),'frame_seq':frame.seq if frame else None})
            self.history += [{'turn':turn,'role':'user','text':'fixture'},
                             {'turn':turn,'role':'assistant','text':'Mô tả A.'}]
            await self.ctx.send({'type':'assistant_done','turn':turn,'text':'Mô tả A.',
                'model':'fake','with_frame':frame is not None,'interrupted':False,
                'sentences_total':0,'sentences_played':0,'timing':self.ctx.turn_timing(turn)})
    async def fast_mic(self):
        while True:
            chunk=bytes(self.queue[:live.CHUNK]);del self.queue[:live.CHUNK]
            await self.ws.send(P.encode_audio_in(self.audio_seq,chunk.ljust(live.CHUNK,b'\0'),P.now_ms()))
            self.audio_seq+=1
            await asyncio.sleep(.001)
    # PCM giả, không giả vờ đã chạy coral/STT thật hoặc đủ600s.
    pcm=array('h',[12000]*8000).tobytes()
    def audio(plan, source):
        cache={(cid,mode):(pcm,{'id':cid,'sha256':'offline-fixture'}) for cid,mode in plan}
        cache[('previous-image','key')]=(pcm,{'id':'previous-image','sha256':'offline-fixture'})
        return cache
    monkeypatch.setattr(live.Page,'mic',fast_mic)
    monkeypatch.setattr(live,'preload_audio',audio)
    ledger,out=tmp_path/'ledger',tmp_path/'out.json';seed_ledger(ledger,10)
    plan=[(f'L{i:02}','key') for i in range(1,11)]
    with run_server(brain_factory=lambda ctx,v:Brain(ctx,v)) as (port,app):
        monkeypatch.setattr(live,'PORT',port)
        asyncio.run(live.main(out,plan,ledger=ledger,suite='limits',audio_source='coral',jpeg_quality=90,
            shop_before={'at':'fake','vnd':0},shop_snapshotter=lambda:{'at':'fake','vnd':0}))
    report=json.loads(out.read_text());rows=report['results']
    assert len(rows)==10 and len(report['prelude_results'])==2
    assert report['shop_gets_after_cases']==12 and 'stopped' not in report
    assert len(report['session_ids'])==10 and len(report['connections'])==11
    assert [x['with_frame'] for x in rows]==[False]*3+[True]*7
    l1,l2,l3=rows[:3]
    assert l1['actual_setup']['sharing']['active'] is False
    assert l1['actual_setup']['frame_seq']==-1
    assert not any(e.get('type')=='FRAME_IN' for e in l1['setup_before_question']+l1['setup_events'])
    assert l2['actual_setup']['controls']['vision']=='paused'
    assert l2['actual_setup']['local_image']=='general-05.png'
    assert l2['actual_setup']['last_frame_image']=='general-01.png'
    assert not l2['actual_setup']['frame_available']
    frames=[e for e in l2['setup_before_question']+l2['setup_events'] if e.get('type')=='FRAME_IN']
    assert [e['image'] for e in frames]==['general-01.png'] # không có B trên wire
    assert l3['resumed'] is True and l3['no_new_frame_after_resume'] is True
    assert l3['actual_setup']['frame_seq']==-1 and l3['actual_setup']['sharing']['active'] is False
    prior=next(x for x in report['prelude_results'] if x['parent_case']=='L03')
    assert prior['session_id']==l3['session_id'] and prior['with_frame'] is True
    server_l3=next(x for x in observed if x['session_id']==l3['session_id'] and x['turn']==l3['turn'])
    assert server_l3['history_before']==2 and not server_l3['has_frame']
    for row in rows[3:]:
        assert row['actual_setup']['last_frame_image']==live.CASES[row['id']]['image']
        assert row['actual_setup']['sharing']['surface']=='window'
    assert not report.get('cleanup_error') and not report['connection_closed_early']


def test_all_limit_coral_and_prelude_audio_are_already_pinned():
    cache=live.preload_audio([(f'L{i:02}','key') for i in range(1,11)],'coral')
    assert len(cache)==11 and all(pcm for pcm,pin in cache.values())
    assert cache[('previous-image','key')][1]['id']=='previous-image'
