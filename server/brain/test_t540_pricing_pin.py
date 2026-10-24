"""T5.40 giá ghim: chỉ MockTransport/key giả, không GET/key thật."""
import copy
import json
import unittest
from unittest.mock import patch

import httpx
from server.brain import probe_t540 as probe
from . import test_probe_t540 as fixtures
from . import test_t540_approval as approvals


class PricingPinTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixtures.ProbeTests.asyncSetUp
    run_probe=fixtures.ProbeTests.run_probe
    grant=approvals.GoTests.grant

    async def test_plan_pins_exact_snapshot_bytes_and_changes_plan_digest(self):
        self.assertEqual(self.plan['pricing_sha256'],probe.sha(fixtures.PRICING_BYTES))
        self.pricing_file.write_bytes(fixtures.PRICING_BYTES+b'\n')
        other,_,_=probe.build_plan(fixtures.ROOT,pricing_file=self.pricing_file)
        self.assertEqual(other['pricing_sha256'],probe.sha(fixtures.PRICING_BYTES+b'\n'))
        self.assertNotEqual(other['plan_sha256'],self.plan['plan_sha256'])

    async def test_changed_price_same_version_or_only_whitespace_blocks_before_preflight(self):
        changed=copy.deepcopy(fixtures.PRICING)
        changed['groups'][0]['models'][0]['input']=0.5 # rẻ hơn cũng không tự chấp nhận
        bodies=[json.dumps(changed).encode(),fixtures.PRICING_BYTES+b'\n',b'not JSON']
        for n,body in enumerate(bodies):
            seen=[]
            async def wire(req):
                seen.append((req.method,req.url.path))
                return httpx.Response(200,content=body)
            with self.subTest(case=n), \
                 patch.object(probe,'resolve_model_rates',side_effect=AssertionError('preflight')), \
                 patch.object(probe,'reserve_request',side_effect=AssertionError('reserve bound')):
                # Fence mỗi ca khác; không xóa/chạy lại fence đã dùng.
                result=await probe.execute(self.plan,self.images,self.cfg,go_ref='OFFLINE-NOT-GO',
                    expected_plan=self.plan['plan_sha256'],max_run_vnd=60,
                    output=self.root/f'result-{n}.json',fence=self.root/f'fence-{n}',
                    transport=httpx.MockTransport(wire),ledger=self.ledger,
                    key_reader=lambda:self.fail('key before pricing accepted'),
                    slot_path=self.root/'api-slot',clean_before=True,sleep=fixtures.no_sleep)
            self.assertEqual(seen,[('GET','/pricing')])
            self.assertEqual(result['state'],'blocked_pricing_changed')
            self.assertEqual(result['post_count'],0)
            self.assertEqual(result['pricing_sha256'],probe.sha(body))
            self.assertTrue(result['slot_released'])
            self.assertNotIn('reserve_each_vnd',result)
            self.assertNotIn('shop_before',result)
            self.assertEqual(self.ledger.snapshot()['requests'],{})
            self.assertTrue((self.root/f'fence-{n}').exists())

    async def test_missing_bad_or_nonstring_sha_blocks_before_any_io(self):
        for digest in (None,'','g'*64,'a'*63,True,42):
            plan=copy.deepcopy(self.plan)
            if digest is None:plan.pop('pricing_sha256')
            else:plan['pricing_sha256']=digest
            plan['plan_sha256']=probe.sha(probe.canonical({k:v for k,v in plan.items() if k!='plan_sha256'}))
            with self.subTest(digest=digest),self.assertRaisesRegex(ValueError,'pricing_sha256_required'):
                await probe.execute(plan,self.images,self.cfg,go_ref='fixture',expected_plan=plan['plan_sha256'],
                    max_run_vnd=60,transport=httpx.MockTransport(lambda r:self.fail('HTTP')),
                    key_reader=lambda:self.fail('key'),ledger=self.ledger,slot_path=self.root/'api-slot')
        self.assertFalse((self.root/'api-slot').exists())

    async def test_edit_pin_without_new_plan_hash_blocks(self):
        self.plan['pricing_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'plan_changed'):
            await self.run_probe(lambda r:self.fail('HTTP'))

    async def test_new_pricing_plan_does_not_reuse_previous_go(self):
        approval=self.grant()
        self.pricing_file.write_bytes(fixtures.PRICING_BYTES+b'\n')
        self.plan,self.images,self.cfg=probe.build_plan(fixtures.ROOT,pricing_file=self.pricing_file)
        with self.assertRaises(ValueError):
            await self.run_probe(lambda r:self.fail('HTTP'),approval=approval)
        self.assertFalse((self.root/'api-slot').exists())

    async def test_matching_pin_uses_same_body_for_rates_and_three_posts(self):
        shop=fixtures.Shop();approval=self.grant()
        with patch.object(probe,'resolve_model_rates',wraps=probe.resolve_model_rates) as resolve:
            result=await self.run_probe(shop,approval=approval)
        self.assertEqual(result['state'],'complete');self.assertEqual(len(shop.posts),3)
        self.assertEqual(result['pricing_sha256'],self.plan['pricing_sha256'])
        self.assertEqual(resolve.call_args.args[1],fixtures.PRICING)
        self.assertEqual(result['rate'],dict(fixtures.RATE,adjustment=1))

    async def test_pricing_http_error_stops_without_key_usage_or_post(self):
        seen=[]
        async def wire(req):
            seen.append((req.method,req.url.path));return httpx.Response(503)
        result=await self.run_probe(wire,key_reader=lambda:self.fail('key'))
        self.assertEqual(seen,[('GET','/pricing')]);self.assertEqual(result['post_count'],0)
        self.assertEqual(result['state'],'runner_error');self.assertTrue(result['slot_released'])

    async def test_offline_cli_requires_snapshot_and_never_fetches_it(self):
        with patch.object(probe,'build_plan',side_effect=AssertionError('plan/network')):
            with self.assertRaisesRegex(SystemExit,'pricing_file_required'):probe.main([])
        with patch.object(probe,'execute',side_effect=AssertionError('execute')), \
             patch.object(probe,'build_plan',return_value=({'fixture':True},{},None)) as build, \
             patch('builtins.print'):
            probe.main(['--pricing-file',str(self.pricing_file)])
        build.assert_called_once_with(pricing_file=self.pricing_file)
