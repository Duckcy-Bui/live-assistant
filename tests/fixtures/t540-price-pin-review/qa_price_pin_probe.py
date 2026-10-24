"""T5.40 price pin: fake HTTP and keys; no actual socket/key/API."""
import asyncio
import copy
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(os.environ['QA_T540_ROOT']).resolve();sys.path.insert(0,str(ROOT))
KEYS={str(Path.home()/'.config/shopaikey'/n) for n in ('key','live-assistant.key')}
def audit(ev,args):
    if ev=='open' and isinstance(args[0],(str,bytes,os.PathLike)) and str(Path(os.fsdecode(args[0])).absolute()) in KEYS:raise AssertionError('real key forbidden')
    if ev in ('socket.bind','socket.connect','socket.connect_ex','socket.sendto','socket.getaddrinfo'):raise AssertionError('real socket forbidden')
sys.addaudithook(audit)
import httpx
from server.brain import probe_t540 as p
from server.brain import test_probe_t540 as fixtures
from server.brain import test_t540_approval as approvals

class PricePinReview(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixtures.ProbeTests.asyncSetUp
    run_probe=fixtures.ProbeTests.run_probe
    grant=approvals.GoTests.grant
    async def test_closed_cli_never_reads_snapshot(self):
        self.assertFalse(p.guards.LIVE_PROBE_ENABLED)
        with patch.object(p,'build_plan',side_effect=AssertionError('snapshot/config forbidden')):
            with self.assertRaisesRegex(SystemExit,'live_probe_closed'):
                p.main(['--run','--pricing-file','does-not-exist','--go-ref','notpermission'])
    async def test_whitespace_rejected_before_parse_reserve_key_usage(self):
        calls=[];body=fixtures.PRICING_BYTES+b'\n'
        async def wire(req):calls.append((req.method,req.url.path));return httpx.Response(200,content=body)
        with patch.object(httpx.Response,'json',side_effect=AssertionError('parse forbidden')),patch.object(p,'resolve_model_rates',side_effect=AssertionError('rates forbidden')),patch.object(p,'reserve_request',side_effect=AssertionError('reserve forbidden')):
            result=await self.run_probe(wire,key_reader=lambda:self.fail('key forbidden'))
        self.assertEqual(calls,[('GET','/pricing')]);self.assertEqual(result['state'],'blocked_pricing_changed')
        self.assertEqual(result['post_count'],0);self.assertEqual(self.ledger.snapshot()['requests'],{})
        self.assertTrue(result['slot_released']);self.assertTrue((self.root/'fence').is_file())
    async def test_price_lower_is_not_silent_override(self):
        changed=copy.deepcopy(fixtures.PRICING);changed['groups'][0]['models'][0]['input']=0.01
        requests=[]
        async def wire(req):requests.append(req.url.path);return httpx.Response(200,json=changed)
        result=await self.run_probe(wire,key_reader=lambda:self.fail('key forbidden'))
        self.assertEqual(result['state'],'blocked_pricing_changed');self.assertEqual(requests,['/pricing'])
    async def test_local_file_change_does_not_replace_pinned_response_rates(self):
        # Plan already contains the approved original SHA, not a mutable pricing pathname.
        self.pricing_file.write_bytes(b'{"changed":"fixture-not-a-real-price"}')
        result=await self.run_probe(fixtures.Shop())
        self.assertEqual(result['state'],'complete');self.assertEqual(result['post_count'],3)
        self.assertEqual(result['pricing_sha256'],p.sha(fixtures.PRICING_BYTES))
        self.assertEqual(result['rate'],dict(fixtures.RATE,adjustment=1))
    async def test_new_snapshot_requires_new_go_and_missing_sha_is_blocked(self):
        approval=self.grant()
        self.pricing_file.write_bytes(fixtures.PRICING_BYTES+b' ')
        self.plan,self.images,self.cfg=p.build_plan(ROOT,pricing_file=self.pricing_file)
        with self.assertRaises(ValueError):await self.run_probe(lambda req:self.fail('HTTP'),approval=approval)
        self.assertFalse((self.root/'api-slot').exists())
        del self.plan['pricing_sha256'];self.plan['plan_sha256']=p.sha(p.canonical({k:v for k,v in self.plan.items() if k!='plan_sha256'}))
        with self.assertRaisesRegex(ValueError,'pricing_sha256_required'):await self.run_probe(lambda req:self.fail('HTTP'))
        self.assertFalse((self.root/'api-slot').exists())

if __name__=='__main__':unittest.main()
