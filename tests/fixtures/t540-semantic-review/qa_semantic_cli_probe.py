"""QA 9e9ad874: đi qua nhánh non-Mock với transport/key giả; tuyệt đối không socket/key thật."""
from dataclasses import replace
from pathlib import Path
import json
import unittest
from unittest.mock import patch
import httpx
from server.brain import probe_t540 as probe
from server.brain import t540_guards as guards
from server.brain import test_probe_t540 as fixtures
from server.brain import test_t540_approval as approvals

class Wire(httpx.AsyncBaseTransport):
    def __init__(self,shop,change=None):self.shop=shop;self.change=change;self.seen=[]
    async def handle_async_request(self,request):
        self.seen.append((request.method,request.url.path))
        response=await self.shop(request)
        if self.change is not None:return self.change(request,response)
        return response
    async def aclose(self):pass

class SemanticCliReview(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixtures.ProbeTests.asyncSetUp
    grant=approvals.GoTests.grant
    def kwargs(self,approval):
        return dict(plan=self.plan,images=self.images,cfg=replace(self.cfg,main_root=approval.main_root),
                    go_ref='OFFLINE-NOT-GO',expected_plan=self.plan['plan_sha256'],max_run_vnd=60,
                    output=self.root/'qa-result.json',fence=self.root/'qa-fence',slot_path=self.root/'qa-slot',
                    ledger=self.ledger,clean_before=True,sleep=fixtures.no_sleep,approval=approval)
    async def live_fake(self,wire,approval,**extra):
        calls=[]
        class FakePinnedKey:
            def __init__(self,slot):self.slot=slot
            def __call__(self):self.slot.require();calls.append('read_fixture');return 'QA_FIXTURE_NEVER_REAL_KEY'
        kwargs=self.kwargs(approval);kwargs.update(extra)
        with patch.object(probe,'PinnedKey',FakePinnedKey):
            result=await probe.execute(**kwargs,transport=wire)
        self.assertNotIn('QA_FIXTURE_NEVER_REAL_KEY',json.dumps(result))
        return result,calls
    async def test_enabled_missing_go_nonmock_never_opens_ledger_key_or_http(self):
        self.assertIs(guards.LIVE_PROBE_ENABLED,True)
        for transport in (None,Wire(fixtures.Shop())):
            with self.subTest(transport=type(transport).__name__), \
                 patch.object(probe,'BudgetLedger',side_effect=AssertionError('ledger')), \
                 patch.object(probe,'PinnedKey',side_effect=AssertionError('key')), \
                 patch.object(probe.httpx,'AsyncClient',side_effect=AssertionError('HTTP')):
                with self.assertRaisesRegex(ValueError,'GO_file_required'):
                    await probe.execute(self.plan,self.images,self.cfg,go_ref='text-only',
                        expected_plan=self.plan['plan_sha256'],max_run_vnd=60,transport=transport)
        self.assertFalse((self.root/'qa-slot').exists())
    async def test_live_authority_reader_cap_and_plan_rejected_before_io(self):
        approval=self.grant()
        cases=[dict(cfg=self.cfg),dict(key_reader=lambda:'fake-injected'),
               dict(max_run_vnd=61),dict(expected_plan='0'*64),dict(go_ref='wrong-ref')]
        for change in cases:
            opts=self.kwargs(approval);opts.update(change)
            with self.subTest(change=tuple(change)), \
                 patch.object(probe,'PinnedKey',side_effect=AssertionError('key')), \
                 patch.object(probe.httpx,'AsyncClient',side_effect=AssertionError('HTTP')):
                with self.assertRaises(ValueError):await probe.execute(**opts)
        self.assertFalse((self.root/'qa-fence').exists())
    async def test_nonmock_approved_path_is_three_posts_and_cleanup_clean(self):
        approval=self.grant();wire=Wire(fixtures.Shop())
        result,calls=await self.live_fake(wire,approval)
        self.assertFalse(result['offline_fixture']) # nhánh production, transport vẫn GIẢ, không I/O thật
        self.assertEqual((result['state'],result['post_count']),('complete',3))
        self.assertEqual(sum(m=='POST' for m,p in wire.seen),3)
        self.assertTrue(calls);self.assertTrue(result['slot_released'])
        self.assertEqual(result['cleanup']['pending_ids'],[])
        self.assertEqual(result['cleanup']['reserved_count'],0)
        self.assertEqual([v['offset_s'] for v in result['financial_finalization']['snapshots']],[0,30,120])
    async def test_revocation_after_pricing_stops_before_key_or_post(self):
        approval=self.grant()
        def change(req,res):
            if req.url.path=='/pricing':
                p=approval.main_root/'status/lead-checks.md';p.write_text(p.read_text()+'T5.40 REVOKE-SHA256: '+approval.sha256+'\n')
            return res
        wire=Wire(fixtures.Shop(),change)
        result,calls=await self.live_fake(wire,approval)
        self.assertEqual(wire.seen,[('GET','/pricing')]);self.assertEqual(calls,[])
        self.assertEqual(result['post_count'],0);self.assertEqual(self.ledger.snapshot()['requests'],{})
        self.assertTrue(result['slot_released'])
    async def test_revocation_after_first_post_drain_and_money_remain(self):
        approval=self.grant()
        def change(req,res):
            if req.method=='POST':
                p=approval.main_root/'status/lead-checks.md';p.write_text(p.read_text()+'T5.40 REVOKE-SHA256: '+approval.sha256+'\n')
            return res
        wire=Wire(fixtures.Shop(),change)
        result,calls=await self.live_fake(wire,approval)
        self.assertEqual(result['post_count'],1);self.assertEqual(len(wire.seen),3) # pricing/baseline/POST
        rows=list(self.ledger.snapshot()['requests'].values())
        self.assertEqual(len(rows),1);self.assertIn(rows[0]['status'],('estimated','final'))
        self.assertGreater(float(rows[0]['vnd']),0)
        self.assertTrue(result['slot_released']);self.assertEqual(result['cleanup']['pending_ids'],[])
        self.assertNotEqual(result['state'],'complete')
    async def test_upper_sum75_rejected_before_key_usage_or_post(self):
        approval=self.grant();wire=Wire(fixtures.Shop())
        with patch.object(probe,'reserve_request',return_value='25'):
            result,calls=await self.live_fake(wire,approval)
        self.assertEqual(result['state'],'blocked_reserve_over_cap')
        self.assertEqual((result['post_count'],calls),(0,[]))
        self.assertEqual(wire.seen,[('GET','/pricing')]);self.assertEqual(self.ledger.snapshot()['requests'],{})
    async def test_presentation_change_nonmock_is_accepted_with_raw_provenance(self):
        approval=self.grant()
        def change(req,res):
            return httpx.Response(200,content=res.content+b'\n') if req.url.path=='/pricing' else res
        wire=Wire(fixtures.Shop(),change)
        result,calls=await self.live_fake(wire,approval)
        self.assertEqual(result['state'],'complete');self.assertEqual(result['post_count'],3)
        self.assertTrue(calls);self.assertTrue(result['slot_released'])
        self.assertNotEqual(result['pricing_sha256'],self.plan['pricing_sha256'])
        self.assertEqual(result['pricing_binding_sha256'],self.plan['pricing_binding_sha256'])

    async def test_selected_price_and_float_precision_nonmock_block_before_key(self):
        import copy
        approval=self.grant()
        bodies=[]
        for field in ('input','completion','cacheRead','cacheWrite','price'):
            doc=copy.deepcopy(fixtures.PRICING);doc['groups'][0]['models'][0][field]+=0.125
            bodies.append(json.dumps(doc).encode())
        bodies.append(fixtures.PRICING_BYTES.replace(b'"input":1',b'"input":1.000000000000000000001'))
        for i,body in enumerate(bodies):
            def change(req,res):return httpx.Response(200,content=body) if req.url.path=='/pricing' else res
            wire=Wire(fixtures.Shop(),change)
            with self.subTest(i=i), patch.object(probe,'resolve_model_rates',side_effect=AssertionError('rates before binding')):
                result,calls=await self.live_fake(wire,approval,fence=self.root/f'f-{i}',output=self.root/f'o-{i}')
            self.assertEqual((result['state'],result['post_count'],calls),('blocked_pricing_changed',0,[]))
            self.assertEqual(wire.seen,[('GET','/pricing')]);self.assertEqual(self.ledger.snapshot()['requests'],{})
            self.assertTrue(result['slot_released'])
    async def test_ratio_two_is_pinned_without_double_charging(self):
        import copy
        doc=copy.deepcopy(fixtures.PRICING);doc['groups'][0]['ratio']=2
        body=json.dumps(doc).encode();self.pricing_file.write_bytes(body)
        self.plan,self.images,self.cfg=probe.build_plan(fixtures.ROOT,pricing_file=self.pricing_file)
        approval=self.grant()
        def change(req,res):return httpx.Response(200,content=body) if req.url.path=='/pricing' else res
        result,calls=await self.live_fake(Wire(fixtures.Shop(),change),approval)
        self.assertEqual(result['state'],'complete');self.assertEqual(result['post_count'],3)
        self.assertEqual(result['pricing_binding']['group']['ratio'],'2')
        self.assertEqual(result['rate']['input'],1);self.assertEqual(result['rate']['completion'],5)
        self.assertEqual(result['ledger_vnd'],result['shop_delta_vnd'])

if __name__=='__main__':unittest.main()
