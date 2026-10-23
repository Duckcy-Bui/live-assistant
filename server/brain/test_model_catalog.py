"""L-48: catalog/stat, routing key và đổi model theo lượt; hoàn toàn offline."""
import asyncio
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx

from server.brain.async_provider import AsyncProvider
from server.brain.config import ConfigError, load_config, parse_config
from server.brain.credentials import MODEL_KEY_PATHS, BRAIN_KEY_PATH, SHOP_KEY_PATH
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.model_catalog import ModelCatalog, key_file_present
from server.brain.providers import ProviderError, request_body
from server.brain.runtime import RuntimeFactory
from server.brain.request_policy import validate_model_requests
from server.brain.test_model_groups import pricing, ROOT, H55
from server.brain.test_runtime import MODEL, RATES
from server.brain import test_session as f

SONNET = 'claude-sonnet-5-5'
ALL_RATES = {name: {**RATES[MODEL], 'reserve_vnd': 5} for name in MODEL_KEY_PATHS}


class CatalogTests(unittest.TestCase):
    def test_stat_only_and_missing_empty_directory(self):
        with patch.object(Path,'read_text',side_effect=AssertionError('no read')), \
             patch.object(Path,'open',side_effect=AssertionError('no open')):
            for mode,size,expected in ((stat.S_IFREG,51,True),(stat.S_IFREG,0,False),(stat.S_IFDIR,51,False)):
                with self.subTest(mode=mode,size=size),patch.object(Path,'stat',return_value=SimpleNamespace(st_mode=mode,st_size=size)):
                    self.assertEqual(key_file_present(BRAIN_KEY_PATH),expected)
            with patch.object(Path,'stat',side_effect=FileNotFoundError):
                self.assertFalse(key_file_present(BRAIN_KEY_PATH))

    def test_prices_and_reasons_recomputed_without_key_read(self):
        present={SHOP_KEY_PATH}
        rates=deepcopy(ALL_RATES);rates[SONNET].update(input=2,completion=10)
        catalog=ModelCatalog(rates,MODEL_KEY_PATHS,key_present=present.__contains__)
        rows={r['id']:r for r in catalog.rows()}
        self.assertAlmostEqual(rows[MODEL]['est_vnd_per_turn'],10.725)
        self.assertAlmostEqual(rows[SONNET]['est_vnd_per_turn'],21.45)
        self.assertEqual(rows[H55]['reason'],'no_key')
        present.add(BRAIN_KEY_PATH);self.assertTrue(catalog.available(H55))
        present.clear();self.assertFalse(catalog.available(MODEL))
        for bad in ({}, {MODEL:{**ALL_RATES[MODEL],'completion':None}}, {MODEL:{**ALL_RATES[MODEL],'input':-1}}):
            row=ModelCatalog(bad,MODEL_KEY_PATHS,key_present=lambda p:True).rows()[0]
            self.assertFalse(row['available']);self.assertEqual(row['reason'],'no_price')

    def test_model_key_config_rejects_old_or_wrong_model_mapping(self):
        import tomllib
        data=tomllib.loads((ROOT/'config/config.toml').read_text())
        for model,path in ((H55,SHOP_KEY_PATH),(MODEL,BRAIN_KEY_PATH),(SONNET,'~/.config/shopaikey/key'),('claude-fixture','/tmp/key')):
            with self.subTest(model=model,path=path),self.assertRaises(ConfigError):
                cfg=deepcopy(data);cfg['brain']['model_key_paths'][model]=path
                parse_config(cfg,ROOT/'config/config.toml')
        self.assertEqual(parse_config(data,ROOT/'config/config.toml').brain['model_key_paths'],MODEL_KEY_PATHS)

    def test_runtime_catalog_keeps_missing_prices_unavailable_and_group_exact(self):
        cfg=load_config(ROOT/'config/config.toml')
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            ledger=BudgetLedger(Path(folder)/'ledger')
            factory=RuntimeFactory(cfg,pricing(),ledger=ledger,trace=lambda e:None)
            factory.models.key_present=lambda p:True
            rows={r['id']:r for r in factory.models.rows()}
            self.assertEqual(rows[SONNET]['reason'],'no_price')
            self.assertEqual(factory.model_groups[H55],'claude_code_max')
            self.assertAlmostEqual(rows[H55]['est_vnd_per_turn'],21.45)

    def test_haiku_dated_alias_inherits_safe_options_or_fails_closed(self):
        alias='claude-haiku-5-5-20261001'
        body=request_body('anthropic',alias,'fixture',model_requests={H55:{'thinking':{'type':'disabled'}}})
        self.assertEqual(body['thinking'],{'type':'disabled'})
        for table in ({},{alias:{}},{alias:{'thinking':{'type':'adaptive'}}}):
            with self.subTest(table=table),self.assertRaises(ValueError):
                request_body('anthropic',alias,'fixture',model_requests=table)
        with self.assertRaises(ValueError):validate_model_requests({alias:{}})


class RoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_requests_route_to_model_key_without_mutating_provider_default(self):
        seen=[]
        def response(req):
            seen.append(req.headers['authorization'])
            return httpx.Response(200,headers={'content-type':'text/event-stream'},content=b'data: {"type":"message_stop"}\n\n')
        async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
            p=AsyncProvider(client=client,model_key_paths=MODEL_KEY_PATHS,model_requests={H55:{'thinking':{'type':'disabled'}}})
            def read(path):return 'fixture-brain' if path==BRAIN_KEY_PATH else 'fixture-shop'
            with patch('server.brain.async_provider.read_shop_key',side_effect=read) as reader:
                for name in (MODEL,H55,SONNET,H55+'-20261001'):[e async for e in p.stream(name,'fixture')]
            self.assertEqual([c.args[0] for c in reader.call_args_list],[SHOP_KEY_PATH,BRAIN_KEY_PATH,SHOP_KEY_PATH,BRAIN_KEY_PATH])
            self.assertEqual(seen,['Bearer fixture-shop','Bearer fixture-brain','Bearer fixture-shop','Bearer fixture-brain'])
            self.assertEqual(p.key_path,Path(SHOP_KEY_PATH).expanduser())

    async def test_unknown_models_use_shop_key_even_when_brain_default_is_max(self):
        def response(req):
            return httpx.Response(200,headers={'content-type':'text/event-stream'},content=b'data: {"type":"message_stop"}\n\n')
        async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
            for table in (None,MODEL_KEY_PATHS):
                p=AsyncProvider(client=client,key_path=BRAIN_KEY_PATH,model_key_paths=table)
                with patch('server.brain.async_provider.read_shop_key',return_value='fixture') as reader:
                    for model in ('claude-haiku-4-5','claude-sonnet-4-5'):
                        [e async for e in p.stream(model,'fixture')]
                    self.assertEqual([c.args[0] for c in reader.call_args_list],[SHOP_KEY_PATH,SHOP_KEY_PATH])

    async def test_missing_key_settles_zero_final_no_http_no_hedge(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            ledger=BudgetLedger(Path(folder)/'ledger');trace=[]
            async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: self.fail('HTTP forbidden'))) as client:
                provider=AsyncProvider(client=client,model_key_paths=MODEL_KEY_PATHS)
                engine=BrainEngine(provider,ledger,ALL_RATES,Policy(),trace=trace.append)
                async def text(value):self.fail('no answer')
                with patch.object(Path,'read_text',side_effect=FileNotFoundError('private path must not leak')):
                    with self.assertRaisesRegex(ProviderError,'^key_unavailable$'):
                        await engine.generate('fixture',on_text=text)
                await engine.wait_drained()
                snap=ledger.snapshot()
                self.assertEqual(snap['total_vnd'],0);self.assertEqual(snap['unknown_vnd'],0)
                self.assertEqual(len(snap['requests']),1)
                self.assertEqual(next(iter(snap['requests'].values()))['status'],'final')
                end=next(e for e in trace if e['type']=='attempt_end')
                self.assertEqual(end['usage_basis'],{'input':'not_sent','output':'not_sent'})
                self.assertNotIn('private path',repr(trace))


class SelectionTests(unittest.IsolatedAsyncioTestCase):
    setUp=f.SessionTests.setUp
    asyncTearDown=f.SessionTests.asyncTearDown
    partial=f.SessionTests.partial
    final=f.SessionTests.final
    draft_ready=f.SessionTests.draft_ready
    async def asyncSetUp(self):
        await f.SessionTests.asyncSetUp(self)
        self.engine.rates=deepcopy(ALL_RATES)
        self.brain.models=ModelCatalog(ALL_RATES,MODEL_KEY_PATHS,key_present=lambda p:True)
        self.provider.release.set()  # Đồng bộ bằng sự kiện, không dựa sleep.
        self.models=[]
        original=self.provider.stream
        async def stream(model,*args,**kwargs):
            self.models.append(model)
            async for event in original(model,*args,**kwargs):yield event
        self.provider.stream=stream

    async def test_change_mid_partial_applies_next_turn_and_reset_is_session_private(self):
        p=self.partial(text='fixture first',turn=1)
        await self.brain.on_voice_event(p);await self.draft_ready()
        self.assertEqual(self.brain.apply_settings(light_model=SONNET),{'light_model'})
        self.assertEqual(self.brain.draft.engine_policy.light_model,MODEL)
        await self.final(p)
        self.ctx.turn=1
        await self.brain.on_client({'type':'text_in','text':'fixture next'})
        await self.brain.draft.task
        self.assertEqual(self.models,[MODEL,SONNET])
        self.assertEqual(self.brain.draft.engine_policy.light_hedge_model,SONNET)
        self.assertEqual(self.engine.policy.light_model,MODEL)
        self.assertEqual(self.brain.draft.engine_policy.heavy_model,self.engine.policy.heavy_model)
        self.assertEqual(self.brain.apply_settings(light_model=None),{'light_model'})
        await self.brain.on_client({'type':'text_in','text':'fixture reset'})
        await self.brain.draft.task
        self.assertEqual(self.models[-1],MODEL)

    async def test_unavailable_model_does_not_override_pending_valid_choice(self):
        self.assertEqual(self.brain.apply_settings(light_model=SONNET),{'light_model'})
        self.brain.models.key_present=lambda p:p!=BRAIN_KEY_PATH
        for model in (H55,'unknown',True,{},[]):
            self.assertEqual(self.brain.apply_settings(light_model=model),set())
        await self.brain.on_client({'type':'text_in','text':'fixture'})
        await self.brain.draft.task
        self.assertEqual(self.models,[SONNET])


    async def test_hedge_after_setting_change_keeps_old_turn_model(self):
        from server.brain.testing_timers import ManualTimers
        from server.brain.test_after_text_deadline import until
        from server.brain.providers import StreamEvent, Usage
        clock=ManualTimers();release=asyncio.Event();calls=[]
        self.engine.timers=clock
        self.engine.policy=replace(self.engine.policy,hedge_enabled=True,light_hedge_after_s=3.9,
                                   attempt_first_text_timeout_s=8,total_turn_timeout_s=12)
        async def stream(model,*args,**kwargs):
            calls.append(model)
            await release.wait()
            yield StreamEvent('text',text='fixture')
            yield StreamEvent('usage',usage=Usage(10,2))
            yield StreamEvent('done')
        self.provider.stream=stream
        p=self.partial(text='fixture partial',turn=1)
        try:
            await self.brain.on_voice_event(p)
            await until(lambda:len(calls)==1 and bool(clock.waiters))
            self.brain.apply_settings(light_model=SONNET)
            clock.advance(3.9)
            await until(lambda:len(calls)==2)
            self.assertEqual(calls,[MODEL,MODEL])
            release.set();await self.draft_ready();await self.final(p)
            await self.engine.wait_drained()
            self.ctx.turn=1
            await self.brain.on_client({'type':'text_in','text':'fixture next'})
            await self.brain.draft.task
            self.assertEqual(calls[-1],SONNET)
        finally:
            release.set()

    async def test_missing_key_after_selection_emits_clear_notice_and_zero_cost(self):
        async def missing(*args,**kwargs):
            raise ProviderError('key_unavailable')
            yield
        self.provider.stream=missing
        await self.brain.on_client({'type':'text_in','text':'fixture'})
        await self.brain.draft.task
        notices=[m for m in self.ctx.messages if m['type']=='notice']
        self.assertTrue(any('Thiếu khóa truy cập' in m.get('message','') for m in notices))
        self.assertEqual(self.ledger.snapshot()['total_vnd'],0)
