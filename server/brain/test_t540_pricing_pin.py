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
        other,_,_=probe.build_plan(fixtures.ROOT,pricing_file=self.pricing_file,output=self.root/'result.json',fence=self.root/'fence')
        self.assertEqual(other['pricing_sha256'],probe.sha(fixtures.PRICING_BYTES+b'\n'))
        self.assertNotEqual(other['plan_sha256'],self.plan['plan_sha256'])
        self.assertEqual(other['pricing_binding_sha256'],self.plan['pricing_binding_sha256'])

    async def test_changed_price_same_version_or_invalid_json_blocks_before_preflight(self):
        changed=copy.deepcopy(fixtures.PRICING)
        changed['groups'][0]['models'][0]['input']=0.5 # rẻ hơn cũng không tự chấp nhận
        bodies=[(json.dumps(changed).encode(),'blocked_pricing_changed'),(b'not JSON','blocked_pricing_invalid')]
        for n,(body,state) in enumerate(bodies):
            self.plan['run_paths']=probe.guards.run_paths(self.cfg.root,self.root/f'result-{n}.json',self.root/f'fence-{n}')
            self.plan['plan_sha256']=probe.sha(probe.canonical({k:v for k,v in self.plan.items() if k!='plan_sha256'}))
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
            self.assertEqual(result['state'],state)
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
        self.plan,self.images,self.cfg=probe.build_plan(fixtures.ROOT,pricing_file=self.pricing_file,output=self.root/'result.json',fence=self.root/'fence')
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
            probe.main(['--pricing-file',str(self.pricing_file),'--output',str(self.root/'result.json'),'--fence',str(self.root/'fence')])
        build.assert_called_once_with(pricing_file=self.pricing_file,output=self.root/'result.json',fence=self.root/'fence')

    async def test_order_presentation_and_numeric_spelling_change_are_accepted(self):
        original=copy.deepcopy(fixtures.PRICING)
        original['vendors']=[{'id':1},{'id':2}]
        original['groups'][0]['models'].append({'name':'unrelated','input':9})
        original['groups'].append({'name':'other','models':[]})
        self.pricing_file.write_text(json.dumps(original))
        self.plan,self.images,self.cfg=probe.build_plan(fixtures.ROOT,pricing_file=self.pricing_file,output=self.root/'result.json',fence=self.root/'fence')
        changed=copy.deepcopy(original)
        changed['vendors'].reverse();changed['groups'][0]['models'].reverse();changed['groups'].reverse()
        target=changed['groups'][1]
        target['ratio']=1.0;target['label']='public label changed'
        target['models'][1]['input']=1.0;target['models'][1]['channels']=77
        body=json.dumps(changed,sort_keys=True,indent=4).encode()+b'\n'
        shop=fixtures.Shop()
        async def wire(req):
            if req.url.path=='/pricing':return httpx.Response(200,content=body)
            return await shop(req)
        result=await self.run_probe(wire)
        self.assertEqual((result['state'],result['post_count']),('complete',3))
        self.assertNotEqual(result['pricing_sha256'],self.plan['pricing_sha256'])
        self.assertEqual(result['pricing_binding_sha256'],self.plan['pricing_binding_sha256'])
        self.assertEqual(result['rate']['input'],1)
        self.assertTrue(result['slot_released'])

    async def test_every_selected_price_version_ratio_and_ambiguous_record_blocks(self):
        cases=[]
        for key in ('input','completion','cacheRead','cacheWrite','price'):
            changed=copy.deepcopy(fixtures.PRICING)
            changed['groups'][0]['models'][0][key]+=0.125
            cases.append((key,changed,'blocked_pricing_changed'))
        for mode in ('version','ratio','no_version','no_ratio','no_model','duplicate_model',
                     'no_group','duplicate_group','bool_input','null_cache','negative_price','quota',
                     'no_price','bool_ratio','missing_cache'):
            changed=copy.deepcopy(fixtures.PRICING);group=changed['groups'][0];model=group['models'][0]
            state='blocked_pricing_invalid'
            if mode=='version':changed['pricing_version']='fixture-v2';state='blocked_pricing_changed'
            elif mode=='ratio':group['ratio']=2;state='blocked_pricing_changed'
            elif mode=='no_version':changed.pop('pricing_version')
            elif mode=='no_ratio':group.pop('ratio')
            elif mode=='no_model':group['models']=[]
            elif mode=='duplicate_model':group['models'].append(copy.deepcopy(model))
            elif mode=='no_group':changed['groups']=[]
            elif mode=='duplicate_group':changed['groups'].append(copy.deepcopy(group))
            elif mode=='bool_input':model['input']=True
            elif mode=='null_cache':model['cacheRead']=None
            elif mode=='negative_price':model['price']=-1
            elif mode=='quota':model['quotaType']=1
            elif mode=='no_price':model.pop('price')
            elif mode=='bool_ratio':group['ratio']=True
            elif mode=='missing_cache':model.pop('cacheWrite')
            cases.append((mode,changed,state))
        bodies=[(name,json.dumps(data).encode(),state) for name,data,state in cases]
        bodies.append(('duplicate_json_key',fixtures.PRICING_BYTES.replace(b'{',b'{"pricing_version":"duplicate",',1),'blocked_pricing_invalid'))
        bodies.append(('precision_change',fixtures.PRICING_BYTES.replace(b'"input":1',b'"input":1.000000000000000000001'),'blocked_pricing_changed'))
        for exponent in ('1e1000000000', '1e-1000000000'):
            bodies.append((exponent, fixtures.PRICING_BYTES.replace(b'\"input\":1',
                b'\"input\":' + exponent.encode()), 'blocked_pricing_invalid'))
        for n,(name,body,state) in enumerate(bodies):
            self.plan['run_paths']=probe.guards.run_paths(self.cfg.root,self.root/f'negative-{n}.json',self.root/f'negative-fence-{n}')
            self.plan['plan_sha256']=probe.sha(probe.canonical({k:v for k,v in self.plan.items() if k!='plan_sha256'}))
            seen=[]
            async def wire(req):
                seen.append((req.method,req.url.path));return httpx.Response(200,content=body)
            with self.subTest(name=name),patch.object(probe,'resolve_model_rates',side_effect=AssertionError('preflight')):
                result=await probe.execute(self.plan,self.images,self.cfg,go_ref='OFFLINE-NOT-GO',
                    expected_plan=self.plan['plan_sha256'],max_run_vnd=60,
                    output=self.root/f'negative-{n}.json',fence=self.root/f'negative-fence-{n}',
                    transport=httpx.MockTransport(wire),ledger=self.ledger,
                    key_reader=lambda:self.fail('key before accepted binding'),
                    slot_path=self.root/'api-slot',clean_before=True,sleep=fixtures.no_sleep)
            self.assertEqual(seen,[('GET','/pricing')]);self.assertEqual(result['state'],state)
            self.assertEqual(result['post_count'],0);self.assertTrue(result['slot_released'])
            self.assertNotIn('shop_before',result);self.assertEqual(self.ledger.snapshot()['requests'],{})

    async def test_old_or_tampered_semantic_plan_blocks_before_any_io(self):
        for mode in ('old','hash','binding','group','kind'):
            plan=copy.deepcopy(self.plan)
            if mode=='old':plan.pop('pricing_binding_sha256');plan.pop('pricing_pin_kind')
            elif mode=='hash':plan['pricing_binding_sha256']='0'*64
            elif mode=='binding':plan['pricing_binding']['model']['input']='9'
            elif mode=='group':plan['pricing_binding']['group']['name']='unapproved'
            else:plan['pricing_pin_kind']='other'
            plan['plan_sha256']=probe.sha(probe.canonical({k:v for k,v in plan.items() if k!='plan_sha256'}))
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                await probe.execute(plan,self.images,self.cfg,go_ref='fixture',expected_plan=plan['plan_sha256'],
                    max_run_vnd=60,transport=httpx.MockTransport(lambda r:self.fail('HTTP')),
                    key_reader=lambda:self.fail('key'),ledger=self.ledger,slot_path=self.root/'api-slot')
        self.assertFalse((self.root/'api-slot').exists())


class NumberBoundsTests(unittest.TestCase):
    def test_extreme_exponents_and_width_fail_before_format(self):
        from decimal import Decimal
        from . import t540_pricing as pin
        for value in ('1e1000000000', '1e-1000000000', '0e1000000000',
                      '0e-1000000000', '1e256', '1e-255', '9' * 257, 'NaN', 'Infinity'):
            with self.subTest(value=value[:40]), \
                 patch.object(pin, 'format', create=True, side_effect=AssertionError('format called')), \
                 self.assertRaisesRegex(ValueError, '^pricing_number_invalid$'):
                pin._number(Decimal(value))

    def test_precise_small_values_and_equivalent_spelling_are_preserved(self):
        from decimal import Decimal
        from .t540_pricing import _number
        self.assertEqual(_number(Decimal('1e-21')), '0.' + '0' * 20 + '1')
        self.assertEqual(_number(Decimal('1.0')), _number(1))
        self.assertEqual(_number(Decimal('1e255')), '1' + '0' * 255)
        self.assertEqual(_number(Decimal('1e-254')), '0.' + '0' * 253 + '1')
