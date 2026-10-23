"""T5.40: prefix ổn định, phần động sau breakpoint; không key/API."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import httpx
from server.brain.providers import request_body, Usage
from server.brain.async_provider import AsyncProvider
from server.brain.config import load_config, parse_config, ConfigError
from server.brain.runtime import RuntimeFactory
from server.brain.ledger import BudgetLedger
from server.brain.test_app_adapter import ROOT, PRICING
from server.brain.test_request_policy import H55, OPTIONS
from server.brain.test_providers import wire

class CacheBodyTests(unittest.TestCase):
    def test_exact_prefix_single_breakpoint_and_dynamic_suffix_after_it(self):
        prefix='System ổn định.\n\nHồ sơ tài liệu.'
        suffix='\n\nNhìn đang tạm dừng. Không có ảnh hiện tại.'
        body=request_body('anthropic',H55,'Câu hỏi mới',system=prefix+suffix,image=b'fixture',
                          model_requests=OPTIONS,system_cache_prefix=prefix)
        self.assertEqual(body['system'],[
            {'type':'text','text':prefix,'cache_control':{'type':'ephemeral','ttl':'5m'}},
            {'type':'text','text':suffix}])
        self.assertEqual(''.join(b['text'] for b in body['system']),prefix+suffix)
        self.assertNotIn('cache_control',body)
        self.assertNotIn('cache_control',json.dumps(body['messages']))
        self.assertEqual(body['thinking'],{'type':'disabled'})
        self.assertEqual(json.dumps(body).count('cache_control'),1)
        self.assertEqual(body['messages'][0]['content'][0]['type'],'image')
    def test_invalid_prefix_and_openai_rejected(self):
        for prefix in ('',True,'other','system extra','sys'):
            with self.subTest(prefix=prefix),self.assertRaises(ValueError):
                request_body('anthropic','claude-fixture','q',system='system',system_cache_prefix=prefix)
        with self.assertRaises(ValueError):
            request_body('openai','fixture','q',system='system',system_cache_prefix='system')
    def test_off_preserves_old_body_and_schema_boolean_only(self):
        body=request_body('anthropic',H55,'q',system='system',model_requests=OPTIONS)
        self.assertEqual(body['system'],'system');self.assertNotIn('cache_control',json.dumps(body))
        path=ROOT/'config/config.toml';raw=tomllib.loads(path.read_text())
        self.assertFalse(load_config(path).brain['cache_system_prompt'])
        for value in (0,1,'true',None):
            with self.subTest(value=value),self.assertRaises(ConfigError):
                data=deepcopy(raw);data['brain']['cache_system_prompt']=value;parse_config(data,path)

class CacheProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_longest_exact_profile_boundary_no_accidental_prefix(self):
        seen=[]
        def reply(req):
            seen.append(json.loads(req.content))
            return httpx.Response(200,headers={'content-type':'text/event-stream'},
                content=wire({'type':'message_stop'}).getvalue())
        short='System';long=short+'\n\nHồ sơ'
        async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
            provider=AsyncProvider(client=client,key_reader=lambda:'fixture',
                                   system_cache_prefixes=(short,long),model_requests=OPTIONS)
            for system in (long+'\n\nThiếu ảnh.',short+'X',long):
                async for _ in provider.stream(H55,'q',system=system):pass
        self.assertEqual(seen[0]['system'][0]['text'],long)
        self.assertEqual(seen[0]['system'][1]['text'],'\n\nThiếu ảnh.')
        self.assertEqual(seen[1]['system'],short+'X')
        self.assertEqual(len(seen[2]['system']),1)

    async def test_real_http_body_prefix_survives_image_question_history_and_guard_changes(self):
        seen=[]
        def reply(req):
            seen.append(json.loads(req.content))
            return httpx.Response(200,headers={'content-type':'text/event-stream'},content=wire(
                {'type':'message_start','message':{'usage':{'input_tokens':700,'output_tokens':0,
                 'cache_creation_input_tokens':0,'cache_read_input_tokens':600}}},
                {'type':'message_delta','usage':{'output_tokens':10}}, {'type':'message_stop'}).getvalue())
        cfg=load_config(ROOT/'config/config.toml')
        cfg=replace(cfg,brain={**cfg.brain,'cache_system_prompt':True})
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            factory=RuntimeFactory(cfg,PRICING,ledger=BudgetLedger(Path(folder)/'ledger'),trace=lambda e:None)
            provider=factory.provider_factory()
            await provider.client.aclose()
            async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
                provider.client=client;provider.owns_client=False;provider.key_reader=lambda:'fixture'
                profile=factory.catalog.get('viet-tai-lieu').system_prompt
                cases=[(profile,b'A','q1',()),(profile,b'B','q2',({'role':'user','content':'old'},)),
                       (profile+'\n\nKhông có ảnh hiện tại.',None,'q3',())]
                for system,image,prompt,history in cases:
                    events=[e async for e in provider.stream(H55,prompt,system=system,image=image,history=history)]
                    self.assertEqual([e.usage for e in events if e.kind=='usage'][-1],Usage(700,10,600,0))
                for body in seen:
                    self.assertEqual(body['system'][0]['text'],profile)
                    self.assertEqual(json.dumps(body).count('cache_control'),1)
                    self.assertNotIn('cache_control',json.dumps(body['messages']))
                self.assertEqual(seen[0]['system'][0],seen[1]['system'][0])
                self.assertEqual(seen[1]['system'][0],seen[2]['system'][0])
                self.assertNotIn('cache_control',seen[2]['system'][1])
                self.assertNotIn('image',json.dumps(seen[2]['messages']))
                other=factory.catalog.get('code').system_prompt
                async for _ in provider.stream(H55,'q',system=other):pass
                self.assertNotEqual(seen[-1]['system'][0],seen[0]['system'][0])
                # Unknown/mutated prefix must bypass cache, never guess a breakpoint.
                it=provider.stream(H55,'q',system='unrecognized system')
                async for _ in it:pass
                self.assertEqual(seen[-1]['system'],'unrecognized system')
