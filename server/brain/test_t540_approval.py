"""GO/slot T5.40 chỉ JSON/HTTP/key giả; không đọc HOME thật hoặc mở socket."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import httpx
from server.brain import probe_t540 as probe
from server.brain import t540_guards as guards
from server.brain.t540_approval import ProbeApprovalFile
from . import test_probe_t540 as fixtures
Shop=fixtures.Shop


class GoTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixtures.ProbeTests.asyncSetUp
    run_probe=fixtures.ProbeTests.run_probe

    def grant(self, **changes):
        root=self.root/'approval';(root/'status').mkdir(parents=True,exist_ok=True)
        doc=dict(version=1,task='T5.40',decision='GO',approved_by='la-lead',day=self.ledger.day(),
            plan_sha256=self.plan['plan_sha256'],max_run_vnd='60',requests=3,
            key_path=probe.KEY_PATH,go_ref='OFFLINE-NOT-GO')
        doc.update(changes)
        path=root/'go.json';raw=json.dumps(doc).encode();path.write_bytes(raw);path.chmod(0o600)
        digest=probe.sha(raw)
        (root/'status/lead-checks.md').write_text('T5.40 GO-SHA256: '+digest+'\n')
        return ProbeApprovalFile(path,digest,root)

    async def test_published_go_three_posts_release_and_no_reuse_of_fence(self):
        approval=self.grant();shop=Shop()
        result=await self.run_probe(shop,approval=approval)
        self.assertEqual((result['state'],result['post_count']),('complete',3))
        self.assertEqual(result['approval_sha256'],approval.sha256)
        self.assertTrue(result['slot_released']);self.assertFalse((self.root/'api-slot').exists())
        self.assertIsNone(result['financial_finalization']['billing_window_complete'])
        with self.assertRaisesRegex(FileExistsError,'run_artifact_exists'):
            await self.run_probe(shop,approval=approval)
        self.assertEqual(len(shop.posts),3)

    async def test_wrong_scope_or_cap_never_key_http_fence_or_slot(self):
        cases=[dict(task='T5.70'),dict(version=True),dict(day='2000-01-01'),
            dict(decision='PROPOSED'),dict(approved_by='la-qa'),dict(plan_sha256='0'*64),
            dict(max_run_vnd='61'),dict(max_run_vnd='59'),dict(max_run_vnd=True),
            dict(max_run_vnd='NaN'),dict(max_run_vnd='Infinity'),dict(requests=True),
            dict(requests=4),dict(key_path='~/.config/shopaikey/key'),dict(go_ref='different')]
        for case in cases:
            with self.subTest(case=case),self.assertRaises(ValueError):
                await self.run_probe(lambda r:self.fail('HTTP'),key_reader=lambda:self.fail('key'),approval=self.grant(**case))
        self.assertFalse((self.root/'api-slot').exists());self.assertFalse((self.root/'fence').exists())

    async def test_unpublished_revoked_changed_permissions_symlink_duplicate(self):
        for case in ('unpublished','revoked','changed','mode','symlink','duplicate'):
            approval=self.grant();publication=approval.main_root/'status/lead-checks.md'
            if case=='unpublished':publication.write_text('T5.70 GO-SHA256: '+approval.sha256)
            if case=='revoked':publication.write_text(publication.read_text()+'T5.40 REVOKE-SHA256: '+approval.sha256)
            if case=='changed':approval.path.write_bytes(approval.path.read_bytes()+b' ')
            if case=='mode':approval.path.chmod(0o644)
            if case=='symlink':
                link=approval.main_root/'link';link.symlink_to(approval.path);approval=replace(approval,path=link)
            if case=='duplicate':
                raw=approval.path.read_bytes().replace(b'{',b'{"version":1,',1)
                approval.path.write_bytes(raw);approval=replace(approval,sha256=probe.sha(raw))
                publication.write_text('T5.40 GO-SHA256: '+approval.sha256)
            with self.subTest(case=case),self.assertRaises(ValueError):
                await self.run_probe(lambda r:self.fail('HTTP'),approval=approval)
        self.assertFalse((self.root/'api-slot').exists())

    async def test_revoked_after_post_blocks_new_io_but_settles_and_releases(self):
        shop=Shop();approval=self.grant();gets=[]
        async def wire(req):
            if req.method=='GET':gets.append(req.url.path)
            res=await shop(req)
            if req.method=='POST':
                p=approval.main_root/'status/lead-checks.md'
                p.write_text(p.read_text()+'T5.40 REVOKE-SHA256: '+approval.sha256)
            return res
        result=await self.run_probe(wire,approval=approval)
        self.assertEqual(len(shop.posts),1);self.assertEqual(len(gets),2) # pricing + baseline only
        self.assertTrue(result['slot_released']);self.assertEqual(result['state'],'blocked_finalization')
        self.assertEqual(len(self.ledger.snapshot()['requests']),1)
        self.assertEqual(next(iter(self.ledger.snapshot()['requests'].values()))['status'],'estimated')

    async def test_mock_requires_explicit_reader_before_any_io_even_fake_home(self):
        with patch.object(probe,'PinnedKey',side_effect=AssertionError('default key reader forbidden')):
            with self.assertRaisesRegex(ValueError,'fixture_key_reader_required'):
                await self.run_probe(lambda r:self.fail('HTTP'),key_reader=None)
        self.assertFalse((self.root/'api-slot').exists())

    async def test_falsey_callable_fixture_never_falls_back_to_home_key(self):
        class Reader:
            def __bool__(self):return False
            def __call__(self):return 'fixture-only'
        with patch.object(probe,'PinnedKey',side_effect=AssertionError('Must use injected reader')):
            result=await self.run_probe(Shop(),key_reader=Reader())
        self.assertEqual(result['post_count'],3)
        self.assertTrue(result['slot_released'])

    async def test_nonmock_enabled_still_requires_approval_file_before_io(self):
        with patch.object(guards,'LIVE_PROBE_ENABLED',True),patch.object(probe,'PinnedKey',side_effect=AssertionError('key')):
            with self.assertRaisesRegex(ValueError,'GO_file_required'):
                await probe.execute(self.plan,self.images,self.cfg,go_ref='just text',
                    expected_plan=self.plan['plan_sha256'],max_run_vnd=60)

    async def test_enabled_nonmock_rejects_invalid_go_before_ledger_key_or_http(self):
        self.assertIs(guards.LIVE_PROBE_ENABLED, True)
        for case in ('missing', 'unpublished', 'revoked', 'changed', 'wrong_plan', 'wrong_day', 'cap61'):
            approval = self.grant(**({'plan_sha256': '0'*64} if case == 'wrong_plan' else
                {'day': '2000-01-01'} if case == 'wrong_day' else
                {'max_run_vnd': '61'} if case == 'cap61' else {}))
            publication = approval.main_root/'status/lead-checks.md'
            if case == 'missing': approval.path.unlink()
            if case == 'unpublished': publication.write_text('')
            if case == 'revoked': publication.write_text(publication.read_text()+'T5.40 REVOKE-SHA256: '+approval.sha256+'\n')
            if case == 'changed': approval.path.write_bytes(approval.path.read_bytes()+b' ')
            cfg = replace(self.cfg, main_root=approval.main_root)
            with self.subTest(case=case), \
                 patch.object(probe, 'BudgetLedger', side_effect=AssertionError('ledger before GO')), \
                 patch.object(probe, 'PinnedKey', side_effect=AssertionError('key before GO')), \
                 patch.object(probe.httpx, 'AsyncClient', side_effect=AssertionError('HTTP before GO')):
                with self.assertRaises(ValueError):
                    await probe.execute(self.plan, self.images, cfg,
                        go_ref='OFFLINE-NOT-GO', expected_plan=self.plan['plan_sha256'],
                        max_run_vnd=60, approval=approval, clean_before=True,
                        fence=self.root/'fence', output=self.root/'result.json', slot_path=self.root/'api-slot')
            self.assertFalse((self.root/'fence').exists())
            self.assertFalse((self.root/'api-slot').exists())

    async def test_cleanup_close_failure_holds_slot_and_records_no_success(self):
        with patch.object(probe.BrainEngine,'aclose',side_effect=RuntimeError('fixture private')):
            result=await self.run_probe(Shop())
        self.assertFalse(result['slot_released']);self.assertTrue((self.root/'api-slot').exists())
        self.assertEqual(result['state'],'blocked_cleanup')
        self.assertEqual(result['cleanup_error_type'],'RuntimeError')
        self.assertNotIn('fixture private',json.dumps(result))

    async def test_reserved_after_run_blocks_release(self):
        shop=Shop()
        async def wire(req):
            result=await shop(req)
            if req.method=='POST' and len(shop.posts)==3:
                await self.ledger.reserve('pending-outside-run',1)
            return result
        result=await self.run_probe(wire)
        self.assertFalse(result['slot_released']);self.assertTrue((self.root/'api-slot').exists())
        self.assertEqual(result['cleanup']['reserved_count'],1)

    async def test_slot_replaced_by_other_owner_is_never_removed(self):
        shop=Shop()
        async def wire(req):
            result=await shop(req)
            if req.method=='POST':
                path=self.root/'api-slot';path.rename(self.root/'our-slot-saved')
                path.write_text('{"owner":"different fixture"}')
            return result
        result=await self.run_probe(wire)
        self.assertFalse(result['slot_released'])
        self.assertEqual((self.root/'api-slot').read_text(),'{"owner":"different fixture"}')

    async def test_probe_release_never_releases_t570_or_incomplete_transport(self):
        from server.brain.t570_slot import RunSlot
        for task,cleanup in [('T5.70',dict(provider_closed=True,engine_pending=False,pending_ids=[],reserved_count=0)),
                ('T5.40',dict(provider_closed=False,engine_pending=False,pending_ids=[],reserved_count=0)),
                ('T5.40',dict(provider_closed=True,engine_pending=True,pending_ids=[],reserved_count=0)),
                ('T5.40',dict(provider_closed=True,engine_pending=False,pending_ids=['pending'],reserved_count=0))]:
            with self.subTest(task=task,cleanup=cleanup):
                path=self.root/('slot-'+str(len(list(self.root.iterdir()))))
                slot=RunSlot(path,day=self.ledger.day)
                slot.acquire(task=task,go_ref='fixture',plan_sha256='a'*64,port=None if task=='T5.40' else 8783,
                    ledger_day=self.ledger.day(),clean_before=True,daily_remaining_vnd=100,max_run_vnd=60)
                try:
                    with self.assertRaises(ValueError):slot.release_probe(cleanup=cleanup)
                    self.assertTrue(path.exists())
                finally:slot.abandon_handle()


class CliTests(unittest.TestCase):
    def test_cli_closed_even_with_go_file(self):
        with patch.object(guards,'LIVE_PROBE_ENABLED',False), \
             patch.object(probe,'build_plan',side_effect=AssertionError('plan/key/network')):
            with self.assertRaisesRegex(SystemExit,'live_probe_closed'):
                probe.main(['--run','--go-file','fixture.json','--go-sha256','a'*64,'--clean-before'])

    def test_enabled_cli_needs_file_hash_and_cleanup_ack(self):
        self.assertIs(guards.LIVE_PROBE_ENABLED,True)
        with patch.object(probe,'build_plan',side_effect=AssertionError('plan/key/network')):
            for extra in ([],['--go-ref','not authorization'],['--go-file','f','--go-sha256','a'*64]):
                with self.subTest(extra=extra),self.assertRaisesRegex(SystemExit,'GO_file_hash_and_clean_before_required'):
                    probe.main(['--run',*extra])

    def test_enabled_cli_binds_file_hash_plan_cap_and_cleanup_flag(self):
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import AsyncMock
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root=Path(tmp);path=root/'go.json';calls=[]
            async def fake_execute(plan,images,cfg,**kw):
                calls.append(kw)
                self.assertIsInstance(kw['approval'],ProbeApprovalFile)
                self.assertEqual(kw['approval'].path,path)
                self.assertEqual(kw['approval'].sha256,'b'*64)
                self.assertEqual(kw['approval'].main_root,root)
                self.assertEqual(kw['expected_plan'],'a'*64)
                self.assertEqual(kw['max_run_vnd'],'60')
                self.assertTrue(kw['clean_before'])
                self.assertEqual(kw['output'],root/'result.json')
                self.assertEqual(kw['fence'],root/'fence')
                return dict(state='fixture-not-run',post_count=0,slot_released=False)
            with patch.object(probe,'build_plan',return_value=({}, {}, SimpleNamespace(main_root=root))), \
                 patch.object(probe,'execute',side_effect=fake_execute):
                probe.main(['--run','--go-file',str(path),'--go-sha256','b'*64,'--expected-plan','a'*64,
                            '--max-run-vnd','60','--go-ref','fixture','--clean-before',
                            '--pricing-file',str(root/'pricing.json'),'--output',str(root/'result.json'),
                            '--fence',str(root/'fence')])
            self.assertEqual(len(calls),1)
