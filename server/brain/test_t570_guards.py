"""Cổng harness bằng dict/task giả; không health thật, model, socket hay key."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from . import t570_binding
from .t570_binding import RuntimeBinding


def healthy_fixture():
    return dict(status='ready',models={m:'loaded' for m in ('whisper','silero','vieneu')},
                warmup={'whisper_text_ok':True},vieneu={'state':'ready','pid':123},
                gpu={'free_mib':500},problems=[])


class ReadinessTests(unittest.IsolatedAsyncioTestCase):
    def binding(self, reader):
        reasons=[]
        with patch.object(t570_binding,'RuntimeFactory',side_effect=lambda *a,**k:SimpleNamespace()):
            binding=RuntimeBinding(None,{},SimpleNamespace(arm=lambda arm:None,stop=reasons.append),
                {'A':object(),'B':object()},None,health_reader=reader)
        return binding,reasons

    async def select(self,binding,arm='A',pair=1):
        await binding.select(dict(pair=pair,case_id='D02'),arm,binding.catalogs[arm],
                             SimpleNamespace(arm=arm),None)

    async def test_recheck_each_pair_and_arm_no_cached_startup(self):
        states=iter([healthy_fixture(),healthy_fixture(),{**healthy_fixture(),'status':'degraded'}])
        binding,reasons=self.binding(lambda:next(states))
        await self.select(binding)
        await self.select(binding,'B')
        with self.assertRaisesRegex(ValueError,'voice_not_ready_before_pair'):
            await self.select(binding,'A',2)
        self.assertIsNone(binding.active)
        self.assertEqual([r['ok'] for r in binding.readiness_checks],[True,True,False])
        self.assertEqual(reasons,['voice_not_ready_before_pair'])

    async def test_exception_invalid_or_missing_health_fail_closed(self):
        def fail():raise RuntimeError('private health detail')
        for reader in (fail,lambda:None,lambda:{},None):
            with self.subTest(reader=reader):
                binding,reasons=self.binding(reader)
                with self.assertRaisesRegex(ValueError,'voice_not_ready_before_pair'):
                    await self.select(binding)
                self.assertIsNone(binding.active)
                self.assertEqual(reasons,['voice_not_ready_before_pair'])
                self.assertNotIn('private health detail',str(binding.readiness_checks))
