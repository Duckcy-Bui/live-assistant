"""Plan/probe T5.40: HTTP/key giả; ledger/fence trong thư mục tạm dự án."""
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import httpx
from server.brain.probe_t540 import build_plan, execute, MODEL
from server.brain.ledger import BudgetLedger
from server.brain.costs import estimate
from server.brain.providers import Usage
from server.brain.test_providers import wire
from server.brain.test_app_adapter import ROOT

RATE={'name':MODEL,'quotaType':0,'input':1,'completion':5,'cacheRead':.25,'cacheWrite':1.25}
class Shop:
    def __init__(self,fail=False):self.posts=[];self.total=Decimal(0);self.fail=fail
    async def __call__(self,req):
        if req.url.path=='/pricing':
            return httpx.Response(200,json={'groups':[{'name':'claude_code_max','models':[RATE]}]})
        if req.method=='GET':return httpx.Response(200,json={'total_usage':str(self.total)})
        self.posts.append(json.loads(req.content))
        if self.fail:return httpx.Response(503,content=b'fixture error')
        read,write=(0,512) if len(self.posts)==1 else (512,0)
        self.total+=Decimal(estimate(Usage(900,20,read,write),RATE)['credit_usd'])*100
        return httpx.Response(200,headers={'content-type':'text/event-stream'},content=wire(
            {'type':'message_start','message':{'usage':{'input_tokens':900,'output_tokens':0,
             'cache_creation_input_tokens':write,'cache_read_input_tokens':read}}},
            {'type':'content_block_delta','delta':{'type':'text_delta','text':'Câu fixture.'}},
            {'type':'message_delta','usage':{'output_tokens':20}},{'type':'message_stop'}).getvalue())

async def no_sleep(_):pass

class ProbeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'server/brain');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        with patch('server.brain.async_provider.read_shop_key',side_effect=AssertionError('key')):
            self.plan,self.images,self.cfg=build_plan(ROOT)
        self.ledger=BudgetLedger(self.root/'ledger')
    async def run_probe(self,shop,**kwargs):
        return await execute(self.plan,self.images,self.cfg,go_ref='OFFLINE-NOT-GO',
            expected_plan=self.plan['plan_sha256'],max_run_vnd=60,output=self.root/'result.json',
            fence=self.root/'fence',ledger=self.ledger,transport=httpx.MockTransport(shop),
            key_reader=lambda:'fixture',sleep=no_sleep,**kwargs)
    async def test_plan_labels_prefix_estimate_without_claiming_eligibility(self):
        import math
        m=self.plan['prefix_measurement']
        self.assertEqual(m['utf8_bytes'],len(self.plan['system'].encode('utf-8')))
        self.assertEqual(m['estimated_tokens'],math.ceil(m['utf8_bytes']/3))
        self.assertEqual(m['method'],'ceil_utf8_bytes_div3_not_tokenizer')
        self.assertIsNone(m['actual_tokens'])
        self.assertIsNone(m['cache_eligible_confirmed'])
        self.assertEqual(m['documented_min_tokens'],512)

    async def test_three_sequential_requests_prefix_reads_and_exact_cost(self):
        shop=Shop();result=await self.run_probe(shop)
        self.assertEqual((result['state'],result['post_count']),('complete',3))
        self.assertEqual(len(shop.posts),3)
        self.assertEqual(shop.posts[0],shop.posts[1])
        self.assertNotEqual(shop.posts[1]['messages'],shop.posts[2]['messages'])
        self.assertEqual(shop.posts[1]['system'],shop.posts[2]['system'])
        self.assertTrue(all(p['max_tokens']==60 and p['stream'] for p in shop.posts))
        self.assertEqual([r['attempt']['usage']['cache_read_tokens'] for r in result['rows']],[0,512,512])
        self.assertEqual(Decimal(result['ledger_vnd']),Decimal(result['shop_delta_vnd']))
        self.assertLess(sum(map(Decimal,result['reserve_each_vnd'])),60)
        with self.assertRaises(FileExistsError):await self.run_probe(shop)
        self.assertEqual(len(shop.posts),3)
    async def test_http503_stops_after_one_and_does_not_retry(self):
        shop=Shop(fail=True);result=await self.run_probe(shop)
        self.assertEqual(result['state'],'stopped_after_error_or_unknown')
        self.assertEqual(len(shop.posts),1)
        self.assertEqual(result['rows'][0]['http_status'],503)
    async def test_bad_go_hash_cap_prevents_any_network(self):
        for go,digest,cap in (('',self.plan['plan_sha256'],60),('offline','bad',60),
                             ('offline',self.plan['plan_sha256'],61)):
            with self.subTest(go=go,cap=cap),self.assertRaises(ValueError):
                await execute(self.plan,self.images,self.cfg,go_ref=go,expected_plan=digest,max_run_vnd=cap,
                    fence=self.root/'fence',output=self.root/'result.json',ledger=self.ledger,
                    transport=httpx.MockTransport(lambda req:self.fail('network forbidden')))
        self.assertFalse((self.root/'fence').exists())
