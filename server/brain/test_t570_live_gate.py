"""GO/parent/GPU/readiness chỉ bằng file tạm, HTTP giả, PID giả; không spawn."""
from dataclasses import replace
from copy import deepcopy
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx

from . import t570_cli
from .t570_approval import ApprovalFile
from .t570_plan import digest
from .t570_environment import EnvironmentGuard
from .t570_startup import harness_config, tts_privacy_fields
from .t570_parent import finish_exited_child, restored_budget
from .ledger import BudgetLedger
from .config import load_config

ROOT=Path(__file__).resolve().parents[2]


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent);self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'status').mkdir()
        self.path=self.root/'go.json'
        self.plan={'sha256':'a'*64,'max_run_vnd':100,'max_arm_vnd':50}
        self.doc={'task':'T5.70','decision':'GO','approved_by':'la-lead','day':'2026-10-23',
            'plan_sha256':'a'*64,'max_run_vnd':100,'max_arm_vnd':50,'go_ref':'fixture only'}

    def grant(self, doc=None):
        raw=json.dumps(self.doc if doc is None else doc).encode()
        self.path.write_bytes(raw);self.path.chmod(0o600)
        sha=digest(raw)
        (self.root/'status/lead-checks.md').write_text('T5.70 GO-SHA256: '+sha+'\n')
        return ApprovalFile(self.path,sha,self.root)

    def test_published_exact_file_and_plan_only(self):
        grant=self.grant()
        self.assertEqual(grant.verify(self.plan,'2026-10-23'),self.doc)
        for changed in ({'day':'2026-10-24'},{'decision':'PROPOSED'},{'approved_by':'la-po'},
                        {'max_run_vnd':101},{'max_arm_vnd':True},{'plan_sha256':'b'*64}):
            with self.subTest(changed=changed),self.assertRaises(ValueError):
                self.grant({**self.doc,**changed}).verify(self.plan,'2026-10-23')

    def test_missing_publication_revoke_modified_symlink_and_permissions(self):
        for case in ('unpublished','revoked','changed','symlink','permissions'):
            with self.subTest(case=case):
                grant=self.grant()
                if case=='unpublished':(self.root/'status/lead-checks.md').write_text('proposal only')
                if case=='revoked':
                    with (self.root/'status/lead-checks.md').open('a') as f:f.write('T5.70 REVOKE-SHA256: '+grant.sha256)
                if case=='changed':self.path.write_bytes(self.path.read_bytes()+b' ')
                if case=='symlink':
                    link=self.root/'link';link.symlink_to(self.path)
                    grant=replace(grant,path=link)
                if case=='permissions':self.path.chmod(0o644)
                with self.assertRaises(ValueError):grant.verify(self.plan,'2026-10-23')

    def test_cli_closed_before_any_file_environment_or_process_io(self):
        with patch.object(t570_cli.entry,'LIVE_ENTRYPOINT_ENABLED',False), \
             patch.object(Path,'read_text',side_effect=AssertionError('no file read')), \
             patch('subprocess.Popen',side_effect=AssertionError('no process')), \
             patch('socket.socket',side_effect=AssertionError('no socket')):
            with self.assertRaisesRegex(ValueError,'live_entrypoint_closed'):
                t570_cli.main(['--run','--pricing','missing','--plan','missing',
                              '--max-run-vnd','100','--max-arm-vnd','50'])

    def test_harness_override_never_changes_product_config(self):
        cfg=load_config(ROOT/'config/config.toml');before=deepcopy(cfg.as_dict())
        original_bytes=cfg.path.read_bytes()
        original_policy=cfg.policy
        effective=harness_config(cfg)
        from server.voice.config import VoiceConfig
        voice=VoiceConfig.from_toml(effective.as_dict())
        self.assertEqual(voice.tts.engine,'vieneu_local')
        self.assertIsNone(voice.tts.fallback)
        self.assertFalse(voice.tts.hedge_first_s);self.assertFalse(voice.tts.hedge_rest_s)
        self.assertEqual(cfg.as_dict(),before)
        self.assertEqual(cfg.policy,original_policy)
        self.assertFalse(effective.policy.hedge_enabled)
        self.assertIs(effective.brain['policy']['hedge_enabled'],False)
        self.assertEqual(effective.session_policy.max_context_chars,cfg.session_policy.max_context_chars)
        self.assertEqual(effective.session_policy.max_history_turns,cfg.session_policy.max_history_turns)
        self.assertEqual(cfg.path.read_bytes(),original_bytes)
        self.assertTrue(cfg.session_policy.observe);self.assertTrue(cfg.session_policy.memory)
        for name in ('observe','memory','voice_commands'):
            self.assertIs(getattr(effective.session_policy,name),False)
            self.assertIs(effective.as_dict()['brain']['policy'][name],False)
        effective.brain['policy']['observe']=True
        self.assertEqual(cfg.as_dict(),before)
        self.assertEqual(tts_privacy_fields(effective),{'tts':'trong máy','tts_mode':'local'})


class EnvironmentTests(unittest.IsolatedAsyncioTestCase):
    async def test_startup_pair_cleanup_allowlists_and_socket(self):
        current={'compute_pids':[],'listening':False}
        guard=EnvironmentGuard(lambda port:{**current,'port':port},server_pid=10)
        await guard.check('before_startup')
        current['compute_pids']=[10,11]
        await guard.check('before_pair',{'vieneu':{'pid':11}})
        current['compute_pids']=[10,11,99]
        with self.assertRaisesRegex(ValueError,'environment_not_clean'):
            await guard.check('before_pair',{'vieneu':{'pid':11}})
        current['compute_pids']=[];current['listening']=True
        with self.assertRaises(ValueError):await guard.check('before_startup')
        current['listening']=False
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
            socket=Path(td)/'vieneu.sock';socket.touch()
            with self.assertRaises(ValueError):await guard.check('after_child_exit',runtime_dir=td)
            socket.unlink()  # chỉ file fixture của test
            self.assertTrue((await guard.check('after_child_exit',runtime_dir=td))['ok'])

    async def test_probe_failure_and_invalid_shape_fail_closed(self):
        for probe in (lambda port:{'compute_pids':[True],'port':port,'listening':False},
                      lambda port:(_ for _ in ()).throw(RuntimeError('private argv'))):
            guard=EnvironmentGuard(probe)
            with self.assertRaisesRegex(ValueError,'environment_probe_failed'):
                await guard.check('before_startup')
            self.assertNotIn('private argv',str(guard.checks))


class ParentTests(unittest.IsolatedAsyncioTestCase):
    async def test_settle_only_after_exit_gpu_socket_and_all_three_offsets(self):
        for bad in (None,'alive','gpu','socket'):
            with self.subTest(bad=bad),tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
                root=Path(td);runtime=root/'data'/('t570-'+'a'*12);runtime.mkdir(parents=True)
                if bad=='socket':(runtime/'vieneu.sock').touch()
                ledger=BudgetLedger(root/'ledger.sqlite3',cap_vnd=20000)
                await ledger.reserve('r',20);ledger.settle('r',10,'estimated')
                plan={'sha256':'a'*64,'max_run_vnd':100,'max_arm_vnd':50,
                      'execution':{'port':18770,'settle_s':[0,30,120]}}
                config=SimpleNamespace(main_root=root,cost={'credit_to_vnd':3250})
                clean=dict(pending_ids=[],reserved_count=0,reserved_vnd=0,engine_pending=False,
                           speech_pending=False,voice_pending=False,draft_pending=False)
                report={'plan':plan,'child_shutdown':{'stopped':True},'final_drain':clean,
                        'ledger_requests':{'r':{}},'budget_state':{'day':ledger.day(),'owners':{'r':'A'},
                        'shop_baseline':'0','shop_delta':'0','reason':None}}
                process=SimpleNamespace(pid=10,poll=lambda:None if bad=='alive' else 0)
                guard=EnvironmentGuard(lambda port:{'compute_pids':[10] if bad=='gpu' else [],
                                                     'port':port,'listening':False})
                gets=[];waits=[];keys=[]
                def response(req):
                    gets.append(req.method)
                    return httpx.Response(200,json={'total_usage':str(Decimal(10)/Decimal(3250)*100)})
                async def wait(offset):waits.append(offset)
                def key():keys.append(1);return 'fixture-key'
                await finish_exited_child(config,plan,ledger,process,report,
                    SimpleNamespace(require=lambda:None,record={'day':ledger.day()}),
                    key,root/'result.json',environment=guard,transport=httpx.MockTransport(response),wait_until=wait)
                final=report['financial_finalization']
                if bad is None:
                    self.assertEqual(waits,[0,30,120]);self.assertEqual(gets,['GET']*3)
                    self.assertEqual(final['state'],'SNAPSHOTS_COMPLETE')
                    self.assertFalse(final['may_release_slot'])
                else:
                    self.assertEqual(gets,[]);self.assertEqual(keys,[]);self.assertEqual(waits,[])
                    self.assertTrue(final['state'].startswith('BLOCKED'))

    async def test_report_cannot_invent_ledger_request(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
            ledger=BudgetLedger(Path(td)/'ledger.sqlite3',cap_vnd=20000)
            plan={'sha256':'a'*64,'max_run_vnd':100,'max_arm_vnd':50}
            report={'plan':plan,'ledger_requests':{'missing':{}},'budget_state':{
                'day':ledger.day(),'owners':{'missing':'A'},'shop_baseline':'0','shop_delta':'0'}}
            with self.assertRaisesRegex(ValueError,'child_cohort_mismatch'):
                restored_budget(None,plan,ledger,report)
