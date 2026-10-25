"""Pipe và process giả: không spawn, không GPU/key/API/listener thật."""
import asyncio
# Watchdog fixture cho Event/task/SQLite dưới tải; không phải hạn nghiệp vụ.
from server.brain.test_session import FIXTURE_TIMEOUT_S
import json
import os
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
import httpx
from unittest.mock import patch

from .ledger import BudgetLedger
from .t570_budget import ExperimentBudget
from .t570_stop import ParentStop
from .t570_entrypoint import WSExperiment
from .t570_entrypoint import execution_plan
from . import t570_parent as parent


class StopTests(unittest.IsolatedAsyncioTestCase):
    async def test_pipe_eof_stops_next_reserve_and_keeps_inflight_settlement(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
            read,write=os.pipe();stop=ParentStop(read)
            ledger=BudgetLedger(Path(td)/'ledger',cap_vnd=100)
            budget=ExperimentBudget(ledger,run_cap=100,arm_cap=100)
            budget.shop_baseline=0;budget.admission_guard=stop.require
            gate=budget.arm('A')
            await gate.reserve('already-sent',10)
            experiment=WSExperiment.__new__(WSExperiment)
            experiment.budget=budget;experiment.stop_requested=False
            stopped=asyncio.Event()
            async def stop_admission():stopped.set()
            experiment.controller=SimpleNamespace(gate=object(),stop_new_turns=stop_admission)
            watcher=asyncio.create_task(stop.watch(experiment.request_stop))
            try:
                os.close(write)
                # Admission đọc pipe ngay: không phụ thuộc callback được schedule.
                self.assertFalse(await gate.reserve('new-paid',1))
                self.assertFalse(await gate.reserve('new-free',0))
                with self.assertRaisesRegex(ValueError,'parent_stop_requested'):stop.require()
                await asyncio.wait_for(watcher,FIXTURE_TIMEOUT_S)
                self.assertTrue(stopped.is_set())
                self.assertEqual(budget.reason,'parent_stop_requested')
                gate.settle('already-sent',7,'estimated')
                self.assertEqual(ledger.snapshot()['requests'],{'already-sent':{'vnd':7,'status':'estimated'}})
            finally:
                watcher.cancel();await asyncio.gather(watcher,return_exceptions=True);stop.close()

    async def test_cancel_parent_sends_eof_waits_exit_checks_cleanup_and_keeps_slot(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
            root=Path(td);(root/'data').mkdir()
            pricing={'pricing_version':'fixture','groups':[dict(name='fixture',ratio=1,models=[dict(
                name='fixture-model',quotaType=0,input=1,completion=1,cacheRead=1,cacheWrite=1,price=1)])]}
            raw=json.dumps(pricing).encode();(root/'price').write_bytes(raw)
            plan={'max_run_vnd':100,'max_arm_vnd':100}
            cfg=SimpleNamespace(root=root,main_root=root,cost={
                'ledger_path':root/'ledger','daily_vnd':20000,'credit_to_vnd':3250,
                'claude_group':'fixture','pricing_url':'https://fixture.invalid/pricing'},
                policy=SimpleNamespace(light_model='fixture-model'))
            plan=execution_plan(plan,port=18770,settle_s=[0],pricing=pricing,pricing_raw=raw,
                config=cfg,output=root/'result',fence=root/'started')
            approval=SimpleNamespace(sha256='b'*64,path=root/'go',verify=lambda *a:{'go_ref':'fixture'})
            started=asyncio.Event();eof=threading.Event();finish=threading.Event();calls=[]
            loop=asyncio.get_running_loop()
            process=SimpleNamespace(pid=1234,returncode=None)
            process.poll=lambda:process.returncode
            def spawn(command,**kwargs):
                self.assertTrue(kwargs['start_new_session'])
                read=os.dup(int(command[command.index('--stop-fd')+1]))
                def wait():
                    try:
                        self.assertEqual(os.read(read,1),b'')
                        eof.set()
                        if not finish.wait(FIXTURE_TIMEOUT_S):raise AssertionError('test did not release child')
                        process.returncode=2;return 2
                    finally:os.close(read)
                process.wait=wait
                loop.call_soon_threadsafe(started.set)
                return process
            class Environment:
                def __init__(self):self.checks=[]
                async def check(self,phase,**kw):
                    calls.append(phase);self.checks.append({'phase':phase,'ok':True})
                    if phase=='after_abnormal_exit':self.assert_exited=True
            env=Environment()
            class Key:
                def __init__(self,*a):self._stamp=(1,2,3,4,5)
                def __call__(self):return 'fake-only'
            with patch.object(parent,'PinnedKey',Key),patch.object(parent,'EnvironmentGuard',return_value=env), \
                 patch.object(parent.subprocess,'Popen',side_effect=spawn), \
                 patch.object(parent,'finish_exited_child',side_effect=AssertionError('no settle after cancel')):
                task=asyncio.create_task(parent.parent_run(cfg,root/'price',root/'plan',plan,approval,
                    root/'result',clean_before=True,pricing_transport=httpx.MockTransport(
                        lambda request:httpx.Response(200,content=raw)),key_factory=Key,
                    process_factory=spawn,environment_factory=lambda:env,usage_transport=httpx.MockTransport(
                        lambda request: self.fail('usage after cancel'))))
                try:
                    await asyncio.wait_for(started.wait(),FIXTURE_TIMEOUT_S)
                    task.cancel()
                    self.assertTrue(await asyncio.to_thread(eof.wait,FIXTURE_TIMEOUT_S))
                    self.assertFalse(task.done())
                    self.assertNotIn('after_abnormal_exit',calls)
                    finish.set()
                    with self.assertRaises(asyncio.CancelledError):await task
                    self.assertIn('after_abnormal_exit',calls)
                    self.assertTrue((root/'data/api-run-slot.json').exists())
                    state=json.loads((root/'result.parent.json').read_text())
                    self.assertEqual(state['state'],'BLOCKED')
                    self.assertFalse(state['slot_released'])
                finally:
                    finish.set()
                    await asyncio.gather(task,return_exceptions=True)
