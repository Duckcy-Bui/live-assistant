"""Entrypoint WS thật qua ASGI trong RAM; không TCP/GPU/API/key thật."""
import asyncio
from copy import deepcopy
from dataclasses import replace, fields
from decimal import Decimal
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx

from .config import load_config
from .ledger import BudgetLedger
from .t570_entrypoint import EntryPorts, WSExperiment, execution_plan, ledger_admission, SHARED_SLOT, QACaseDriver
from .t570_plan import build_plan, digest, canonical
from .t570_startup import VoiceReady, prepare_real_voice, tts_privacy_fields, VoiceStartupError, close_owned_supervisors
from .test_runtime import FakeProvider
from .test_session import FIXTURE_TIMEOUT_S

ROOT=Path(__file__).resolve().parents[2]


def healthy():
    return dict(ready=True, status='ready', models={m:'loaded' for m in ('whisper','silero','vieneu')},
                warmup={'whisper_text_ok':True}, vieneu={'state':'ready','pid':123},
                gpu={'free_mib':500}, problems=[])


class MemorySocket:
    def __init__(self, gate, url, origin, headers):
        self.gate,self.url,self.origin,self.headers=gate,url,origin,headers
        self.inbox,self.outbox=asyncio.Queue(),asyncio.Queue()

    async def __aenter__(self):
        scope={'type':'websocket','asgi':{'version':'3.0'},'scheme':'ws',
            'path':'/ws','raw_path':b'/ws','query_string':b'',
            'headers':[(b'origin',self.origin.encode()),
                *[(k.lower().encode(),v.encode()) for k,v in self.headers.items()]],
            'server':('127.0.0.1',18770),'client':('127.0.0.1',23456), 'subprotocols':[]}
        await self.inbox.put({'type':'websocket.connect'})
        self.task=asyncio.create_task(self.gate(scope,self.inbox.get,self.outbox.put))
        accepted=await asyncio.wait_for(self.outbox.get(),FIXTURE_TIMEOUT_S)
        if accepted['type']!='websocket.accept':raise AssertionError(accepted)
        return self

    async def send(self, data):
        await self.inbox.put({'type':'websocket.receive',
            'text':data if isinstance(data,str) else None,
            'bytes':data if isinstance(data,bytes) else None})

    async def recv(self):
        event=await asyncio.wait_for(self.outbox.get(),FIXTURE_TIMEOUT_S)
        if event['type']!='websocket.send':raise AssertionError(event)
        return event.get('text') if event.get('text') is not None else event.get('bytes')

    async def __aexit__(self,*args):
        await self.inbox.put({'type':'websocket.disconnect','code':1000})
        await asyncio.wait_for(self.task,FIXTURE_TIMEOUT_S)


class MemoryServer:
    def __init__(self,gate,port):
        self.gate,self.port=gate,port
        self.started=False;self.exit=asyncio.Event()
    @property
    def should_exit(self):return self.exit.is_set()
    @should_exit.setter
    def should_exit(self,value):
        if value:self.exit.set()
    async def serve(self):
        async with self.gate.app.router.lifespan_context(self.gate.app):
            self.started=True
            await self.exit.wait()
    def connect(self,url,*,origin,additional_headers,**kwargs):
        return MemorySocket(self.gate,url,origin,additional_headers)


class StartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_startup_wiring_uses_same_reader_without_reading_it(self):
        cfg=load_config(ROOT/'config/config.toml')
        calls=[];reader=lambda: (_ for _ in ()).throw(AssertionError('key must remain unread'))
        def preload(config):calls.append(('preload',config))
        def factory(config,**kw):calls.append(('factory',kw));return lambda hooks:None
        sup=SimpleNamespace(proc=None,stop=lambda:calls.append(('stop',None)))
        with tempfile.TemporaryDirectory(dir=ROOT) as td, \
             patch('server.voice.health._state',{'status':'cold'}), \
             patch('server.voice.bridge.preload',preload), \
             patch('server.voice.bridge.voice_health',healthy), \
             patch('server.voice.bridge.make_voice_factory',factory), \
             patch('server.voice.tts.vieneu_local.supervisor_for',return_value=sup), \
             patch('server.voice.tts.make_engine') as make_engine, \
             patch('socket.socket',side_effect=AssertionError('network forbidden')):
            voice=await prepare_real_voice(cfg,reader,Path(td))
            self.assertTrue(voice.readiness['ok'])
            kwargs=next(row[1] for row in calls if row[0]=='factory')
            self.assertFalse(kwargs['load_models'])
            kwargs['engine']()
            self.assertIs(make_engine.call_args.kwargs['key_provider'],reader)
            self.assertTrue(str(calls[0][1].tts.worker_socket).startswith(td))
            await voice.close()
            self.assertEqual([c[0] for c in calls],['preload','factory','stop'])

    async def test_preload_health_or_factory_exception_closes_owned_supervisor(self):
        cfg=load_config(ROOT/'config/config.toml')
        for failure in ('preload','health','factory'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory(dir=ROOT) as td:
                calls=[];proc=SimpleNamespace(poll=lambda:0)
                sup=SimpleNamespace(proc=proc,stop=lambda:calls.append('stop'))
                def fail(*args,**kwargs):raise RuntimeError('private detail')
                with patch('server.voice.health._state',{'status':'cold'}), \
                     patch('server.voice.bridge.preload',fail if failure=='preload' else lambda cfg:None), \
                     patch('server.voice.bridge.voice_health',fail if failure=='health' else healthy), \
                     patch('server.voice.bridge.make_voice_factory',fail if failure=='factory' else lambda *a,**k:None), \
                     patch('server.voice.tts.vieneu_local.supervisor_for',return_value=sup), \
                     patch('socket.socket',side_effect=AssertionError('network forbidden')):
                    with self.assertRaises(VoiceStartupError) as raised:
                        await prepare_real_voice(cfg,lambda:'unread',Path(td))
                self.assertEqual(calls,['stop'])
                self.assertTrue(raised.exception.cleanup['stopped'])
                self.assertEqual(raised.exception.error_type,'RuntimeError')
                self.assertNotIn('private detail',str(raised.exception))

    async def test_stop_requires_exit_of_captured_and_current_process(self):
        for alive,clear_handle in ((True,False),(True,True),(False,False),(False,True)):
            with self.subTest(alive=alive,clear=clear_handle):
                proc=SimpleNamespace(poll=lambda:None if alive else 0)
                sup=SimpleNamespace(proc=proc,state='ready')
                def stop():
                    sup.state='stopped'
                    if clear_handle:sup.proc=None
                sup.stop=stop
                result=await close_owned_supervisors([sup])
                self.assertEqual(result['stopped'],not alive)
                self.assertEqual(result['supervisors'][0]['process_exited'],not alive)

    async def test_one_stop_error_still_closes_other_owned_supervisors(self):
        calls=[]
        def bad():calls.append('bad');raise RuntimeError('private stop error')
        result=await close_owned_supervisors([
            SimpleNamespace(proc=None,stop=bad),
            SimpleNamespace(proc=None,stop=lambda:calls.append('good'))])
        self.assertEqual(calls,['bad','good'])
        self.assertFalse(result['stopped'])
        self.assertEqual(result['supervisors'][0]['error_type'],'RuntimeError')
        self.assertTrue(result['supervisors'][1]['stopped'])

    async def test_disabled_live_path_is_closed_before_any_io(self):
        from . import t570_entrypoint as entry
        with patch.object(entry,'LIVE_ENTRYPOINT_ENABLED',False), self.assertRaisesRegex(ValueError,'live_entrypoint_closed'):
            await WSExperiment(None,None,None,None,None).run(
                output='/must-not-exist',go_ref='not GO',expected_plan='',clean_before=False)


class EntryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT);self.addCleanup(self.tmp.cleanup)
        cfg=load_config(ROOT/'config/config.toml')
        self.cfg=replace(cfg,main_root=Path(self.tmp.name))
        # Cờ sản phẩm giữ nguyên: entrypoint phải tạo effective config riêng.
        self.ledger=BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3',cap_vnd=cfg.cost['daily_vnd'])
        plan,self.catalogs=build_plan(ROOT)
        self.pricing={'pricing_version':'fixture','groups':[]}
        groups={}
        for f in fields(cfg.policy):
            if not f.name.endswith('_model'):continue
            model=getattr(cfg.policy,f.name)
            group=cfg.cost['model_groups'].get(model,cfg.cost['claude_group'])
            groups.setdefault(group,{})[model]=dict(name=model,quotaType=0,input=1,completion=5,cacheRead=.1,cacheWrite=1.25,price=1)
        self.pricing['groups']=[dict(name=k,ratio=1,models=list(v.values())) for k,v in groups.items()]
        # Hai lượt fixture A/B qua WS, không tự gọi 60 ca/âm coral trong test CPU.
        plan={**plan,'pairs':[{**plan['pairs'][0],'prelude':False}]}
        self.pricing_raw=json.dumps(self.pricing).encode()
        self.plan=execution_plan(plan,port=18770,settle_s=[0],pricing=self.pricing,
            pricing_raw=self.pricing_raw,config=self.cfg,output=Path(self.tmp.name)/'result.json',
            fence=Path(self.tmp.name)/'started.json')
        self.calls=[];self.exp=None;self.server=None

    def ports(self, *, ready=True, health=None, close_error=False):
        async def prepare(config,reader,runtime):
            from server.voice.bridge import VoiceBridge
            from server.voice.config import VoiceConfig,TtsConfig
            from server.voice.tts import FakeTts
            self.calls.append('voice_startup')
            async def close():
                self.calls.append('voice_close')
                if close_error: raise RuntimeError('private detail must not enter journal')
                return {'stopped':True}
            class FixtureVieNeu(FakeTts):
                name='vieneu_local'  # không nạp VieNeu; chỉ tên engine trong event fixture
            def factory(hooks):
                voice=VoiceBridge(hooks,VoiceConfig(tts=TtsConfig(engine='fake',timeout_s=1)),
                    stt=SimpleNamespace(),engine=FixtureVieNeu(ms_per_char=1))
                voice.capture_level=lambda:None  # không gọi wpctl của máy
                return voice
            return VoiceReady(factory,health or (healthy if ready else lambda:dict(ready=False,status='cold')),
                              close,{'ready':True})  # stale/coarse readiness must never grant admission
        def server_factory(gate,port):
            self.calls.append('server_startup');self.server=MemoryServer(gate,port);return self.server
        def connect(*a,**kw):return self.server.connect(*a,**kw)
        def usage(req):
            self.calls.append('usage')
            with self.ledger._connect() as conn:
                amount=sum((Decimal(r[0]) for r in conn.execute('SELECT amount FROM requests')),Decimal(0))
            cents=100 + amount/Decimal(str(self.cfg.cost['credit_to_vnd']))*100
            return httpx.Response(200,json={'total_usage':str(cents)})
        def pricing(req):
            self.calls.append('pricing')
            return httpx.Response(200,content=self.pricing_raw)
        return EntryPorts(prepare_voice=prepare,server_factory=server_factory,connect=connect,
            usage_transport=httpx.MockTransport(usage),pricing_transport=httpx.MockTransport(pricing),key_reader=lambda:'fixture-key',
            provider_factory=lambda:FakeProvider([0]),fixture_mode=True,
            environment_probe=lambda port:{'compute_pids':[],'port':port,'listening':False},
            readiness_waiter=self.fake_readiness_wait)

    async def fake_readiness_wait(self, fetch):
        from .test_t570_readiness import Clock
        from .t570_readiness import wait_readiness
        clock=Clock()
        return await wait_readiness(fetch,clock=clock.now,sleep=clock.sleep)

    async def run_exp(self,ports):
        self.exp=WSExperiment(self.cfg,self.pricing,self.plan,self.catalogs,self.ledger,ports=ports,
                               pricing_raw=self.pricing_raw)
        try:
            return await self.exp.run(output=Path(self.tmp.name)/'result.json',
                go_ref='offline fixture only',expected_plan=self.plan['sha256'],clean_before=True)
        finally:
            if self.exp.slot:self.addCleanup(self.exp.slot.abandon_handle)

    async def test_measurement_still_rejects_effective_features_before_io(self):
        from . import t570_entrypoint as entry
        effective=entry.harness_config(self.cfg)
        for feature in ('observe','memory','voice_commands'):
            for surface in ('parsed','raw'):
                with self.subTest(feature=feature,surface=surface):
                    bad=replace(effective,session_policy=replace(effective.session_policy,**{feature:True}))
                    if surface=='raw':
                        brain=deepcopy(effective.brain);brain['policy'][feature]=True
                        bad=replace(effective,brain=brain)
                    with patch.object(entry,'harness_config',return_value=bad):
                        with self.assertRaisesRegex(ValueError,'measurement_features_or_key_changed'):
                            await self.run_exp(self.ports())
                    self.assertEqual(self.calls,[])

    async def test_hedge_override_and_history_manifest_fail_closed(self):
        from . import t570_entrypoint as entry
        original=self.plan
        for name,value in [('harness_llm_override',None),('harness_llm_override',{'hedge_enabled':True}),
                           ('harness_llm_override',{'hedge_enabled':0}),('history_policy',{})]:
            self.plan=deepcopy(original);self.plan[name]=value
            self.plan['sha256']=digest(canonical({k:v for k,v in self.plan.items() if k!='sha256'}))
            with self.subTest(name=name,value=value),self.assertRaisesRegex(ValueError,'not_pinned'):
                await self.run_exp(self.ports())
            self.assertEqual(self.calls,[])
        self.plan=original
        effective=entry.harness_config(self.cfg)
        brain=deepcopy(effective.brain);brain['policy']['hedge_enabled']=True
        for bad in (replace(effective,policy=replace(effective.policy,hedge_enabled=True)),
                    replace(effective,brain=brain),
                    replace(effective,session_policy=replace(effective.session_policy,max_context_chars=1))):
            with patch.object(entry,'harness_config',return_value=bad),self.assertRaisesRegex(ValueError,'harness_llm_or_history'):
                await self.run_exp(self.ports())
            self.assertEqual(self.calls,[])

    async def test_provider_error_policy_cannot_be_relaxed_before_startup(self):
        original=self.plan
        for value in (None, {}, {'max_failed_turns':4,'retry':True}):
            self.plan={**original,'provider_error_policy':value}
            self.plan['sha256']=digest(canonical({k:v for k,v in self.plan.items() if k!='sha256'}))
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'provider_error_policy_not_pinned'):
                await self.run_exp(self.ports())
            self.assertEqual(self.calls,[])
        self.plan=original

    async def test_feature_override_missing_or_changed_cannot_be_resealed(self):
        original=self.plan
        for value in (None,{}, {'observe':False,'memory':False,'voice_commands':True},
                      {'observe':0,'memory':False,'voice_commands':False}):
            with self.subTest(value=value):
                self.plan=deepcopy(original)
                if value is None:self.plan.pop('harness_feature_override')
                else:self.plan['harness_feature_override']=value
                self.plan['sha256']=digest(canonical({k:v for k,v in self.plan.items() if k!='sha256'}))
                self.assertNotEqual(self.plan['sha256'],original['sha256'])
                with self.assertRaisesRegex(ValueError,'harness_feature_override_not_pinned'):
                    await self.run_exp(self.ports())
                self.assertEqual(self.calls,[])
        self.plan=original

    async def test_preexisting_reserved_blocks_before_voice_or_get(self):
        await self.ledger.reserve('old',10)
        result=await self.run_exp(self.ports())
        self.assertEqual(result['state'],'BLOCKED')
        self.assertEqual(self.calls,[])
        self.assertEqual(ledger_admission(self.ledger)['reserved_count'],1)

    async def test_not_ready_keeps_slot_without_usage_or_server(self):
        result=await self.run_exp(self.ports(ready=False))
        self.assertEqual(result['state'],'BLOCKED')
        self.assertEqual(self.calls,['pricing','voice_startup','voice_close'])
        self.assertTrue((Path(self.tmp.name)/SHARED_SLOT).exists())

    async def test_restarting_gets_bounded_wait_then_owned_startup_closes(self):
        state=healthy();state.update(status='degraded',vieneu={'state':'restarting','pid':123})
        result=await self.run_exp(self.ports(health=lambda:state))
        self.assertEqual(self.calls,['pricing','voice_startup','server_startup','voice_close'])
        self.assertEqual(result['state'],'BLOCKED')
        saved=json.loads((Path(self.tmp.name)/'result.json.startup.json').read_text())
        self.assertEqual(saved['voice_readiness'],{'ok':False,'why':['status_degraded','vieneu_worker_restarting']})
        self.assertTrue(saved['voice_close']['stopped'])
        self.assertEqual(saved['readiness_wait']['why'],['worker_restart_timeout'])
        self.assertEqual(ledger_admission(self.ledger)['reserved_count'],0)

    async def test_worker_failed_even_if_status_ready(self):
        state=healthy();state['vieneu']={'state':'failed','pid':None}
        result=await self.run_exp(self.ports(health=lambda:state))
        self.assertFalse(result['startup']['voice_readiness']['ok'])
        self.assertEqual(self.calls,['pricing','voice_startup','voice_close'])

    async def test_invalid_pid_has_clear_code_in_startup_journal(self):
        state=healthy();state['vieneu']['pid']=True
        result=await self.run_exp(self.ports(health=lambda:state))
        self.assertEqual(result['state'],'BLOCKED')
        saved=json.loads((Path(self.tmp.name)/'result.json.startup.json').read_text())
        self.assertEqual(saved['voice_readiness'],{'ok':False,'why':['vieneu_pid_invalid']})
        self.assertEqual(self.calls,['pricing','voice_startup','voice_close'])

    async def test_close_failure_keeps_slot_and_reports_unconfirmed(self):
        result=await self.run_exp(self.ports(ready=False,close_error=True))
        self.assertEqual(result['state'],'BLOCKED')
        self.assertFalse(result['startup']['voice_close']['stopped'])
        self.assertEqual(result['startup']['voice_close']['error_type'],'RuntimeError')
        self.assertNotIn('private detail',json.dumps(result))
        self.assertTrue((Path(self.tmp.name)/SHARED_SLOT).exists())

    async def test_health_lost_after_server_blocks_before_usage(self):
        state=healthy()
        def health():
            if self.server:
                return {**state,'status':'degraded','vieneu':{'state':'restarting','pid':123}}
            return state
        result=await self.run_exp(self.ports(health=health))
        self.assertEqual(result['state'],'BLOCKED')
        self.assertTrue(result['startup']['voice_readiness']['ok'])
        self.assertFalse(result['startup']['readiness_wait']['ok'])
        self.assertEqual(self.calls,['pricing','voice_startup','server_startup','voice_close'])
        self.assertFalse(self.exp.controller.gate.accepting)
        # Test owns fake server; no attempt/stream exists. Production keeps handles.
        self.assertTrue(self.exp.controller.task.done())

    def test_privacy_uses_entire_chain_and_same_app_policy(self):
        for chain,expected in [
            ([{'engine':'vieneu_local'},{'engine':'openai','model':'gpt-4o-mini-tts'},{'engine':'piper'}],
             {'tts':'ShopAIKey (gpt-4o-mini-tts)','tts_mode':'shop'}),
            ([{'engine':'vieneu_local'},{'engine':'piper'}],{'tts':'trong máy','tts_mode':'local'}),
            ([{'engine':'fake'}],{'tts':None,'tts_mode':None}),
        ]:
            with self.subTest(chain=chain):
                cfg=replace(self.cfg,tts={'chain':chain})
                self.assertEqual(tts_privacy_fields(cfg),expected)

    async def test_health_exception_before_server_closes_and_records(self):
        def health():raise RuntimeError('private health error')
        result=await self.run_exp(self.ports(health=health))
        self.assertEqual(self.calls,['pricing','voice_startup','voice_close'])
        self.assertEqual(result['state'],'BLOCKED')
        self.assertTrue(result['startup']['voice_close']['stopped'])
        self.assertEqual(result['startup']['error_type'],'RuntimeError')
        self.assertNotIn('private health error',json.dumps(result))
        self.assertTrue((Path(self.tmp.name)/SHARED_SLOT).exists())

    async def test_prepare_exception_records_internal_cleanup_confirmation(self):
        ports=self.ports()
        async def prepare(*args):
            raise VoiceStartupError(RuntimeError('private preload error'),
                                    {'stopped':False,'supervisors':[{'stopped':False,'process_exited':False}]})
        ports.prepare_voice=prepare
        result=await self.run_exp(ports)
        self.assertEqual(self.calls,['pricing'])
        self.assertEqual(result['state'],'BLOCKED')
        self.assertFalse(result['startup']['voice_close']['stopped'])
        self.assertEqual(result['startup']['voice_startup_error_type'],'RuntimeError')
        self.assertNotIn('private preload error',json.dumps(result))
        self.assertTrue((Path(self.tmp.name)/SHARED_SLOT).exists())

    async def test_settle_missing_rejected_before_slot(self):
        self.plan['execution']['settle_s']=[]
        self.plan['sha256']=digest(canonical({k:v for k,v in self.plan.items() if k!='sha256'}))
        with self.assertRaisesRegex(ValueError,'settle_schedule_missing'):
            await self.run_exp(self.ports())
        self.assertEqual(self.calls,[])

    async def test_pricing_changed_rejected_before_slot(self):
        self.pricing['pricing_version']='changed'
        with self.assertRaisesRegex(ValueError,'pricing_float_representation_changed'):
            await self.run_exp(self.ports())
        self.assertEqual(self.calls,[])

    async def test_existing_artifact_rejected_before_startup(self):
        (Path(self.tmp.name)/'result.json').write_text('{"historical":true}')
        with self.assertRaisesRegex(FileExistsError,'run_artifact_exists'):
            await self.run_exp(self.ports())
        self.assertEqual(self.calls,[])
        self.assertEqual((Path(self.tmp.name)/'result.json').read_text(),'{"historical":true}')

    async def test_shared_data_symlink_rejected_without_writes_through_it(self):
        target=Path(self.tmp.name)/'other';target.mkdir()
        (Path(self.tmp.name)/'data').symlink_to(target,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,'shared_data_symlink'):
            await self.run_exp(self.ports())
        self.assertEqual(list(target.iterdir()),[])
        self.assertEqual(self.calls,[])

    async def test_unknown_day_money_kept_in_headroom(self):
        await self.ledger.reserve('unknown-old',19000)
        self.ledger.mark_unknown('unknown-old')
        self.assertEqual(ledger_admission(self.ledger)['remaining'],1000)
        result=await self.run_exp(self.ports())
        self.assertEqual(result['state'],'BLOCKED')
        self.assertEqual(self.calls,[])

    async def test_usage_failure_has_no_second_http_at_finalization(self):
        ports=self.ports();count=[]
        def fail(request):count.append(request.method);return httpx.Response(503)
        ports.usage_transport=httpx.MockTransport(fail)
        from server.voice.vad import StreamingVad
        with patch('server.voice.session.StreamingVad',side_effect=lambda config,on_prob=None:
                StreamingVad(config,on_prob=on_prob,model=False)), \
             patch('socket.socket',side_effect=AssertionError('network forbidden')):
            result=await self.run_exp(ports)
        self.assertEqual(count,['GET'])
        self.assertEqual(result['state'],'stopped')
        self.assertEqual(result['results'],[])
        self.assertEqual(result['financial_finalization']['state'],'BLOCKED_ERROR')
        self.assertEqual(self.calls[-1],'voice_close')
        self.assertTrue((Path(self.tmp.name)/SHARED_SLOT).exists())

    async def test_complete_ws_to_brain_voice_ledger_shutdown_usage(self):
        from server.voice.vad import StreamingVad
        from . import runtime
        # Đúng ca lỗi live: D02 chấm bằng silence, nhưng lượt mồi dùng key.
        full_plan,_=build_plan(ROOT)
        self.plan['pairs']=[next(p for p in full_plan['pairs'] if p['case_id']=='D02')]
        self.plan['sha256']=digest(canonical({k:v for k,v in self.plan.items() if k!='sha256'}))
        audio_used=[]
        self.assertTrue(self.cfg.session_policy.observe)
        self.assertTrue(self.cfg.session_policy.memory)
        async def run(driver,pair,report,after_prelude,admitted):
            # Đọc cache thật như QA run_case trước khi gửi chữ fixture qua ASGI.
            # Không stub preload: test cũ bỏ qua bước này nên che lỗi warmup.
            key=(pair['case_id'],pair['mode'])
            pcm,pin=driver.audio_cache[key]
            self.assertGreater(len(pcm),0)
            self.assertTrue(pin)
            audio_used.append(key)
            uri=f'ws://127.0.0.1:{driver.api.PORT}/ws';samples=0
            async with driver.api.connect(uri,origin=f'http://127.0.0.1:{driver.api.PORT}') as ws:
                await ws.send(json.dumps(dict(type='hello',proto=1,client='fixture',
                    controls={'listen':'on','vision':'off'},sharing={'active':False})))
                while True:
                    msg=json.loads(await ws.recv())
                    if msg['type']=='welcome':
                        # L-67/Q12: wire phải phản ánh config PC3s đã chọn.
                        self.assertEqual(msg['features']['end_of_turn_ms'],3000)
                        self.assertEqual(msg['privacy']['tts_mode'],'local')
                        self.assertEqual(msg['privacy']['tts'],'trong máy')
                        sid=msg['session_id'];break
                await ws.send(json.dumps({'type':'text_in','text':pair['question']}))
                while True:
                    raw=await ws.recv()
                    if isinstance(raw,bytes):samples+=len(raw)//2;continue
                    msg=json.loads(raw)
                    if msg['type']=='tts_end':
                        for state in ('start','end'):
                            await ws.send(json.dumps(dict(type='tts_state',turn=msg['turn'],seg=msg['seg'],
                                state=state,played_ms=msg['samples']*1000/24000)))
                    if msg['type']=='assistant_done':
                        return dict(id=pair['case_id'],mode=pair['mode'],session_id=sid,turn=msg['turn'],
                            answer=msg['text'],model=msg['model'],timing=msg['timing'],
                            seg_status=msg['seg_status'],received_audio_samples=samples)
        with patch('server.voice.session.StreamingVad',side_effect=lambda config,on_prob=None:
                StreamingVad(config,on_prob=on_prob,model=False)), \
             patch.object(QACaseDriver,'run',run), \
             patch.object(runtime,'MemoryStore',side_effect=AssertionError('harness memory forbidden')), \
             patch('socket.socket',side_effect=AssertionError('network forbidden')):
            result=await self.run_exp(self.ports())
        self.assertEqual(result.get('state'),'complete',result)
        self.assertEqual(audio_used,[('D02','key'),('D02','silence'),('D02','silence')])
        self.assertEqual(len(result['warmup_results']),1)
        self.assertIs(result['warmup_results'][0]['scored'],False)
        self.assertEqual(len(result['results']),2)
        self.assertEqual(result['plan']['harness_feature_override'],
                         {'observe':False,'memory':False,'voice_commands':False})
        for factory in self.exp.binding.factories.values():
            self.assertIsNone(factory.memory_store)
            self.assertIs(factory.config.policy.hedge_enabled,False)
            self.assertEqual(factory.config.session_policy.max_context_chars,self.cfg.session_policy.max_context_chars)
            for name in ('observe','memory','voice_commands'):
                self.assertIs(getattr(factory.config.session_policy,name),False)
        self.assertEqual(result['financial_finalization']['state'],'SNAPSHOTS_COMPLETE')
        self.assertEqual(self.calls[:4],['pricing','voice_startup','server_startup','usage'])
        self.assertEqual(self.calls[-2:],['voice_close','usage'])
        self.assertTrue(self.exp.controller.task.done())
        self.assertTrue((Path(self.tmp.name)/SHARED_SLOT).exists())
        self.assertFalse(result['financial_finalization']['may_release_slot'])
