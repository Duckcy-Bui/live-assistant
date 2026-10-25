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
from server.brain.test_session import FIXTURE_TIMEOUT_S

RATE={'name':MODEL,'price':0,'quotaType':0,'input':1,'completion':5,'cacheRead':.25,'cacheWrite':1.25}
PRICING={'pricing_version':'fixture-v1','groups':[{'name':'claude_code_max','ratio':1,'models':[RATE]}]}
PRICING_BYTES=httpx.Response(200,json=PRICING).content
class Shop:
    def __init__(self,fail=False):self.posts=[];self.total=Decimal(0);self.fail=fail
    async def __call__(self,req):
        if req.url.path=='/pricing':
            return httpx.Response(200,content=PRICING_BYTES)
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
        self.pricing_file=self.root/'pricing.json';self.pricing_file.write_bytes(PRICING_BYTES)
        with patch('server.brain.async_provider.read_shop_key',side_effect=AssertionError('key')):
            self.plan,self.images,self.cfg=build_plan(ROOT,pricing_file=self.pricing_file,output=self.root/'result.json',fence=self.root/'fence')
        self.ledger=BudgetLedger(self.root/'ledger')
    async def run_probe(self,shop,**kwargs):
        options=dict(key_reader=lambda:'fixture',sleep=no_sleep,slot_path=self.root/'api-slot',clean_before=True)
        options.update(kwargs)
        return await execute(self.plan,self.images,self.cfg,go_ref='OFFLINE-NOT-GO',
            expected_plan=self.plan['plan_sha256'],max_run_vnd=60,output=self.root/'result.json',
            fence=self.root/'fence',ledger=self.ledger,transport=httpx.MockTransport(shop),
            **options)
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
        before=(self.root/'result.json').read_bytes()
        with self.assertRaisesRegex(FileExistsError,'run_artifact_exists'):
            await self.run_probe(shop)
        self.assertEqual((self.root/'result.json').read_bytes(),before)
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
                    transport=httpx.MockTransport(lambda req:self.fail('network forbidden')),
                    key_reader=lambda:self.fail('key forbidden'))
        self.assertFalse((self.root/'fence').exists())

    async def test_shared_slot_collision_blocks_pricing_usage_key_and_post(self):
        from server.brain.t570_slot import RunSlot
        slot=RunSlot(self.root/'api-slot',day=self.ledger.day)
        slot.acquire(go_ref='fixture other run',plan_sha256='a'*64,port=8783,
            ledger_day=self.ledger.day(),clean_before=True,daily_remaining_vnd=100,max_run_vnd=60)
        try:
            with self.assertRaises(FileExistsError):
                await self.run_probe(lambda r:self.fail('network'),key_reader=lambda:self.fail('key'))
        finally:slot.abandon_handle()

    async def test_pending_or_insufficient_day_budget_blocks_before_key(self):
        await self.ledger.reserve('old-pending',1)
        with self.assertRaisesRegex(ValueError,'previous_drain'):
            await self.run_probe(lambda r:self.fail('network'),key_reader=lambda:self.fail('key'))
        self.ledger.settle('old-pending',1,'final')
        self.ledger.cap=Decimal(60)
        with self.assertRaisesRegex(ValueError,'headroom'):
            await self.run_probe(lambda r:self.fail('network'),key_reader=lambda:self.fail('key'))

    async def test_day_change_after_first_response_keeps_cost_and_stops_posts(self):
        day=['2026-10-24'];self.ledger.day=lambda:day[0];shop=Shop()
        async def wire(req):
            response=await shop(req)
            if req.method=='POST':day[0]='2026-10-25'
            return response
        result=await self.run_probe(wire)
        self.assertEqual(len(shop.posts),1)
        self.assertEqual(result['state'],'blocked_finalization')
        self.assertEqual(len(self.ledger.snapshot(day='2026-10-24')['requests']),1)
        self.assertFalse((self.root/'api-slot').exists())

    async def test_schedule_absolute_after_clean_shutdown_releases_slot(self):
        clock=[100.0];sleeps=[]
        async def sleep(delay):sleeps.append(delay);clock[0]+=delay
        result=await self.run_probe(Shop(),sleep=sleep,monotonic=lambda:clock[0])
        self.assertEqual(sleeps,[0,30,90])
        final=result['financial_finalization']
        self.assertEqual([r['offset_s'] for r in final['snapshots']],[0,30,120])
        self.assertTrue(final['shutdown']['provider_closed'])
        self.assertTrue(final['eligible_for_reconciliation_review'])
        self.assertIsNone(final['billing_window_complete'])
        self.assertTrue(result['slot_released'])
        self.assertFalse((self.root/'api-slot').exists())

    async def test_usage_error_no_retry_or_second_post(self):
        shop=Shop();gets=[]
        async def wire(req):
            if req.method=='GET' and req.url.path!='/pricing':
                gets.append(req)
                if len(gets)==2:return httpx.Response(502)
            return await shop(req)
        result=await self.run_probe(wire)
        self.assertEqual(len(shop.posts),1);self.assertEqual(len(gets),2)
        self.assertEqual(result['state'],'blocked_finalization')
        self.assertFalse((self.root/'api-slot').exists())

    async def test_shop_excess_stops_even_when_ledger_under_cap(self):
        shop=Shop()
        async def wire(req):
            if req.method=='GET' and req.url.path!='/pricing' and shop.posts:
                return httpx.Response(200,json={'total_usage':'100'})
            return await shop(req)
        result=await self.run_probe(wire)
        self.assertEqual(len(shop.posts),1)
        self.assertNotEqual(result['state'],'complete')
        self.assertFalse(result['financial_finalization']['eligible_for_reconciliation_review'])

    async def test_corrected_usage_replays_25_oct_window_without_real_io(self):
        # Snapshot giả giữ đúng các số đã quan sát, không điền +30 bị mất của run thật.
        values=iter(['99.9874','100.1128','100.1128','100.5378',
                     '100.5378','100.5084','100.5084'])
        shop=Shop();gets=[];sleeps=[];clock=[0.]
        async def sleep(delay):sleeps.append(delay);clock[0]+=delay
        async def transport(req):
            if req.method=='GET' and req.url.path!='/pricing':
                cents=next(values);gets.append(cents)
                return httpx.Response(200,json={'total_usage':cents})
            if req.method=='POST':
                idx=len(shop.posts);shop.posts.append(json.loads(req.content))
                write,read,output=[(2556,0,38),(0,2556,45),(12,2531,60)][idx]
                return httpx.Response(200,headers={'content-type':'text/event-stream'},content=wire(
                    {'type':'message_start','message':{'usage':{'input_tokens':4,'output_tokens':0,
                     'cache_creation_input_tokens':write,'cache_read_input_tokens':read}}},
                    {'type':'content_block_delta','delta':{'type':'text_delta','text':'Fixture.'}},
                    {'type':'message_delta','usage':{'output_tokens':output}},
                    {'type':'message_stop'}).getvalue())
            return await shop(req)
        result=await self.run_probe(transport,sleep=sleep,monotonic=lambda:clock[0])
        self.assertEqual((result['state'],len(shop.posts)),('complete',3))
        self.assertEqual(len(gets),7)
        self.assertEqual(sleeps,[0,30,90])
        final=result['financial_finalization']
        self.assertEqual(Decimal(final['max_seen_delta_vnd']),Decimal('17.888'))
        self.assertEqual(Decimal(final['shop_delta_vnd']),Decimal('16.9325'))
        self.assertEqual(Decimal(final['ledger_vnd']),Decimal('16.9284375'))
        self.assertTrue(final['eligible_for_reconciliation_review'])
        self.assertEqual([s['total_usage_cents'] for s in final['snapshots']],
                         ['100.5378','100.5084','100.5084'])
        self.assertIn('usage_decreased',[w['code'] for w in final['warnings']])
        self.assertIn('shop_excess_unattributed',result['usage_checkpoints'][-1]['warnings'])
        self.assertTrue(result['slot_released'])
        self.assertEqual(result['cleanup']['reserved_count'],0)

    async def test_checkpoint_below_baseline_records_sample_and_stops_new_posts(self):
        shop=Shop();gets=[]
        async def transport(req):
            if req.method=='GET' and req.url.path!='/pricing':
                value='100' if not gets else '99';gets.append(value)
                return httpx.Response(200,json={'total_usage':value})
            return await shop(req)
        result=await self.run_probe(transport)
        self.assertEqual(len(shop.posts),1)
        self.assertEqual(result['error_code'],'usage_below_baseline')
        self.assertEqual(result['rows'][0]['shop_after']['total_usage_cents'],'99')
        final=result['financial_finalization']
        self.assertEqual(final['error_code'],'usage_below_baseline')
        self.assertEqual(len(final['snapshots']),1)
        self.assertEqual(final['snapshots'][0]['total_usage_cents'],'99')
        self.assertTrue(result['slot_released'])

    async def test_pinned_key_change_after_first_post_stops_and_never_serializes_key(self):
        import os
        shop=Shop();home=self.root/'home';key=home/'.config/shopaikey/live-assistant.key'
        key.parent.mkdir(parents=True);key.write_text('fixture-one');key.chmod(0o600)
        async def wire(req):
            response=await shop(req)
            if req.method=='POST':key.write_text('fixture-two')
            return response
        with patch.dict(os.environ,{'HOME':str(home)}):
            from server.brain.t570_usage import PinnedKey
            from types import SimpleNamespace
            reader=PinnedKey(SimpleNamespace(require=lambda:None))
            result=await self.run_probe(wire,key_reader=reader)
        self.assertEqual(len(shop.posts),1)
        self.assertEqual(result['state'],'blocked_finalization')
        raw=(self.root/'result.json').read_text()
        self.assertNotIn('fixture-one',raw);self.assertNotIn('fixture-two',raw)

    async def test_code_change_same_head_blocked_before_network(self):
        from server.brain import t540_guards
        pins=dict(self.plan['source_code_pins']);pins['server/brain/ledger.py']='f'*64
        with patch.object(t540_guards,'code_pins',return_value=pins):
            with self.assertRaisesRegex(ValueError,'runner_changed_since_plan'):
                await self.run_probe(lambda r:self.fail('network'))
        self.assertFalse((self.root/'fence').exists())

    async def test_live_cli_closed_before_plan_key_or_network(self):
        from server.brain import probe_t540
        with patch.object(probe_t540.guards,'LIVE_PROBE_ENABLED',False), \
             patch.object(probe_t540,'build_plan',side_effect=AssertionError('plan')), \
             patch('sys.argv',['probe','--run']),self.assertRaisesRegex(SystemExit,'live_probe_closed'):
            probe_t540.main()

    async def test_cancelled_delivery_waits_for_physical_eof_before_usage_or_cleanup(self):
        import asyncio
        shop=Shop();reading=asyncio.Event();eof=asyncio.Event();closed=[];gets=[]
        class Body(httpx.AsyncByteStream):
            async def __aiter__(self):
                reading.set();await eof.wait()
                yield b'data: {"type":"message_stop"}\n\n'
            async def aclose(self):closed.append(True)
        async def wire(req):
            if req.method=='POST':
                shop.posts.append({})
                return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=Body())
            if req.url.path!='/pricing':gets.append(req)
            return await shop(req)
        task=asyncio.create_task(self.run_probe(wire))
        try:
            # fsync/plan/slot có thể chậm dưới tải: chờ tín hiệu reading/EOF,
            # watchdog 10s của fixture không phải hạn drain/EOF của sản phẩm.
            async with asyncio.timeout(FIXTURE_TIMEOUT_S):
                await reading.wait()
                task.cancel();await asyncio.sleep(0);await asyncio.sleep(0)
                task.cancel();await asyncio.sleep(0);await asyncio.sleep(0)
                self.assertTrue((self.root/'api-slot').exists())
                self.assertFalse(task.done());self.assertFalse(closed);self.assertEqual(len(gets),1)
                eof.set();result=await asyncio.shield(task)
            self.assertEqual(len(shop.posts),1);self.assertTrue(closed)
            self.assertFalse((self.root/'api-slot').exists())
            self.assertNotEqual(result['state'],'complete')
        finally:
            # Assertion/watchdog lỗi vẫn mở EOF và thu hồi task thuộc test.
            eof.set()
            await asyncio.wait_for(asyncio.shield(task),FIXTURE_TIMEOUT_S)

    async def test_usage_baseline_failure_has_no_post_and_no_key_in_error(self):
        shop=Shop();gets=[]
        async def wire(req):
            if req.url.path!='/pricing':
                gets.append(req)
                return httpx.Response(500,text='fixture-secret-in-error')
            return await shop(req)
        result=await self.run_probe(wire)
        self.assertEqual(len(shop.posts),0);self.assertEqual(len(gets),1)
        self.assertEqual(result['state'],'runner_error')
        self.assertNotIn('fixture-secret-in-error',(self.root/'result.json').read_text())
        self.assertFalse((self.root/'api-slot').exists())

    async def test_probe_slot_cannot_use_t570_release_and_does_not_reserve_port(self):
        from server.brain.t570_slot import RunSlot
        slot=RunSlot(self.root/'api-slot',day=self.ledger.day)
        slot.acquire(task='T5.40',go_ref='fixture',plan_sha256='a'*64,port=None,
            ledger_day=self.ledger.day(),clean_before=True,daily_remaining_vnd=100,max_run_vnd=60)
        try:
            self.assertIsNone(slot.record['port'])
            with self.assertRaisesRegex(ValueError,'probe_release'):
                slot.release(lead_ref='fixture release',finalization={'state':'SNAPSHOTS_COMPLETE',
                    'shutdown':{'stopped':True}})
            self.assertTrue(slot.path.exists())
        finally:slot.abandon_handle()
