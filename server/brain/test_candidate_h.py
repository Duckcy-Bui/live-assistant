"""L-50 mặc định từ H: config/primary/hedge/khôi phục UI và cap40, hoàn toàn offline."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import tomllib
import unittest

from server.brain.config import load_config, parse_config, ConfigError
from server.brain.credentials import SHOP_KEY_PATH
from server.brain.ledger import BudgetLedger, TurnBudgetGate
from server.brain.providers import request_body
from server.brain.runtime import RuntimeFactory
from server.brain.test_runtime import MODEL, FakeProvider
from server.brain.test_app_adapter import PRICING, ROOT
from server.brain.test_session import FakeContext, FakeVoice

H55='claude-haiku-5-5'


class CandidateConfigTests(unittest.TestCase):
    def test_candidate_fields_body_and_code_default_40_kept(self):
        path=ROOT/'config/config.toml';cfg=load_config(path)
        self.assertEqual((cfg.policy.light_model,cfg.policy.light_hedge_model),(H55,H55))
        self.assertEqual((cfg.policy.heavy_model,cfg.policy.heavy_hedge_model),(MODEL,MODEL))
        self.assertEqual(cfg.session_policy.speculative_cap_vnd,40)
        self.assertEqual(cfg.cost['daily_vnd'],20000)
        self.assertEqual(cfg.brain['model_key_paths'][H55],SHOP_KEY_PATH)
        body=request_body('anthropic',H55,'fixture',model_requests=cfg.brain['model_requests'])
        self.assertEqual(body['thinking'],{'type':'disabled'})
        self.assertEqual(cfg.policy.max_output_tokens,240)
        self.assertEqual(cfg.cost['model_groups'][MODEL],'claude_code')
        self.assertEqual(cfg.cost['model_groups'][H55],'claude_code_max')
        for name in ('output_config','temperature','top_p','top_k'):self.assertNotIn(name,body)
        data=tomllib.loads(path.read_text());data['brain']['policy'].pop('speculative_cap_vnd')
        self.assertEqual(parse_config(data,path).session_policy.speculative_cap_vnd,40)
        data['brain']['policy']['speculative_cap_vnd']=41
        with self.assertRaises(ConfigError):parse_config(data,path)


class CandidateRuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_ui_override_then_reset_uses_candidate55_and_heavy_stays45(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            cfg=load_config(ROOT/'config/config.toml');ledger=BudgetLedger(Path(folder)/'ledger',1000)
            provider=FakeProvider([0]*5);provider.release.set();calls=[];original=provider.stream
            async def stream(model,*args,**kwargs):
                calls.append((model,kwargs['max_tokens']))
                async for ev in original(model,*args,**kwargs):yield ev
            provider.stream=stream
            factory=RuntimeFactory(cfg,PRICING,ledger=ledger,provider_factory=lambda:provider,trace=lambda e:None)
            factory.models.key_present=lambda p:True
            ctx,voice=FakeContext(),FakeVoice();ctx.controls['vision']='off'
            brain=factory(ctx,voice);voice.brain=brain
            try:
                self.assertTrue(next(m for m in brain.model_catalog() if m['id']==H55)['available'])
                self.assertEqual(brain.apply_settings(light_model=MODEL),{'light_model'})
                await brain.on_client({'type':'text_in','text':'fixture one'});await brain.draft.task
                self.assertEqual(brain.apply_settings(light_model=None),{'light_model'})
                await brain.on_client({'type':'text_in','text':'fixture two'});await brain.draft.task
                await brain.on_client({'type':'text_in','text':'nghĩ kỹ fixture three'});await brain.draft.task
                self.assertEqual(calls,[(MODEL,240),(H55,240),(MODEL,240)])
                self.assertEqual(brain.draft.engine_policy.light_hedge_model,H55)
                self.assertEqual(factory.config.policy.light_model,H55)
            finally:await brain.close();await brain.engine.wait_drained()

    async def test_cap40_admits_primary_holds_hedge_and_keeps_day_gate(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ledger=BudgetLedger(Path(folder)/'ledger',1000)
            from server.brain.test_output_budget import fixture_reserves, pricing
            from server.brain.runtime import resolve_model_rates
            cfg=load_config(ROOT/'config/config.toml');rates,_=resolve_model_rates(cfg,pricing())
            reserve=next(row['after'] for row in fixture_reserves(cfg,rates) if row['id']=='D02')
            gate=TurnBudgetGate(ledger,'fixture-turn',40)
            self.assertTrue(await gate.reserve('primary',reserve))
            self.assertTrue(await gate.reserve('tts-shop','10.5'))
            deferred=asyncio.Event()
            task=asyncio.create_task(gate.reserve_hedge('hedge',reserve,on_deferred=deferred.set))
            try:
                await asyncio.wait_for(deferred.wait(),10)
                self.assertFalse(task.done())
                self.assertEqual(len(ledger.snapshot()['requests']),2)
                gate.promote();self.assertTrue(await task)
                self.assertAlmostEqual(ledger.snapshot()['total_vnd'],2*float(reserve)+10.5)
            finally:
                if not task.done():task.cancel()
                await asyncio.gather(task,return_exceptions=True)
