"""Đường report/fence là một phần plan GO; chỉ CPU/HTTP/key giả."""
import copy
import unittest
from unittest.mock import patch
import httpx
from . import probe_t540 as P
from . import test_probe_t540 as F


class RunPathsTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = F.ProbeTests.asyncSetUp

    async def execute(self, plan=None, **kw):
        plan = plan or self.plan
        return await P.execute(plan,self.images,self.cfg,go_ref='fixture',
            expected_plan=plan['plan_sha256'],max_run_vnd=60,
            transport=httpx.MockTransport(lambda r:self.fail('HTTP forbidden')),
            key_reader=lambda:self.fail('key forbidden'),ledger=self.ledger,
            slot_path=self.root/'api-slot',clean_before=True,**kw)

    async def test_each_path_change_changes_plan_hash(self):
        for field in ('output','fence'):
            paths=dict(output=self.root/'result.json',fence=self.root/'fence')
            paths[field]=self.root/(field+'-20261025')
            other,images,cfg=P.build_plan(F.ROOT,pricing_file=self.pricing_file,**paths)
            self.assertNotEqual(other['plan_sha256'],self.plan['plan_sha256'])
            self.assertEqual(other['run_paths'][field],str(paths[field]))
            P.guards.verify_plan(other,images,cfg)

    async def test_execute_mismatched_paths_blocks_before_ledger_key_http_slot(self):
        for field in ('output','fence'):
            with self.subTest(field=field), \
                 patch.object(P,'BudgetLedger',side_effect=AssertionError('ledger')), \
                 patch.object(P,'PinnedKey',side_effect=AssertionError('key constructor')), \
                 self.assertRaisesRegex(ValueError,'run_paths_mismatch'):
                await self.execute(**{field:self.root/'not-in-plan'})
        self.assertFalse((self.root/'api-slot').exists())
        self.assertEqual(self.ledger.snapshot()['requests'],{})

    async def test_existing_output_or_fence_is_never_overwritten(self):
        for field in ('output','fence'):
            paths=dict(output=self.root/(field+'-report'),fence=self.root/(field+'-fence'))
            plan,_,_=P.build_plan(F.ROOT,pricing_file=self.pricing_file,**paths)
            paths[field].write_bytes(b'IMMUTABLE HISTORY 24/10\n')
            before=paths[field].read_bytes()
            with self.subTest(field=field),self.assertRaisesRegex(FileExistsError,'run_artifact_exists'):
                await self.execute(plan)
            self.assertEqual(paths[field].read_bytes(),before)
            other='fence' if field=='output' else 'output'
            self.assertFalse(paths[other].exists())
            self.assertFalse((self.root/'api-slot').exists())
        self.assertEqual(self.ledger.snapshot()['requests'],{})

    async def test_removed_or_tampered_paths_cannot_reuse_plan(self):
        changed=copy.deepcopy(self.plan);changed['run_paths']['output']=str(self.root/'new')
        with self.assertRaisesRegex(ValueError,'plan_changed'):await self.execute(changed)
        changed=copy.deepcopy(self.plan);changed.pop('run_paths')
        changed['plan_sha256']=P.sha(P.canonical({k:v for k,v in changed.items() if k!='plan_sha256'}))
        with self.assertRaisesRegex(ValueError,'run_paths_required'):await self.execute(changed)

    async def test_paths_missing_outside_alias_or_symlink_rejected(self):
        (self.root/'link').symlink_to(self.root/'missing')
        cases=[(None,self.root/'f'),('/outside-checkout.json',self.root/'f'),
               (self.root/'same',self.root/'same'),(self.root/'link',self.root/'f')]
        for output,fence in cases:
            with self.subTest(output=output),self.assertRaises(ValueError):
                P.build_plan(F.ROOT,pricing_file=self.pricing_file,output=output,fence=fence)

    async def test_cli_requires_both_paths_before_build(self):
        for flags in ([],['--output','new.json'],['--fence','new.fence']):
            with self.subTest(flags=flags),patch.object(P,'build_plan',side_effect=AssertionError('build')):
                with self.assertRaisesRegex(SystemExit,'output_and_fence_required'):
                    P.main(['--pricing-file',str(self.pricing_file),*flags])
