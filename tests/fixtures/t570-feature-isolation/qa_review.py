"""QA CPU riêng: chạy từ checkout ghim với PYTHONPATH=.; mọi port ngoài đều giả."""
import unittest
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch

from server.brain import t570_entrypoint as entry
from server.brain import test_t570_entrypoint as fixture
from server.brain.t570_plan import canonical, digest


class FeatureGuardReview(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixture.EntryTests.asyncSetUp
    ports = fixture.EntryTests.ports
    fake_readiness_wait = fixture.EntryTests.fake_readiness_wait
    run_exp = fixture.EntryTests.run_exp

    def fenced(self):
        from contextlib import ExitStack
        stack = ExitStack()
        for name in ('RunSlot', 'Journal', 'PinnedKey'):
            stack.enter_context(patch.object(entry, name, side_effect=AssertionError('external fence: ' + name)))
        return stack

    async def test_false_requires_boolean_on_each_effective_surface(self):
        effective = entry.harness_config(self.cfg)
        for feature in ('observe', 'memory', 'voice_commands'):
            for value in (True, 0, None):
                for surface in ('parsed', 'raw'):
                    with self.subTest(feature=feature, value=value, surface=surface):
                        if surface == 'parsed':
                            bad = replace(effective, session_policy=replace(effective.session_policy, **{feature: value}))
                        else:
                            raw = deepcopy(effective.brain)
                            raw['policy'][feature] = value
                            bad = replace(effective, brain=raw)
                        with self.fenced(), patch.object(entry, 'harness_config', return_value=bad):
                            with self.assertRaisesRegex(ValueError, 'measurement_features_or_key_changed'):
                                await self.run_exp(self.ports())
                        self.assertEqual(self.calls, [])
                        self.assertFalse((fixture.Path(self.tmp.name) / 'result.json').exists())
                        self.assertFalse((fixture.Path(self.tmp.name) / 'data').exists())

    async def test_extra_or_wrong_manifest_key_cannot_be_resealed(self):
        original = deepcopy(self.plan)
        false_table = {'observe': False, 'memory': False, 'voice_commands': False}
        malformed = [False, [], {**false_table, 'extra': False},
                     {k: v for k, v in false_table.items() if k != 'memory'},
                     {**false_table, 'memory': 'false'}, {**false_table, 'voice_commands': 0}]
        for value in malformed:
            with self.subTest(value=value):
                self.plan = deepcopy(original)
                self.plan['harness_feature_override'] = value
                self.plan['sha256'] = digest(canonical({k: v for k, v in self.plan.items() if k != 'sha256'}))
                with self.fenced():
                    with self.assertRaisesRegex(ValueError, 'harness_feature_override_not_pinned'):
                        await self.run_exp(self.ports())
                self.assertEqual(self.calls, [])
                self.assertFalse((fixture.Path(self.tmp.name) / 'data').exists())

    async def test_override_preserves_other_policy_and_detaches_nested_brain_data(self):
        from dataclasses import fields
        original = self.cfg
        raw_before = deepcopy(original.as_dict())
        bytes_before = original.path.read_bytes()
        effective = entry.harness_config(original)
        for field in fields(original.session_policy):
            if field.name not in entry.HARNESS_FEATURE_OVERRIDE:
                self.assertEqual(getattr(effective.session_policy, field.name), getattr(original.session_policy, field.name))
        self.assertEqual(effective.policy, original.policy)
        self.assertEqual(effective.cost, original.cost)
        effective.brain['model_key_paths']['fixture-only-model'] = 'fixture-only-not-a-key'
        self.assertEqual(original.as_dict(), raw_before)
        self.assertEqual(original.path.read_bytes(), bytes_before)
        self.assertFalse(entry.LIVE_ENTRYPOINT_ENABLED)


if __name__ == '__main__':
    unittest.main(verbosity=2)
