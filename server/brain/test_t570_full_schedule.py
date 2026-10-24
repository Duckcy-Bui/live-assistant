"""69 lượt qua entrypoint/QA adapters thật, ASGI + SSE/TTS giả; không GPU/socket.

Chỉ thay mic/STT bằng ánh xạ PCM fixture -> câu hỏi đã ghim; giữ run_case,
setup frame/pause/resume, ACK, prelude, telemetry, tiền và finalizer thật.
"""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import httpx

from .async_provider import AsyncProvider
from . import t570_entrypoint as entry
from .t570_controller import HarnessController
from .t570_plan import build_plan
from . import test_t570_entrypoint as fixtures
ROOT=fixtures.ROOT


class IteratorSocket(fixtures.MemorySocket):
    def __aiter__(self): return self
    async def __anext__(self): return await self.recv()


class IteratorServer(fixtures.MemoryServer):
    def connect(self,url,*,origin,additional_headers,**kwargs):
        return IteratorSocket(self.gate,url,origin,additional_headers)


class FullScheduleTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixtures.EntryTests.asyncSetUp
    ports=fixtures.EntryTests.ports
    fake_readiness_wait=fixtures.EntryTests.fake_readiness_wait
    run_exp=fixtures.EntryTests.run_exp

    async def test_all_69_through_real_entrypoint_and_qa_case_adapters(self):
        plan,self.catalogs=build_plan(ROOT)
        self.plan=entry.execution_plan(plan,port=18770,settle_s=[0,30,120],
            pricing=self.pricing,pricing_raw=self.pricing_raw,config=self.cfg,
            output=Path(self.tmp.name)/'result.json',fence=Path(self.tmp.name)/'started.json')
        ports=self.ports();clients=[];posted=[];seeded=[];completed=[];cache_keys=[];settle=[]
        def server_factory(gate,port):
            self.calls.append('server_startup');self.server=IteratorServer(gate,port);return self.server
        ports.server_factory=server_factory
        def response(request):
            self.assertEqual(request.method,'POST')
            body=json.loads(request.content);posted.append(body)
            events=[{'type':'message_start','message':{'usage':{'input_tokens':100,'output_tokens':0}}},
                    {'type':'content_block_delta','delta':{'type':'text_delta','text':'Câu trả lời giả. '}},
                    {'type':'message_delta','usage':{'output_tokens':10}}, {'type':'message_stop'}]
            raw=''.join('data: '+json.dumps(e,ensure_ascii=False)+'\n\n' for e in events)
            return httpx.Response(200,headers={'content-type':'text/event-stream'},content=raw.encode())
        def provider():
            client=httpx.AsyncClient(transport=httpx.MockTransport(response));clients.append(client)
            return AsyncProvider(client=client,key_reader=lambda:'fixture-not-a-key',
                                 model_requests=self.cfg.brain['model_requests'])
        ports.provider_factory=provider
        original_api=entry.private_qa_api
        def fixture_api(*args,**kwargs):
            api=original_api(*args,**kwargs);lookup={};preload=api.preload_audio
            def preload_real(turns,source):
                cache=preload(turns,source);cache_keys.extend(sorted(cache))
                for (cid,mode),(pcm,pin) in cache.items():
                    case=api.CASES[cid] if cid!='previous-image' else api.previous_case(api.CASES['C05'])
                    lookup[hashlib.sha256(pcm).hexdigest()]=api.question_text(case,mode,'coral')
                return cache
            api.preload_audio=preload_real
            original_case=api.run_case
            async def record_case(*a,**kw):
                row=await original_case(*a,**kw)
                completed.append({'id':row['id'],'mode':row['mode'],'turn':row.get('turn')})
                return row
            api.run_case=record_case
            class FixturePage(api.Page):
                async def mic(page):
                    while True:
                        if page.queue:
                            pcm=bytes(page.queue);page.queue.clear()
                            question=lookup[hashlib.sha256(pcm).hexdigest()]
                            seeded.append(hashlib.sha256(pcm).hexdigest())
                            voice=next(v for b,v in self.exp.binding.sessions if b.ctx.id==page.session_id)
                            turn=voice.session.next_turn()
                            now=api.P.now_ms()
                            await voice._emit(dict(type='user.utterance',turn=turn,utt_id=turn,
                                text=question,profile_epoch=voice.session.epoch,
                                speech_end_ms=now,turn_final_ms=now,stt_done_ms=now))
                        await asyncio.sleep(.001)
            api.Page=FixturePage
            return api
        async def fake_settle(controller,offset):
            self.assertIsNotNone(controller.shutdown_mono)
            self.assertTrue(controller.task.done())
            self.assertIn('voice_close',self.calls)
            settle.append(offset)
        from server.voice.vad import StreamingVad
        try:
            with patch.object(entry,'private_qa_api',fixture_api), \
                 patch.object(HarnessController,'wait_until',fake_settle), \
                 patch('server.voice.session.StreamingVad',side_effect=lambda config,on_prob=None:
                     StreamingVad(config,on_prob=on_prob,model=False)):
                result=await asyncio.wait_for(self.run_exp(ports),180)
        finally:
            await asyncio.gather(*(c.aclose() for c in clients))
        evidence=Path(os.environ.get('T570_FULL69_EVIDENCE_DIR',self.tmp.name))
        evidence.mkdir(parents=True,exist_ok=True)
        report_path=evidence/'result.json'
        report_path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        summary={'mode':'CPU ASGI fake mic/SSE/TTS; NOT runtime or latency evidence',
                 'state':result.get('state'),'stop_reason':result.get('stop_reason'),
                 'error_type':result.get('error_type'),'completed':completed,'fake_post_count':len(posted),
                 'pcm_lookup_count':len(seeded),'cache_keys':cache_keys,'settle_offsets':settle,
                 'ready_checks':result.get('readiness_checks'),
                 'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 'financial_finalization':result.get('financial_finalization')}
        (evidence/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
        self.assertEqual(result['state'],'complete',summary)
        self.assertEqual(len(result['warmup_results']),1)
        self.assertEqual(len(result['prelude_results']),8)
        self.assertEqual(len(result['results']),60)
        self.assertEqual(len(completed),69)
        self.assertEqual(len(seeded),69)
        self.assertEqual(len(posted),69)
        self.assertEqual(settle,[0,30,120])
        self.assertEqual(result['financial_finalization']['state'],'SNAPSHOTS_COMPLETE')
        self.assertEqual(result['final_drain']['reserved_count'],0)
        self.assertTrue(all(r['status']=='DONE' for r in result['schedule']))

        self.assertEqual(result['financial_finalization']['unknown_count'],0)
        self.assertEqual(result['financial_finalization']['ledger_vnd'],
                         result['financial_finalization']['shop_delta_vnd'])
        self.assertTrue(all(x['ok'] for x in result['readiness_checks']))
        self.assertEqual(len(result['readiness_checks']),61)
        self.assertTrue(self.exp.controller.task.done())
        for row in result['results']:
            if row['case_id'] in ('L01','L02','L03'):
                self.assertIs(row['with_frame'],False)
            if row['case_id']=='L03':
                self.assertIs(row['resumed'],True)
                self.assertIs(row['no_new_frame_after_resume'],True)
        self.assertTrue(all(b['model']=='claude-haiku-5-5' and b['max_tokens']==240 for b in posted))
