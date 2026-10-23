"""So luật Android đã chốt với kết quả Python thật; không tự dựng output golden."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, AsyncMock

from .android_vector_oracle import evaluate
from .export_android_vectors import ROOT,BASE,INPUT,canonical,results,target


class VectorTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.cases={c['id']:c for c in json.loads(INPUT.read_text())['cases']}
        self.tmp=tempfile.TemporaryDirectory(dir=BASE);self.addCleanup(self.tmp.cleanup)

    async def run_case(self,id):
        # Mỗi case một DB riêng; pin định nghĩa input như Kotlin sẽ đọc.
        path=Path(tempfile.mkdtemp(prefix=id+'-',dir=self.tmp.name))
        return await evaluate(self.cases[id],ROOT,path)

    async def test_hour_independent_of_feature_flags_day_limit_zero_and_exact_edge(self):
        row=await self.run_case('day_cap_zero_and_duplicate')
        self.assertEqual([e['result'] for e in row['events']],[True,False,True,True,False])
        self.assertEqual(row['final']['day_vnd'],'5000')
        row=await self.run_case('hour_boundary_3599_3600')
        self.assertFalse(row['events'][4]['result'])
        self.assertTrue(row['events'][6]['result'])
        self.assertEqual(row['events'][4]['state']['hour_vnd'],'7000')
        self.assertEqual(row['final']['hour_vnd'],'3001')
        self.assertEqual(row['final']['day_vnd'],'3001')

    async def test_unknown_duplicate_and_promotion_metadata(self):
        row=await self.run_case('settle_unknown_duplicate')
        self.assertEqual(row['events'][4]['error'],'invalid_operation')
        self.assertEqual(row['final']['day_vnd'],'7.25')
        row=await self.run_case('spec_cap_promote')
        self.assertEqual([e['result'] for e in row['events']],[True,False,True,True,True])
        self.assertEqual(row['final']['day_vnd'],'89')
        self.assertTrue(all(r['bucket']=='fixture-sid:1:utt-1' for r in row['final']['requests']))

    async def test_reboot_and_rewind_do_not_free_hour_quota_early(self):
        for name in ('reboot_keeps_pending','wall_rewind_keeps_hour'):
            with self.subTest(name=name):
                row=await self.run_case(name)
                self.assertFalse(row['events'][-1]['result'])

    async def test_exact_price_cache_missing_and_bool_tokens(self):
        self.assertEqual((await self.run_case('price_all_cache'))['vnd'],'0.615875')
        self.assertIsNone(await self.run_case('price_missing_cache'))
        self.assertEqual(await self.run_case('price_bool_token'),{'error':'invalid_input'})

    async def test_prompt_real_loader_body_keeps_stt_separate_and_cache_opt_in(self):
        for profile in ('chung','code','nestwidget','viet-tai-lieu'):
            row=await self.run_case('prompt_'+profile)
            self.assertNotIn('initial_prompt',row['body'])
            self.assertNotIn('cache_control',json.dumps(row['body']))
            self.assertEqual(row['body']['thinking'],{'type':'disabled'})
        row=await self.run_case('prompt_cache')
        self.assertEqual(row['body']['system'][0]['cache_control'],{'type':'ephemeral','ttl':'5m'})
        self.assertEqual(await self.run_case('prompt_bad_profile'),{'error':'invalid_input'})

    async def test_reconciliation_keeps_unknown_and_separates_drain(self):
        row=await self.run_case('reconcile_unknown_included')
        self.assertEqual(row['ledger_vnd'],'20');self.assertFalse(row['within10'])
        row=await self.run_case('reconcile_reserved_arithmetic_pass')
        self.assertTrue(row['within10']);self.assertFalse(row['drain_clean'])
        self.assertFalse((await self.run_case('reconcile_over_ten'))['within10'])
        self.assertTrue((await self.run_case('reconcile_ten_percent'))['within10'])
        self.assertEqual((await self.run_case('reconcile_changed_day'))['error'],'scope_changed')

    async def test_headroom_never_grants_go(self):
        self.assertTrue((await self.run_case('go_fits'))['headroom_ok'])
        for name in ('go_fits','go_team_denied','go_local_denied'):
            result=await self.run_case(name)
            self.assertFalse(result['grants_go'])
            if name!='go_fits':self.assertFalse(result['headroom_ok'])

    async def test_deterministic_export_without_network_or_key(self):
        with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('offline')), \
             patch('server.brain.providers.stream',side_effect=AssertionError('offline')):
            a=canonical(await results());b=canonical(await results())
        self.assertEqual(a,b)
        self.assertEqual(len(json.loads(a)['vectors']),36)
        with self.assertRaises(ValueError):target(ROOT/'data/not-allowed')

    async def test_check_rejects_changed_oracle_and_artifact(self):
        from . import export_android_vectors as exporter
        release=Path(self.tmp.name)/'release';release.mkdir()
        raw=canonical({'schema_version':1,'vectors':[]})
        pins={'server/brain/ledger.py':exporter.sha(b'fixture source')}
        manifest={'oracle_revision':'a'*40,'source_sha256':pins,'files':{
            'vectors.json':exporter.sha(raw)},'vector_count':0}
        (release/'manifest.json').write_bytes(canonical(manifest))
        (release/'vectors.json').write_bytes(raw)
        with patch.object(exporter,'sources',return_value=pins), \
             patch.object(exporter.subprocess,'check_output',return_value=b'fixture source'), \
             patch.object(exporter,'results',AsyncMock(return_value=json.loads(raw))):
            await exporter.check(release)
            (release/'vectors.json').write_bytes(raw+b' ')
            with self.assertRaisesRegex(ValueError,'vector_artifact_changed'):await exporter.check(release)
        with patch.object(exporter,'sources',return_value={**pins,'new.py':'x'}):
            with self.assertRaisesRegex(ValueError,'oracle_source_changed'):await exporter.check(release)
