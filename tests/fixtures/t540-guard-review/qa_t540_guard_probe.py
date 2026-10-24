"""Probe CPU độc lập: chặn key thật/tất cả socket I/O; chỉ HTTPX MockTransport."""
import os
import sys
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(os.environ['QA_T540_ROOT']).resolve()
sys.path.insert(0,str(ROOT))
KEYS={os.path.realpath(os.path.expanduser(x)) for x in ('~/.config/shopaikey/key','~/.config/shopaikey/live-assistant.key')}
def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes)) and os.path.realpath(os.fsdecode(args[0])) in KEYS:
        raise RuntimeError('QA_real_key_forbidden')
    if event in ('socket.bind','socket.connect','socket.connect_ex','socket.sendto'):
        raise RuntimeError('QA_all_socket_IO_forbidden')
sys.addaudithook(audit)
import httpx
from server.brain import probe_t540 as p
from server.brain.ledger import BudgetLedger
from server.brain.test_probe_t540 import Shop,no_sleep


class QaT540GuardReview(unittest.IsolatedAsyncioTestCase):
    async def test_disabled_direct_real_or_custom_transport_stops_before_any_io(self):
        class Never(httpx.AsyncBaseTransport):
            async def handle_async_request(self,request):raise AssertionError('no I/O')
        self.assertIs(p.guards.LIVE_PROBE_ENABLED,False)
        for transport in (None,Never()):
            with patch.object(p,'RunSlot',side_effect=AssertionError('no slot')), \
                 patch.object(p.httpx,'AsyncClient',side_effect=AssertionError('no HTTP')):
                with self.assertRaisesRegex(ValueError,'live_probe_closed'):
                    await p.execute(None,None,None,go_ref='not-a-go',expected_plan='a'*64,
                                    max_run_vnd=60,transport=transport,key_reader=lambda:self.fail('key'))
    async def test_disabled_cli_go_string_does_not_unlock_or_build_plan(self):
        with patch.object(p,'build_plan',side_effect=AssertionError('no file work')), \
             patch('sys.argv',['probe','--run','--go-ref','made-up','--expected-plan','a'*64]):
            with self.assertRaisesRegex(SystemExit,'live_probe_closed'):p.main()
    async def test_bad_cap_with_mock_is_rejected_before_requests(self):
        for cap in (0,-1,61,'NaN','Infinity'):
            transport=httpx.MockTransport(lambda req:self.fail('no fake HTTP either'))
            with self.assertRaises(ValueError):
                await p.execute({'plan_sha256':'a'*64},{},None,go_ref='fixture',expected_plan='a'*64,
                                max_run_vnd=cap,transport=transport,key_reader=lambda:self.fail('key'))
    async def exercise(self,cap):
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain',prefix='qa-t540-') as name:
            root=Path(name);plan,images,cfg=p.build_plan(ROOT)
            ledger=BudgetLedger(root/'ledger');seen=[];shop=Shop();requests=[]
            original=p.RunSlot
            def make(*args,**kwargs):
                slot=original(*args,**kwargs);seen.append(slot);return slot
            async def wire(req):requests.append((req.method,req.url.path));return await shop(req)
            with patch.object(p,'RunSlot',side_effect=make), \
                 patch.object(p,'PinnedKey',side_effect=AssertionError('fixture must not use real reader')):
                result=await p.execute(plan,images,cfg,go_ref='QA_FIXTURE_NOT_GO',
                    expected_plan=plan['plan_sha256'],max_run_vnd=cap,output=root/'out',fence=root/'fence',
                    slot_path=root/'slot',ledger=ledger,transport=httpx.MockTransport(wire),
                    key_reader=lambda:'QA_FIXTURE_TOKEN_NOT_REAL',sleep=no_sleep,clean_before=True)
            self.assertIsNone(seen[0].fd)
            self.assertTrue((root/'slot').is_file())
            saved=json.loads((root/'slot').read_text());self.assertEqual(saved['task'],'T5.40');self.assertIsNone(saved['port'])
            self.assertFalse(result['slot_released'])
            self.assertNotIn('QA_FIXTURE_TOKEN_NOT_REAL',json.dumps(result,ensure_ascii=False))
            return result,requests
    async def test_reserve_above_selected_small_cap_has_zero_post_and_keeps_slot(self):
        result,requests=await self.exercise('0.000001')
        self.assertEqual(result['state'],'blocked_reserve_over_cap');self.assertEqual(result['post_count'],0)
        self.assertEqual(requests,[('GET','/pricing')])
    async def test_complete_mock_closes_handle_but_does_not_release_shared_slot(self):
        result,requests=await self.exercise(60)
        self.assertEqual(result['post_count'],3);self.assertEqual(result['state'],'complete')
        self.assertEqual(sum(method=='POST' for method,_ in requests),3)
        self.assertEqual([x['offset_s'] for x in result['financial_finalization']['snapshots']],[0,30,120])

if __name__=='__main__':unittest.main()
