"""Controller/slot/HTTP usage: transport, server và key TẤT CẢ là fixture."""
import asyncio
from decimal import Decimal
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx

from .t570_controller import AdmissionGate, HarnessController, private_qa_api
from .t570_slot import RunSlot
from .t570_usage import PinnedKey, ShopUsage, UsageError, USAGE_URL
from .t570_finalize import RunFinalizer
from .t570_budget import ExperimentBudget
from .ledger import BudgetLedger
from .t570_binding import RuntimeBinding
from .runner_t570 import drain_clean


DAY = '2026-10-23'
SHA = 'a' * 64


def acquire(slot, **changes):
    return slot.acquire(**dict(dict(go_ref='fixture GO only', plan_sha256=SHA,
        port=18770, ledger_day=DAY, clean_before=True,
        daily_remaining_vnd=2000, max_run_vnd=1500), **changes))


class SlotTests(unittest.TestCase):
    def test_exclusive_persistent_after_handle_closed(self):
        with TemporaryDirectory() as td:
            slot = RunSlot(Path(td)/'slot', day=lambda:DAY)
            acquire(slot)
            self.assertEqual(slot.path.stat().st_mode & 0o777, 0o600)
            slot.require()
            other = RunSlot(slot.path, day=lambda:DAY)
            with self.assertRaises(FileExistsError): acquire(other)
            slot.abandon_handle()
            with self.assertRaises(FileExistsError): acquire(other)

    def test_headroom_previous_pending_and_port_guard_before_create(self):
        with TemporaryDirectory() as td:
            slot = RunSlot(Path(td)/'slot', day=lambda:DAY)
            for changes in ({'clean_before':False}, {'ledger_day':'2026-10-24'},
                            {'daily_remaining_vnd':1499}, {'port':8770}, {'go_ref':''}):
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    acquire(slot, **changes)
                self.assertFalse(slot.path.exists())

    def test_day_change_and_release_requires_new_lead_instruction(self):
        with TemporaryDirectory() as td:
            day=[DAY]; slot=RunSlot(Path(td)/'slot', day=lambda:day[0])
            acquire(slot); day[0]='2026-10-24'
            try:
                with self.assertRaisesRegex(ValueError,'day_changed'): slot.require()
                state={'state':'SNAPSHOTS_COMPLETE', 'shutdown':{'stopped':True}}
                with self.assertRaises(ValueError):
                    slot.release(lead_ref='fixture GO only', finalization=state)
                with self.assertRaises(ValueError):
                    slot.release(lead_ref='new fixture release', finalization={'state':'BLOCKED_DRAIN'})
                from . import t570_environment
                with patch.object(t570_environment,'probe_environment',return_value={
                        'compute_pids':[123],'listening':False}):
                    with self.assertRaisesRegex(ValueError,'slot_release_environment_not_clean'):
                        slot.release(lead_ref='new fixture release', finalization=state)
                    self.assertTrue(slot.path.exists())
                with patch.object(t570_environment,'probe_environment',return_value={
                        'compute_pids':[],'listening':False}):
                    slot.release(lead_ref='new fixture release', finalization=state)
                self.assertFalse(slot.path.exists())
            finally: slot.abandon_handle()

    def test_slot_replacement_not_owned(self):
        with TemporaryDirectory() as td:
            slot=RunSlot(Path(td)/'slot',day=lambda:DAY); acquire(slot)
            try:
                slot.path.rename(Path(td)/'old')
                slot.path.write_text('{}')
                with self.assertRaisesRegex(ValueError,'slot_changed'): slot.require()
            finally: slot.abandon_handle()


class UsageTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.day=[DAY]
        self.slot=RunSlot(Path(self.tmp.name)/'slot',day=lambda:self.day[0]); acquire(self.slot)
        self.addCleanup(self.slot.abandon_handle)
        self.key_path=Path(self.tmp.name)/'fixture-key'
        self.key_path.write_text('fictional-test-credential'); self.key_path.chmod(0o600)
        with patch('server.brain.t570_usage.Path.expanduser', return_value=self.key_path):
            self.key=PinnedKey(self.slot)
        self.calls=[]
        self.net=patch('socket.socket',side_effect=AssertionError('network forbidden'))
        self.net.start(); self.addCleanup(self.net.stop)

    def usage(self, handler):
        def handle(request):
            self.calls.append((request.method,str(request.url)))
            self.assertEqual(request.headers['authorization'],'Bearer fictional-test-credential')
            return handler(request)
        return ShopUsage(slot=self.slot,key_reader=self.key,day=lambda:self.day[0],
                         credit_to_vnd=3250,transport=httpx.MockTransport(handle),
                         now=lambda:'2026-10-23T18:30:00+07:00')

    async def test_child_key_matches_inherited_parent_stamp(self):
        expected=self.key()
        with patch('server.brain.t570_usage.Path.expanduser',return_value=self.key_path):
            child=PinnedKey(self.slot,inherited_stamp=self.key._stamp)
        self.assertEqual(child(),expected)
        self.key_path.write_text('changed-fixture-credential')
        with self.assertRaisesRegex(UsageError,'key_changed'):child()

    async def test_exact_decimal_and_metadata_not_from_server(self):
        usage=self.usage(lambda req:httpx.Response(200,content=b'{"total_usage": 1.23456789, "day":"bad", "key_path":"bad"}'))
        result=await usage()
        self.assertEqual(self.calls,[('GET',USAGE_URL)])
        self.assertEqual(result['total_vnd'],'40.1234564250')
        self.assertEqual(result['day'],DAY)
        self.assertEqual(result['day_basis'],'local_window_cumulative_key')
        self.assertNotIn('fictional-test-credential',repr(result))

    async def test_http_errors_no_retry_or_redirect(self):
        for status in (302,429,503):
            before=len(self.calls)
            usage=self.usage(lambda req:httpx.Response(status,headers={'location':'https://example.invalid/'}))
            with self.assertRaisesRegex(UsageError,'usage_http_'+str(status)): await usage()
            self.assertEqual(len(self.calls),before+1)

    async def test_finalizer_cannot_retry_usage_after_checkpoint_failure(self):
        usage=self.usage(lambda req:httpx.Response(503))
        with self.assertRaisesRegex(UsageError,'usage_http_503'):await usage()
        with self.assertRaisesRegex(UsageError,'usage_already_failed_no_retry'):await usage()
        self.assertEqual(len(self.calls),1)

    async def test_malformed_or_sensitive_error_sanitized(self):
        for raw in (b'bad', b'{"total_usage": -1}', b'{"total_usage": "NaN"}', b'{}'):
            with self.subTest(raw=raw), self.assertRaises(UsageError):
                await self.usage(lambda req:httpx.Response(200,content=raw))()
        def broken(req): raise RuntimeError('fictional-test-credential')
        with self.assertRaises(UsageError) as err: await self.usage(broken)()
        self.assertEqual(str(err.exception),'usage_failed')
        self.assertTrue(err.exception.__suppress_context__)

    async def test_cross_midnight_rejected_after_single_get(self):
        def response(req):
            self.day[0]='2026-10-24'
            return httpx.Response(200,json={'total_usage':1})
        with self.assertRaises(UsageError): await self.usage(response)()
        self.assertEqual(len(self.calls),1)
        with self.assertRaises(ValueError): await self.usage(response)()
        self.assertEqual(len(self.calls),1)

    async def test_key_change_before_and_during_request(self):
        self.key()
        self.key_path.write_text('another-fixture-credential')
        with self.assertRaisesRegex(UsageError,'key_changed'):
            await self.usage(lambda req:httpx.Response(200,json={'total_usage':1}))()
        self.assertEqual(self.calls,[])

    async def test_key_change_in_get_rejected(self):
        def response(req):
            self.key_path.write_text('another-fixture-credential')
            return httpx.Response(200,json={'total_usage':1})
        with self.assertRaisesRegex(UsageError,'key_changed'): await self.usage(response)()

    async def test_missing_key_or_bad_permissions_before_http(self):
        self.key_path.chmod(0o644)
        with self.assertRaisesRegex(UsageError,'key_file_invalid'):
            await self.usage(lambda req:None)()
        self.key_path.unlink()  # chỉ fixture thuộc test
        with self.assertRaisesRegex(UsageError,'key_unavailable'):
            await self.usage(lambda req:None)()
        self.assertEqual(self.calls,[])


class ControllerTests(unittest.IsolatedAsyncioTestCase):
    async def test_drain_catches_stt_callback_before_first_request(self):
        with TemporaryDirectory() as td:
            budget=ExperimentBudget(BudgetLedger(Path(td)/'ledger.sqlite3',day=lambda:DAY))
            event=asyncio.Event()
            task=asyncio.create_task(event.wait())
            binding=RuntimeBinding.__new__(RuntimeBinding)
            binding.budget=budget;binding.speeches={};binding.starts=set();binding.ends=set()
            from .t570_tts_guard import TtsMeasurementGuard
            binding.tts_guard=TtsMeasurementGuard(budget)
            voice=SimpleNamespace(session=SimpleNamespace(stream=None,state='idle',_tasks={task}))
            brain=SimpleNamespace(engine=SimpleNamespace(pending=set()),draft=None)
            binding.sessions=[(brain,voice)]
            snapshot=await binding.drain(timeout_s=0)
            self.assertTrue(snapshot['voice_pending'])
            self.assertFalse(drain_clean(snapshot))
            event.set();await task
            self.assertTrue(drain_clean(await binding.drain(timeout_s=0)))

    async def test_slot_usage_ledger_controller_finalization_together(self):
        with TemporaryDirectory() as td:
            slot=RunSlot(Path(td)/'slot',day=lambda:DAY);acquire(slot)
            self.addCleanup(slot.abandon_handle)
            ledger=BudgetLedger(Path(td)/'ledger.sqlite3',day=lambda:DAY)
            budget=ExperimentBudget(ledger)
            calls=[];cents=[100]
            def get(req):
                calls.append('GET')
                return httpx.Response(200,json={'total_usage':cents[0]})
            usage=ShopUsage(slot=slot,key_reader=lambda:'fixture-only',day=lambda:DAY,
                credit_to_vnd=1000,transport=httpx.MockTransport(get))
            # Reader ở test này chỉ fixture; PinnedKey đã kiểm riêng phía trên.
            async def drain():
                calls.append('drain')
                rows=ledger.cost_snapshot(budget.owners)['requests'].values()
                pending=[r for r in rows if r['status']=='reserved']
                return dict(pending_ids=[],reserved_count=len(pending),
                    reserved_vnd=sum(float(r['vnd']) for r in pending),
                    engine_pending=False,speech_pending=False)
            class Server:
                started=False;should_exit=False
                async def serve(self):
                    self.started=True
                    while not self.should_exit:await asyncio.sleep(0)
                    calls.append('shutdown')
            controller=HarnessController(slot=slot,app_factory=lambda:object(),
                driver=SimpleNamespace(drain=drain),server_factory=lambda app,port:Server())
            with patch('socket.socket',side_effect=AssertionError('network forbidden')):
                await controller.start(plan_sha256=SHA)
                budget.checkpoint(await usage())
                self.assertTrue(await budget.arm('A').reserve('fixture-request',20))
                ledger.settle('fixture-request',10,'estimated');cents[0]=101
                result=await RunFinalizer(budget=budget,driver=SimpleNamespace(drain=drain),
                    controller=controller,usage=usage,wait_until=controller.wait_until,save=lambda:None,
                    key_path='~/.config/shopaikey/live-assistant.key',credit_to_vnd=1000,
                    offsets=[0]).finish({})
                self.assertEqual(result['state'],'SNAPSHOTS_COMPLETE')
                self.assertEqual(Decimal(result['shop_delta_vnd']),Decimal(10))
                self.assertEqual(Decimal(result['ledger_vnd']),Decimal(10))
                self.assertEqual(calls,['GET','drain','drain','shutdown','GET'])
                self.assertFalse(result['may_release_slot'])
                slot.require()

    async def test_gate_stops_new_work_but_keeps_ack_and_frame(self):
        got=[]
        async def app(scope,receive,send):
            while True:
                event=await receive(); got.append(event)
                if event['type']=='websocket.disconnect':return
        gate=AdmissionGate(app,'fixture-token'); gate.accepting=False
        # Một WS đã được nhận trước khi stop; sau đó chỉ ACK/khung được qua.
        queue=asyncio.Queue()
        first=asyncio.Event()
        async def receive():
            first.set();return await queue.get()
        gate.accepting=True
        task=asyncio.create_task(gate({'type':'websocket','headers':[(b'x-t570-token',b'fixture-token')]},receive,None))
        await first.wait(); gate.accepting=False
        for msg in ({'type':'text_in','text':'not admitted'},{'type':'interrupt'},
                    {'type':'tts_state','state':'end'}, {'type':'frame_unchanged'}):
            queue.put_nowait({'type':'websocket.receive','text':json.dumps(msg)})
        queue.put_nowait({'type':'websocket.receive','bytes':b'\x01audio'})
        queue.put_nowait({'type':'websocket.receive','bytes':b'\x02frame'})
        queue.put_nowait({'type':'websocket.disconnect'})
        await task
        self.assertEqual(len(got),4)
        self.assertEqual(json.loads(got[0]['text'])['type'],'tts_state')
        self.assertEqual(got[2]['bytes'],b'\x02frame')

    async def test_token_or_stopped_connection_cannot_enter(self):
        called=[];sent=[]
        async def app(*args):called.append(True)
        async def send(msg):sent.append(msg)
        gate=AdmissionGate(app,'secret')
        await gate({'type':'websocket','headers':[]},None,send)
        gate.accepting=False
        await gate({'type':'websocket','headers':[(b'x-t570-token',b'secret')]},None,send)
        self.assertEqual(called,[]);self.assertEqual(len(sent),2)
        self.assertTrue(all(m['code']==1008 for m in sent))
        await gate({'type':'http','method':'POST','path':'/control',
                    'headers':[(b'x-t570-token',b'secret')]},None,send)
        self.assertEqual(sent[-2]['status'],403)
        self.assertEqual(called,[])

    async def test_owned_server_shutdown_only_after_clean_without_cancel(self):
        with TemporaryDirectory() as td:
            slot=RunSlot(Path(td)/'slot',day=lambda:DAY);acquire(slot)
            self.addCleanup(slot.abandon_handle)
            clean=[False]; release=asyncio.Event()
            async def drain():
                return dict(pending_ids=[] if clean[0] else ['r'],reserved_count=0,
                    reserved_vnd=0,engine_pending=not clean[0],speech_pending=False)
            class Server:
                started=False;should_exit=False
                async def serve(self):
                    self.started=True
                    await release.wait()
            server=Server()
            controller=HarnessController(slot=slot,app_factory=lambda:object(),
                driver=SimpleNamespace(drain=drain),server_factory=lambda app,port:server)
            with patch('socket.socket',side_effect=AssertionError('network forbidden')):
                await controller.start(plan_sha256=SHA)
                await controller.stop_new_turns()
                self.assertFalse((await controller.shutdown())['stopped'])
                self.assertFalse(server.should_exit)
                clean[0]=True
                self.assertFalse((await controller.shutdown(timeout_s=.001))['stopped'])
                self.assertFalse(controller.task.cancelled())
                release.set()
                self.assertTrue((await controller.shutdown())['stopped'])
                await controller.wait_until(0)
                slot.require()  # không tự trả slot

    async def test_private_qa_endpoint_never_modifies_existing_module(self):
        with TemporaryDirectory() as td:
            path=Path(td)/'qa.py';path.write_text('PORT=8770\n')
            slot=RunSlot(Path(td)/'slot',day=lambda:DAY);acquire(slot)
            self.addCleanup(slot.abandon_handle)
            calls=[]
            controller=SimpleNamespace(slot=slot,gate=SimpleNamespace(accepting=True),token='fixture-token')
            api=private_qa_api(path,controller=controller,connect=lambda *a,**k:calls.append((a,k)))
            self.assertEqual(api.PORT,18770)
            with self.assertRaises(ValueError):api.connect('ws://127.0.0.1:8770/ws',origin='http://127.0.0.1:8770')
            api.connect('ws://127.0.0.1:18770/ws',origin='http://127.0.0.1:18770')
            self.assertEqual(calls[0][1]['additional_headers'],{'X-T570-Token':'fixture-token'})
            self.assertEqual(path.read_text(),'PORT=8770\n')
