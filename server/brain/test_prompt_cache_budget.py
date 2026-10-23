"""T5.40: HTTP giả + RuntimeFactory/Engine/SQLite thật, không giảm reserve vì cache."""
from dataclasses import replace
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

import httpx

from .config import load_config
from .costs import estimate
from .engine import BrainEngine
from .ledger import BudgetLedger
from .providers import ProviderError, Usage, request_body
from .runtime import RuntimeFactory
from .usage_estimation import request_input_bound, reserve_request
from .test_app_adapter import ROOT
from .test_providers import wire

MODEL='claude-haiku-5-5'
RATE={'quotaType':0,'input':1,'completion':5,'cacheRead':.25,'cacheWrite':1.25}
PRICING={'pricing_version':'offline-t540','groups':[
    {'name':'claude_code_max','models':[{'name':MODEL,**RATE}]},
    {'name':'claude_code','models':[{'name':'claude-haiku-4-5-20251001',**RATE}]}]}


class CacheBudgetTests(unittest.IsolatedAsyncioTestCase):
    async def one(self, enabled, usage, *, cap=20000):
        cfg=load_config(ROOT/'config/config.toml')
        cfg=replace(cfg,brain={**cfg.brain,'cache_system_prompt':enabled},
                    policy=replace(cfg.policy,hedge_enabled=False,max_output_tokens=240))
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as td:
            ledger=BudgetLedger(Path(td)/'ledger',cap_vnd=cap)
            factory=RuntimeFactory(cfg,PRICING,ledger=ledger,trace=lambda e:None)
            system=factory.catalog.get('viet-tai-lieu').system_prompt
            prompt='Viết lại câu mẫu.'
            observed=[]
            def reply(req):
                with ledger._connect() as conn:
                    pending=conn.execute("SELECT amount,status FROM requests WHERE status='reserved'").fetchall()
                self.assertEqual(len(pending),1)
                observed.append((json.loads(req.content),Decimal(pending[0][0])))
                return httpx.Response(200,headers={'content-type':'text/event-stream'},content=wire(
                    {'type':'message_start','message':{'usage':{
                        'input_tokens':usage.input_tokens,'output_tokens':0,
                        'cache_creation_input_tokens':usage.cache_write_tokens,
                        'cache_read_input_tokens':usage.cache_read_tokens}}},
                    {'type':'content_block_delta','delta':{'type':'text_delta','text':'Câu mẫu.'}},
                    {'type':'message_delta','usage':{'output_tokens':usage.output_tokens}},
                    {'type':'message_stop'}).getvalue())
            async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
                provider=factory.provider_factory(client=client,key_reader=lambda:'fixture-only')
                engine=BrainEngine(provider,ledger,factory.rates,cfg.policy,reserve_estimator=reserve_request)
                async def discard(_):pass
                error=None
                try:
                    await engine.generate(prompt,system=system,on_text=discard)
                except ProviderError as exc:
                    error=str(exc)
                finally:
                    await engine.wait_drained();await engine.aclose()
            return dict(observed=observed,snapshot=ledger.snapshot(),error=error,system=system,
                        prompt=prompt,requests=cfg.brain['model_requests'])

    async def test_off_miss_hit_keep_identical_full_reservation_then_settle_usage(self):
        runs=[]
        for enabled,usage in [(False,Usage(1412,20)),(True,Usage(900,20,0,512)),
                              (True,Usage(900,20,512,0)),(True,Usage(1412,20))]:
            with self.subTest(enabled=enabled,usage=usage):
                result=await self.one(enabled,usage)
                self.assertIsNone(result['error'])
                body,reserved=result['observed'][0]
                # Independent formula: full prompt bytes + envelope, full output ceiling,
                # all input charged at cacheWrite (highest), never cacheRead.
                bound=256+len(result['prompt'].encode())+len(result['system'].encode())
                expected=(Decimal(bound)*Decimal('1.25')+240*5)*Decimal(3250)/1000000
                self.assertEqual(reserved,expected)
                row=next(iter(result['snapshot']['requests'].values()))
                self.assertEqual(row['status'],'estimated')
                self.assertEqual(Decimal(str(row['vnd'])),Decimal(estimate(usage,RATE)['vnd']))
                self.assertNotIn('cache_control',json.dumps(body['messages']))
                if enabled:
                    self.assertEqual(json.dumps(body).count('cache_control'),1)
                else:
                    self.assertEqual(body,request_body('anthropic',MODEL,result['prompt'],
                        system=result['system'],max_tokens=240,model_requests=result['requests']))
                runs.append(result)
        self.assertEqual(len({r['observed'][0][1] for r in runs}),1)
        self.assertLess(runs[2]['snapshot']['total_vnd'],runs[1]['snapshot']['total_vnd'])

    async def test_possible_hit_never_allows_post_with_only_hit_budget(self):
        hit=Usage(900,20,512,0)
        hit_cost=Decimal(estimate(hit,RATE)['vnd'])
        for enabled in (False,True):
            with self.subTest(enabled=enabled):
                result=await self.one(enabled,hit,cap=hit_cost)
                self.assertEqual(result['error'],'budget_denied')
                self.assertEqual(result['observed'],[])
                self.assertEqual(result['snapshot']['requests'],{})

    def test_reserve_uses_highest_known_input_rate_not_assumed_hit(self):
        for rate in (RATE,{**RATE,'input':2},{**RATE,'cacheRead':3}):
            with self.subTest(rate=rate):
                bound=request_input_bound('q','system',None,())
                expected=(Decimal(bound)*Decimal(str(max(rate[k] for k in ('input','cacheWrite','cacheRead'))))
                          +240*5)*Decimal(3250)/1000000
                self.assertEqual(Decimal(reserve_request(rate,'q','system',None,(),240)),expected)
