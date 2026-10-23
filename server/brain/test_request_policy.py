"""T4.75: request không thinking/sampling, parser không đưa suy luận ra câu trả lời."""
import asyncio
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import tomllib
import unittest

import httpx

from server.brain.async_provider import AsyncProvider
from server.brain.config import ConfigError, parse_config
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.providers import Usage, parse_stream, request_body
from server.brain.request_policy import validate_model_requests
from server.brain.test_app_adapter import ROOT, PRICING
from server.brain.app_adapter import make_brain_factory
from server.brain.test_providers import wire
from server.brain.test_runtime import MODEL, RATES
from server.brain.testing_timers import ManualTimers
from server.brain.test_after_text_deadline import QueuedSSE, until

H55 = 'claude-haiku-5-5'
OPTIONS = {H55: {'thinking': {'type': 'disabled'}}}
PRIVATE_THINKING = 'fixture-private-thinking-not-for-output'


def events(thinking):
    result = [{'type':'message_start','message':{'usage':{'input_tokens':10,'output_tokens':1}}}]
    if thinking:
        result += [
            {'type':'content_block_start','index':0,'content_block':{'type':'thinking','thinking':''}},
            {'type':'content_block_delta','index':0,'delta':{'type':'thinking_delta','thinking':PRIVATE_THINKING}},
            {'type':'content_block_delta','index':0,'delta':{'type':'signature_delta','signature':'fixture-signature'}},
            {'type':'content_block_stop','index':0},
            {'type':'content_block_start','index':1,'content_block':{'type':'redacted_thinking','data':'fixture-redacted'}},
            {'type':'content_block_stop','index':1}]
    result += [
        {'type':'content_block_delta','index':2,'delta':{'type':'text_delta','text':'Câu trả lời.'}},
        {'type':'message_delta','usage':{'output_tokens':9}}, {'type':'message_stop'}]
    return result


class RequestPolicyTests(unittest.TestCase):
    def test_configured_55_disabled_and_45_body_unchanged(self):
        cfg = tomllib.loads((ROOT/'config/config.toml').read_text())
        table = cfg['brain']['model_requests']
        self.assertEqual(table, OPTIONS)
        self.assertEqual(cfg['brain']['policy']['light_model'], H55)
        kwargs = dict(system='fixture', image=b'fixture', max_tokens=60)
        body = request_body('anthropic', H55, 'fixture', model_requests=table, **kwargs)
        self.assertEqual(body['thinking'], {'type':'disabled'})
        self.assertTrue(body['stream']); self.assertEqual(body['max_tokens'],60)
        for key in ('temperature','top_p','top_k','output_config'): self.assertNotIn(key,body)
        self.assertEqual(request_body('anthropic',MODEL,'fixture',model_requests=table,**kwargs),
                         request_body('anthropic',MODEL,'fixture',**kwargs))
        body['thinking']['type']='fixture-mutated'
        self.assertEqual(table, OPTIONS)  # Không sửa config dùng chung giữa phiên.

    def test_sampling_unknown_options_and_effort_over_high_rejected(self):
        for key in ('temperature','top_p','top_k','model','messages','api_key'):
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate_model_requests({H55:{**OPTIONS[H55],key:1}})
        for effort in ('max','xhigh',True,{},None):
            with self.subTest(effort=effort),self.assertRaises(ValueError):
                validate_model_requests({H55:{**OPTIONS[H55],'output_config':{'effort':effort}}})
        for effort in ('low','medium','high'):
            body=request_body('anthropic',H55,'fixture',model_requests={H55:{
                **OPTIONS[H55],'output_config':{'effort':effort}}})
            self.assertEqual(body['output_config'],{'effort':effort})
        for bad in ({'type':'adaptive'},{'type':'enabled','budget_tokens':1000},{'type':'disabled','extra':1}):
            with self.subTest(thinking=bad),self.assertRaises(ValueError):
                validate_model_requests({H55:{'thinking':bad}})

    def test_missing_55_config_fails_before_key_or_http_and_old_config_45_still_loads(self):
        conf=tomllib.loads((ROOT/'config/config.toml').read_text())
        conf['brain'].pop('model_requests')
        conf['brain']['policy'].update(light_model=MODEL, light_hedge_model=MODEL)
        parse_config(conf,ROOT/'config/config.toml')
        conf['brain']['policy']['light_model']=H55
        with self.assertRaises(ConfigError):parse_config(conf,ROOT/'config/config.toml')
        with self.assertRaises(ValueError):request_body('anthropic',H55,'fixture')
        with self.assertRaises(ValueError):request_body('openai',H55,'fixture',model_requests=OPTIONS)
        for invalid in (None,[],{H55:{}},{H55:{'temperature':0}}):
            with self.subTest(invalid=invalid),self.assertRaises(ConfigError):
                data=deepcopy(conf);data['brain']['model_requests']=invalid
                parse_config(data,ROOT/'config/config.toml')

    def test_sync_parser_ignores_thinking_but_keeps_full_billed_usage(self):
        for thinking in (False,True):
            with self.subTest(thinking=thinking):
                parsed=list(parse_stream(wire(*events(thinking)),'anthropic'))
                self.assertEqual([e.text for e in parsed if e.kind=='text'],['Câu trả lời.'])
                self.assertEqual([e.usage for e in parsed if e.kind=='usage'][-1],Usage(10,9))
                self.assertEqual(parsed[-1].kind,'done')
                self.assertNotIn(PRIVATE_THINKING,repr(parsed))
                self.assertNotIn('fixture-signature',repr(parsed))


class AsyncThinkingTests(unittest.IsolatedAsyncioTestCase):
    async def test_runtime_adapter_passes_model_table_and_async_parser_both_stream_shapes(self):
        for thinking in (False,True):
            with self.subTest(thinking=thinking),tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
                conf=tomllib.loads((ROOT/'config/config.toml').read_text())
                ledger=BudgetLedger(Path(folder)/'ledger')
                factory=make_brain_factory(conf,pricing=PRICING,ledger=ledger,trace=lambda e:None)
                provider=factory.provider_factory()
                await provider.aclose()
                sent=[]
                def response(request):
                    sent.append(json.loads(request.content))
                    return httpx.Response(200,headers={'content-type':'text/event-stream'},
                                          content=wire(*events(thinking)).getvalue())
                async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
                    provider.client=client;provider.owns_client=False;provider.key_reader=lambda:'fixture'
                    parsed=[e async for e in provider.stream(H55,'fixture')]
                self.assertEqual(sent[0]['thinking'],{'type':'disabled'})
                self.assertEqual([e.text for e in parsed if e.kind=='text'],['Câu trả lời.'])
                self.assertEqual([e.usage for e in parsed if e.kind=='usage'][-1],Usage(10,9))
                self.assertNotIn(PRIVATE_THINKING,repr(parsed))

    async def test_thinking_does_not_select_winner_or_start_ttft(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            clock=ManualTimers();body=QueuedSSE();sent=asyncio.Event();trace=[];output=[]
            async def response(request):
                sent.set()
                return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=body)
            async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
                provider=AsyncProvider(client=client,key_reader=lambda:'fixture',model_requests=OPTIONS,
                                       timeout_factory=clock.timeout,monotonic=clock.monotonic)
                engine=BrainEngine(provider,BudgetLedger(Path(folder)/'ledger'),{H55:RATES[MODEL]},
                    replace(Policy(),light_model=H55,hedge_enabled=False),timers=clock,trace=trace.append)
                async def text(value):output.append(value)
                task=asyncio.create_task(engine.generate('fixture',on_text=text))
                try:
                    await sent.wait();clock.advance(2)
                    for event in events(True)[:-3]:body.send(event)
                    await until(lambda:body.queue.empty())
                    self.assertFalse(output)
                    self.assertFalse(any(e['type']=='attempt_selected' for e in trace))
                    clock.advance(3)
                    for event in events(True)[-3:]:body.send(event)
                    body.queue.put_nowait(None)
                    result=await task;await engine.wait_drained()
                    self.assertEqual(result.text,'Câu trả lời.')
                    end=next(e for e in trace if e['type']=='attempt_end')
                    self.assertEqual(end['ttft_ms'],5000)
                    self.assertEqual(end['usage']['output_tokens'],9)
                    self.assertNotIn(PRIVATE_THINKING,repr(trace))
                finally:
                    body.queue.put_nowait(None)
                    if not task.done():task.cancel()
                    await asyncio.gather(task,return_exceptions=True)
                    await engine.wait_drained()

    async def test_55_missing_options_does_not_read_key(self):
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda req: (_ for _ in ()).throw(AssertionError('no HTTP')))) as client:
            reader=lambda: (_ for _ in ()).throw(AssertionError('no key read'))
            provider=AsyncProvider(client=client,key_reader=reader)
            with self.assertRaises(ValueError):
                await anext(provider.stream(H55,'fixture'))
