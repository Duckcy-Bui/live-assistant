"""Probe GO/slot CPU; HTTPX MockTransport, key fixture, không socket/key thật."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(os.environ['QA_T540_ROOT']).resolve();sys.path.insert(0,str(ROOT))
KEYS={str(Path.home()/'.config/shopaikey'/n) for n in ('key','live-assistant.key')}
def audit(ev,args):
    if ev=='open' and isinstance(args[0],(str,bytes)) and str(Path(os.fsdecode(args[0])).absolute()) in KEYS:raise RuntimeError('real key forbidden')
    if ev in ('socket.bind','socket.connect','socket.connect_ex','socket.sendto','socket.getaddrinfo'):raise RuntimeError('socket forbidden')
sys.addaudithook(audit)
import httpx
from server.brain import probe_t540 as p
from server.brain.ledger import BudgetLedger
from server.brain.test_probe_t540 import Shop,no_sleep

class GoSlotReview(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'.scratch',prefix='qa-slot-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.plan,self.images,self.cfg=p.build_plan(ROOT)
        self.ledger=BudgetLedger(self.root/'ledger');self.reads=0
    def reader(self):self.reads+=1;return 'QA_FAKE_SECRET_NOT_REAL'
    async def run_probe(self,wire,**kw):
        options=dict(key_reader=self.reader);options.update(kw)
        with patch.object(p,'PinnedKey',side_effect=AssertionError('fixture may not fallback')):
            return await p.execute(self.plan,self.images,self.cfg,go_ref='QA_NOT_GO',expected_plan=self.plan['plan_sha256'],max_run_vnd=60,output=self.root/'result',fence=self.root/'fence',transport=httpx.MockTransport(wire),ledger=self.ledger,slot_path=self.root/'slot',clean_before=True,sleep=no_sleep,**options)
    async def test_closed_cli_stops_before_plan_even_all_flags(self):
        self.assertFalse(p.guards.LIVE_PROBE_ENABLED)
        with patch.object(p,'build_plan',side_effect=AssertionError('must not read config')):
            with self.assertRaises(SystemExit):p.main(['--run','--go-file','fake','--go-sha256','0'*64,'--go-ref','notauthority','--clean-before'])
    async def test_mock_without_reader_stops_before_any_slot_or_http(self):
        with self.assertRaisesRegex(ValueError,'fixture_key_reader_required'):
            await self.run_probe(lambda req:self.fail('HTTP forbidden'),key_reader=None)
        self.assertEqual(self.reads,0);self.assertFalse((self.root/'slot').exists())
    async def test_normal_cleanup_releases_slot_and_keeps_offsets(self):
        shop=Shop();r=await self.run_probe(shop)
        self.assertEqual(r['post_count'],3);self.assertTrue(r['slot_released']);self.assertFalse((self.root/'slot').exists())
        self.assertEqual([s['offset_s'] for s in r['financial_finalization']['snapshots']],[0,30,120])
        self.assertNotIn('QA_FAKE_SECRET_NOT_REAL',str(r))
    async def test_unknown_releases_slot_but_never_refunds_unknown(self):
        r=await self.run_probe(Shop(fail=True))
        self.assertEqual(r['post_count'],1);self.assertTrue(r['slot_released'])
        rows=list(self.ledger.snapshot()['requests'].values())
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['status'],'unknown');self.assertGreater(float(rows[0]['vnd']),0)
        self.assertNotEqual(r['state'],'complete')
    async def test_repeated_cancel_waits_for_eof_before_release(self):
        entered=asyncio.Event();release=asyncio.Event();closed=[];posts=[];shop=Shop()
        class Body(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b'event: message_start\ndata: {"type":"message_start","message":{"usage":{"input_tokens":900,"output_tokens":0}}}\n\n'
                entered.set();await release.wait()
                yield b'event: message_delta\ndata: {"type":"message_delta","usage":{"output_tokens":20}}\n\nevent: message_stop\ndata: {"type":"message_stop"}\n\n'
            async def aclose(self):closed.append(release.is_set())
        async def wire(req):
            if req.method!='POST':return await shop(req)
            posts.append(req);return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=Body())
        task=asyncio.create_task(self.run_probe(wire))
        try:
            await asyncio.wait_for(entered.wait(),1)
            task.cancel();await asyncio.sleep(0);task.cancel();await asyncio.sleep(0)
            self.assertFalse(task.done());self.assertTrue((self.root/'slot').exists());self.assertFalse(closed)
        finally:release.set()
        r=await asyncio.wait_for(task,2)
        self.assertEqual(len(posts),1);self.assertTrue(all(closed));self.assertTrue(r['slot_released'])
        self.assertEqual(r['cleanup']['pending_ids'],[]);self.assertEqual(r['cleanup']['reserved_count'],0)

if __name__=='__main__':unittest.main()
