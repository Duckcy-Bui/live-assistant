"""T4.78 offline: provider HTTPX/SSE thật, HTTP/key/usage giả, ledger/fence tạm."""
import asyncio
import base64
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
from PIL import Image

from server.brain.bench_t478 import (CASES, MODEL, SIZES, build_plan, execute, input_bound,
                                     canonical, jpeg, quick_check, sha, upper_cost)
from server.brain.costs import estimate
from server.brain.ledger import BudgetLedger
from server.brain.profiles import load_profiles
from server.brain.providers import Usage
from server.brain.test_providers import wire
from server.brain.test_runtime import RATES
from server.brain.test_app_adapter import ROOT


class Shop:
    def __init__(self, input_tokens=1000, fail=None, missing_usage=False):
        self.calls=[];self.posts=[];self.total=Decimal('5');self.input_tokens=input_tokens
        self.fail=fail;self.missing_usage=missing_usage
    async def __call__(self,request):
        self.calls.append((request.method,request.url.path))
        if request.method=='GET' and request.url.path=='/pricing':
            return httpx.Response(200,json={'pricing_version':'fixture-price','groups':[
                {'name':group,'models':[{'name':MODEL,**RATES[MODEL]}]} for group in ('claude_code','claude_code_max')]})
        if request.method=='GET' and request.url.path.endswith('/usage'):
            self.assert_key(request)
            return httpx.Response(200,json={'total_usage':str(self.total)})
        if request.method=='POST':
            self.assert_key(request);self.posts.append(json.loads(request.content))
            if self.fail:return httpx.Response(self.fail,content=b'fixture-private-upstream-error')
            events=[]
            if not self.missing_usage:
                events.append({'type':'message_start','message':{'usage':{'input_tokens':self.input_tokens,'output_tokens':0}}})
            events.append({'type':'content_block_delta','delta':{'type':'text_delta','text':'Câu fixture: mẫu, Sổ tay, 30 lượt, 2 lỗi.'}})
            if not self.missing_usage:
                events.append({'type':'message_delta','usage':{'output_tokens':50}})
            events.append({'type':'message_stop'})
            self.total+=Decimal(estimate(Usage(self.input_tokens,50),RATES[MODEL])['credit_usd'])*100
            return httpx.Response(200,headers={'content-type':'text/event-stream'},content=wire(*events).getvalue())
        raise AssertionError('unexpected request')
    def assert_key(self,request):
        assert request.headers['authorization']=='Bearer fixture-key-not-real'


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.plan,cls.images,cls.config=build_plan(ROOT)
    def test_matrix_profiles_exact_prompts_and_dimensions(self):
        self.assertEqual(len(self.plan['rows']),24)
        self.assertEqual(Counter((r['case'],r['variant']) for r in self.plan['rows']),
                         Counter({(c,v):3 for c in CASES for v in SIZES}))
        cases=json.loads((self.config.root/'tests/fixtures/g2/cases.json').read_text())['guidance']
        catalog=load_profiles(self.config.root/'profiles')
        for row in self.plan['rows']:
            case=next(c for c in cases if c['id']==row['case'])
            self.assertEqual(row['prompt'],case['question'])
            self.assertEqual(row['system'],catalog.get(case['profile']).system_prompt)
            self.assertEqual(row['history'],[]);self.assertIsNone(row['frame_hint'])
            with Image.open(BytesIO(self.images[row['case'],row['variant']])) as image:
                self.assertEqual(image.size,SIZES[row['variant']])
                self.assertEqual(image.format,'JPEG')
        self.assertEqual([r['variant'] for r in self.plan['rows'][8:10]],['b','a'])
    def test_jpeg_exact_pillow_recipe_and_reserve_larger_for_b(self):
        for cid in CASES:
            row=next(r for r in self.plan['rows'] if r['case']==cid)
            path=self.config.root/'tests/fixtures/g2'/row['image']
            for variant in SIZES:
                with Image.open(path) as source:
                    im=source.convert('RGB')
                    if variant=='b':im=im.resize((1456,819),Image.Resampling.LANCZOS)
                    out=BytesIO();im.save(out,'JPEG',quality=90)
                self.assertEqual(self.images[cid,variant],out.getvalue())
        a,b=self.plan['rows'][:2]
        self.assertGreater(input_bound(b),input_bound(a))
        self.assertGreater(Decimal(upper_cost(b,RATES[MODEL],160,3250)),Decimal(upper_cost(a,RATES[MODEL],160,3250)))
    def test_quick_check_keeps_accents_and_does_not_claim_semantic_pass(self):
        self.assertFalse(quick_check('mầu / Số tay',['mẫu','Sổ tay'])['all_found'])
        self.assertTrue(quick_check('  MẪU\n SỔ TAY ',['mẫu','Sổ tay'])['all_found'])
        result=quick_check('Có 2 lượt bị lỗi.',['2 lỗi'])
        self.assertFalse(result['all_found']);self.assertTrue(result['manual_review_required'])
    def test_plan_does_not_read_any_key_or_open_http(self):
        original=Path.read_text
        def read(path,*a,**kw):
            if '.config/shopaikey' in str(path):raise AssertionError('no key')
            return original(path,*a,**kw)
        with patch.object(Path,'read_text',read),patch('httpx.AsyncClient',side_effect=AssertionError('no HTTP')):
            plan,_,_=build_plan(ROOT)
        self.assertEqual(plan['requests'],24)


class RunTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'server/brain');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.plan,self.images,self.config=build_plan(ROOT)
        # Plan thí nghiệm T4.78 ghi160; config sản phẩm đã tăng240 ở T4.103.
        # Chỉ pin fixture và ký lại plan giả, không sửa runner/plan/kết quả lịch sử.
        self.plan['max_tokens']=160
        unsigned={k:v for k,v in self.plan.items() if k!='plan_sha256'}
        self.plan['plan_sha256']=sha(canonical(unsigned))
        self.ledger=BudgetLedger(self.root/'ledger')
    async def run_fixture(self,shop,**kw):
        return await execute(self.plan,self.images,self.config,go_ref='OFFLINE-TEST-NOT-GO',
            expected_plan=self.plan['plan_sha256'],output=self.root/'result.json',fence=self.root/'fence.json',
            transport=httpx.MockTransport(shop),key_reader=lambda:'fixture-key-not-real',ledger=self.ledger,**kw)
    async def test_24_real_provider_requests_usage_and_exact_bodies(self):
        shop=Shop();result=await self.run_fixture(shop)
        self.assertEqual(result['state'],'complete');self.assertEqual(result['post_count'],24)
        self.assertEqual(len(shop.posts),24)
        self.assertEqual(Counter(shop.calls),Counter({('GET','/pricing'):1,('GET','/v1/dashboard/billing/usage'):2,('POST','/v1/messages'):24}))
        for sent,spec,row in zip(shop.posts,self.plan['rows'],result['rows']):
            self.assertEqual(sent['model'],MODEL);self.assertTrue(sent['stream'])
            self.assertEqual(sent['system'],spec['system']);self.assertEqual(sent['max_tokens'],160)
            self.assertEqual(len(sent['messages']),1)
            self.assertEqual(sent['messages'][0]['content'][-1]['text'],spec['prompt'])
            image=sent['messages'][0]['content'][0]['source']
            self.assertEqual(sha(base64.b64decode(image['data'])),spec['jpeg_sha256'])
            self.assertEqual(row['usage']['input_tokens'],1000)
            self.assertEqual(row['answer'],'Câu fixture: mẫu, Sổ tay, 30 lượt, 2 lỗi.')
            self.assertEqual(row['cost_status'],'estimated');self.assertGreaterEqual(row['header_ms'],0)
            self.assertIsNotNone(row['ttft_ms']);self.assertIsNotNone(row['elapsed_ms'])
        self.assertEqual(Decimal(result['ledger_vnd']),Decimal('97.5'))
        self.assertEqual(Decimal(result['ledger_minus_shop_vnd']),0)
        self.assertEqual(Decimal(result['unknown_vnd']),0)
        self.assertEqual(len(result['summary']),8)
        saved=(self.root/'result.json').read_text()
        self.assertNotIn('fixture-key-not-real',saved)
    async def test_saved_plan_token_limit_wins_over_runtime_config(self):
        self.config=replace(self.config,policy=replace(self.config.policy,max_output_tokens=512))
        shop=Shop(fail=503)  # một POST giả đủ kiểm body, không retry
        result=await self.run_fixture(shop)
        self.assertEqual(result['post_count'],1)
        self.assertEqual(shop.posts[0]['max_tokens'],160)
        self.assertEqual(result['plan']['max_tokens'],160)
        self.assertEqual(self.config.policy.max_output_tokens,512)

    async def test_fence_blocks_second_run_even_with_different_output(self):
        shop=Shop();await self.run_fixture(shop)
        count=len(shop.calls)
        with self.assertRaises(FileExistsError):
            await execute(self.plan,self.images,self.config,go_ref='OFFLINE-TEST-SECOND',
                expected_plan=self.plan['plan_sha256'],output=self.root/'other.json',fence=self.root/'fence.json',
                transport=httpx.MockTransport(shop),key_reader=lambda:'fixture-key-not-real',ledger=self.ledger)
        self.assertEqual(len(shop.calls),count)
    async def test_bad_plan_or_no_go_never_networks(self):
        for go,digest in (('',self.plan['plan_sha256']),('offline','wrong')):
            with self.subTest(go=go),self.assertRaises(ValueError):
                await execute(self.plan,self.images,self.config,go_ref=go,expected_plan=digest,
                    output=self.root/'result.json',fence=self.root/'fence.json',
                    transport=httpx.MockTransport(lambda request:(_ for _ in ()).throw(AssertionError('no HTTP'))))
        self.assertFalse((self.root/'fence.json').exists())
    async def test_cap_300_stops_before_next_reservation(self):
        result=await self.run_fixture(Shop(input_tokens=5000))
        self.assertEqual(result['state'],'budget_denied')
        self.assertLess(result['post_count'],24);self.assertGreater(result['post_count'],0)
        self.assertLessEqual(Decimal(result['ledger_vnd']),300)
        self.assertEqual(len(result['rows']),result['post_count'])
        nextrow=self.plan['rows'][result['stopped_before_ordinal']-1]
        self.assertGreater(Decimal(result['ledger_vnd'])+Decimal(upper_cost(nextrow,RATES[MODEL],160,3250)),300)
    async def test_503_stops_no_retry_keeps_unknown_and_after_snapshot(self):
        shop=Shop(fail=503);result=await self.run_fixture(shop)
        self.assertEqual(result['state'],'stopped_after_error');self.assertEqual(result['post_count'],1)
        self.assertEqual(result['rows'][0]['outcome'],'http_503')
        self.assertEqual(result['rows'][0]['cost_status'],'unknown')
        self.assertEqual(Decimal(result['unknown_vnd']),Decimal(result['rows'][0]['reserved_vnd']))
        self.assertEqual(Decimal(result['shop_delta_vnd']),0)
        self.assertNotIn('fixture-private-upstream-error',(self.root/'result.json').read_text())
        self.assertIsNotNone(result['shop_after'])
    async def test_missing_usage_is_unknown_not_free_and_stops(self):
        result=await self.run_fixture(Shop(missing_usage=True))
        self.assertEqual(result['post_count'],1)
        self.assertEqual(result['state'],'stopped_after_error')
        self.assertIsNone(result['rows'][0]['usage'])
        self.assertGreater(Decimal(result['unknown_vnd']),0)

    async def test_daily_ledger_cap_also_blocks_admission(self):
        self.assertTrue(await self.ledger.reserve('other-fixture-request',19999))
        result=await self.run_fixture(Shop())
        self.assertEqual(result['state'],'budget_denied')
        self.assertEqual(result['post_count'],0)
        self.assertEqual(result['ledger_vnd'],'0')

    async def test_active_deadline_drains_to_eof_without_cancel_or_retry(self):
        shop=Shop();calls=[]
        async def waiter(task,seconds):
            calls.append(seconds)
            if len(calls)==1:raise TimeoutError()  # deadline giả, không sleep giờ thật
            await asyncio.shield(task)
        result=await self.run_fixture(shop,wait_for_completion=waiter)
        self.assertEqual(result['state'],'complete')
        self.assertEqual(result['post_count'],24)
        self.assertIn('drain_started_at',result['rows'][0])
        self.assertEqual(calls[:2],[30,90])
        self.assertEqual(result['rows'][0]['cost_status'],'estimated')
        self.assertEqual(Decimal(result['unknown_vnd']),0)

    async def test_drain_cap_forces_close_unknown_then_stops(self):
        shop=Shop();opened=asyncio.Event();closed=[]
        class HungBody(httpx.AsyncByteStream):
            async def __aiter__(self):
                opened.set()
                await asyncio.Future()
                yield b''
            async def aclose(self):closed.append(True)
        async def response(request):
            if request.method=='POST':
                shop.calls.append((request.method,request.url.path))
                shop.posts.append(json.loads(request.content))
                return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=HungBody())
            return await shop(request)
        async def waiter(task,seconds):
            await opened.wait();raise TimeoutError()  # trần active rồi trần drain giả
        result=await self.run_fixture(response,wait_for_completion=waiter)
        self.assertEqual(result['post_count'],1)
        self.assertEqual(result['rows'][0]['outcome'],'drain_90s')
        self.assertEqual(result['rows'][0]['warning']['reason'],'drain_90s')
        self.assertEqual(result['rows'][0]['cost_status'],'unknown')
        self.assertEqual(closed,[True])
        self.assertIsNotNone(result['shop_after'])
