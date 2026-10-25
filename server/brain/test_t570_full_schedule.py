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
import pytest

from .async_provider import AsyncProvider
from . import t570_entrypoint as entry
from .t570_controller import HarnessController
from .t570_plan import build_plan
from . import test_t570_entrypoint as fixtures
ROOT=fixtures.ROOT


class IteratorSocket(fixtures.MemorySocket):
    def __aiter__(self): return self
    async def __anext__(self):
        # WebSocket thật không có idle timeout 3 s của fixture unit recv().
        # Adapter giữ deadline từng ca; run_schedule giữ timeout toàn bài.
        event=await self.outbox.get()
        if event['type']!='websocket.send':raise AssertionError(event)
        return event.get('text') if event.get('text') is not None else event.get('bytes')


class IteratorServer(fixtures.MemoryServer):
    def connect(self,url,*,origin,additional_headers,**kwargs):
        return IteratorSocket(self.gate,url,origin,additional_headers)


class IteratorSocketTests(unittest.IsolatedAsyncioTestCase):
    async def test_reader_waits_for_event_without_fixture_idle_timeout(self):
        socket=IteratorSocket(None,'fixture','fixture',{})
        def forbidden_idle_timeout(awaitable,timeout):
            awaitable.close()
            raise AssertionError('Iterator không được thêm idle timeout riêng')
        with patch.object(asyncio,'wait_for',side_effect=forbidden_idle_timeout):
            task=asyncio.create_task(anext(socket))
            await asyncio.sleep(0)
            pending=not task.done()
            await socket.outbox.put({'type':'websocket.send','text':'fixture'})
            result=await task
        self.assertTrue(pending)
        self.assertEqual(result,'fixture')

    async def test_reader_cancel_and_binary_are_preserved(self):
        socket=IteratorSocket(None,'fixture','fixture',{})
        task=asyncio.create_task(anext(socket))
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        await socket.outbox.put({'type':'websocket.send','bytes':b'fixture'})
        self.assertEqual(await anext(socket),b'fixture')
        await socket.outbox.put({'type':'websocket.close','code':1000})
        with self.assertRaises(AssertionError):await anext(socket)


@pytest.mark.l63_schedule
class FullScheduleTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixtures.EntryTests.asyncSetUp
    ports=fixtures.EntryTests.ports
    fake_readiness_wait=fixtures.EntryTests.fake_readiness_wait
    run_exp=fixtures.EntryTests.run_exp

    async def test_all_69_through_real_entrypoint_and_qa_case_adapters(self):
        await self.run_schedule()

    async def test_q7_four_payloads_through_real_entrypoint(self):
        await self.run_schedule('q7')

    async def test_q8_72_payloads_through_real_entrypoint(self):
        await self.run_schedule('q8')

    async def test_q11_50_payloads_through_real_entrypoint(self):
        await self.run_schedule('q11')

    async def run_schedule(self,study=None):
        from dataclasses import replace
        from types import SimpleNamespace
        plan,self.catalogs=build_plan(ROOT,study=study)
        self.plan=entry.execution_plan(plan,port=18770,settle_s=[0,30,120],
            pricing=self.pricing,pricing_raw=self.pricing_raw,config=self.cfg,
            output=Path(self.tmp.name)/'result.json',fence=Path(self.tmp.name)/'started.json')
        ports=self.ports();clients=[];posted=[];seeded=[];completed=[];cache_keys=[];settle=[];voice_configs=[]
        if study is not None:
            original_prepare=ports.prepare_voice
            async def prepare(*args):
                ready=await original_prepare(*args)
                from server.voice.bridge import VoiceBridge
                from server.voice.config import VoiceConfig,TtsConfig,VadConfig
                from server.voice.tts import FakeTts
                class FixtureVieNeu(FakeTts):name='vieneu_local'
                def condition_factory(hint):
                    def factory(hooks):
                        cfg=VoiceConfig(tts=TtsConfig(engine='fake',timeout_s=1),vad=VadConfig(stt_hint_ms=hint))
                        voice_configs.append(cfg)
                        voice=VoiceBridge(hooks,cfg,stt=SimpleNamespace(),engine=FixtureVieNeu(ms_per_char=1))
                        voice.capture_level=lambda:None
                        return voice
                    return factory
                ready.condition_factory=condition_factory
                return ready
            ports.prepare_voice=prepare
        def server_factory(gate,port):
            self.calls.append('server_startup');self.server=IteratorServer(gate,port);return self.server
        ports.server_factory=server_factory
        def response(request):
            self.assertEqual(request.method,'POST')
            body=json.loads(request.content);posted.append(body)
            events=[{'type':'message_start','message':{'usage':{'input_tokens':100,'output_tokens':0}}},
                    {'type':'content_block_delta','delta':{'type':'text_delta','text':'Câu trả lời giả. '}},
                    {'type':'message_delta',**({'delta':{'stop_reason':'end_turn'}} if study=='q11' else {}),
                     'usage':{'output_tokens':241 if study=='q11' and body['max_tokens']==320 else 10}}, {'type':'message_stop'}]
            raw=''.join('data: '+json.dumps(e,ensure_ascii=False)+'\n\n' for e in events)
            return httpx.Response(200,headers={'content-type':'text/event-stream'},content=raw.encode())
        def provider(**options):
            client=httpx.AsyncClient(transport=httpx.MockTransport(response));clients.append(client)
            return AsyncProvider(client=client,key_reader=lambda:'fixture-not-a-key',
                                 model_requests=self.cfg.brain['model_requests'],**options)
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
                                speech_end_ms=now,turn_final_ms=now,stt_done_ms=now,
                                **(dict(stt_source='hint',stt_hint_used=True,stt_wait_ms=0,
                                   stt_early_busy_at_commit=False,voice_after_pause_ms=0)
                                   if voice.session.cfg.vad.stt_hint_ms else {})))
                        # Census lô5: nhịp mic giả đọc queue, không phải guard completion.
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
        if 'T570_FULL69_EVIDENCE_DIR' in os.environ:evidence=evidence/(study or 'legacy69')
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
        expected={None:(1,8,60,69,61),'q7':(0,2,2,4,2),'q8':(3,9,60,72,63),'q11':(2,6,42,50,44)}[study]
        for observed,wanted in zip((len(result['warmup_results']),len(result['prelude_results']),
                len(result['results']),len(completed),len(result['readiness_checks'])),expected):
            self.assertEqual(observed,wanted)
        self.assertEqual(len(seeded),expected[3])
        self.assertEqual(len(posted),expected[3])
        self.assertEqual(settle,[0,30,120])
        self.assertEqual(result['financial_finalization']['state'],'SNAPSHOTS_COMPLETE')
        self.assertEqual(result['final_drain']['reserved_count'],0)
        self.assertTrue(all(r['status']=='DONE' for r in result['schedule']))

        self.assertEqual(result['financial_finalization']['unknown_count'],0)
        self.assertEqual(result['financial_finalization']['ledger_vnd'],
                         result['financial_finalization']['shop_delta_vnd'])
        self.assertTrue(all(x['ok'] for x in result['readiness_checks']))
        self.assertEqual(len(result['readiness_checks']),expected[4])
        self.assertTrue(self.exp.controller.task.done())
        for row in result['results']:
            if row['case_id'] in ('L01','L02','L03'):
                self.assertIs(row['with_frame'],False)
            if row['case_id']=='L03':
                self.assertIs(row['resumed'],True)
                self.assertIs(row['no_new_frame_after_resume'],True)
        self.assertTrue(all(b['model']=='claude-haiku-5-5' for b in posted))
        if study!='q11':self.assertTrue(all(b['max_tokens']==240 for b in posted))

        if study is not None:
            for body,payload in zip(posted,result['request_payloads']):
                marker=isinstance(body['system'],list)
                self.assertEqual(marker,payload['arm'] in ('BC','BCH','B2'))
                if marker:
                    self.assertEqual(sum('cache_control' in b for b in body['system']),1)
                    self.assertIn('Câu đầu nêu ngay đáp án' if payload['arm']=='B2' else 'Câu đầu chỉ một mệnh đề có ích',body['system'][0]['text'])
                    self.assertTrue(payload['cache_prefix_sha256'])
            l02=[r for r in result['results'] if r['case_id']=='L02']
            self.assertTrue(l02)
            for row in l02:
                self.assertFalse(row['with_frame'])
                setup=row['setup_before_question']
                ack=next(i for i,e in enumerate(setup) if e.get('direction')=='received' and e.get('message',{}).get('vision')=='paused')
                local=next(i for i,e in enumerate(setup) if e.get('action')=='change_window_while_paused')
                self.assertLess(ack,local)
                self.assertFalse(setup[local]['frame_sent'])
            if study=='q8':
                hint_rows=[r for r in result['results'] if r['arm']=='BCH']
                self.assertEqual(len(hint_rows),20)
                self.assertTrue(all(r['stt_metadata']['stt_hint_used'] is True and r['stt_metadata']['stt_source']=='hint' for r in hint_rows))
                self.assertEqual({v.vad.stt_hint_ms for v in voice_configs},{0,250})
                self.assertEqual(result['paired_latency']['expected_triples'],20)
                self.assertEqual(set(self.exp.budget.arms),{'B','BC','BCH'})

            if study=='q11':
                self.assertEqual(set(self.exp.budget.arms),{'BCH','B2'})
                self.assertEqual({v.vad.stt_hint_ms for v in voice_configs},{250})
                self.assertIn(('C04','key'),cache_keys)
                for body,payload in zip(posted,result['request_payloads']):
                    self.assertEqual(body['max_tokens'],320 if payload['arm']=='B2' else 240)
                    self.assertEqual(payload['max_tokens'],body['max_tokens'])
                for row in result['results']:
                    self.assertTrue(row['stt_metadata']['stt_hint_used'])
                analysis=result['paired_latency']
                self.assertEqual(analysis['common_Q8_20']['all']['expected'],20)
                self.assertEqual(analysis['extra_C04']['expected'],1)
                self.assertEqual(analysis['output_tokens']['counts']['B2']['common_Q8_20']['above_240'],20)
                self.assertEqual(analysis['output_tokens']['counts']['B2']['extra_C04']['above_240'],1)
                self.assertEqual(len(analysis['output_tokens']['attempts']),50)
                self.assertTrue(all(e['stop_reason']=='end_turn' for e in result['attempt_trace'] if e['type']=='attempt_end'))
