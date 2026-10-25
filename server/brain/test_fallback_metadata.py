"""T5.57: nguồn thắng khác tổng nguồn tính tiền; không app/GPU/key/network."""
import asyncio
from pathlib import Path
import tempfile
import unittest
from dataclasses import replace

from server.brain.cost_tracker import CostTracker, TrackedGate
from server.brain.engine import BrainEngine, Policy
from server.brain.fallback import CircuitBreaker, FallbackPolicy, FallbackTarget
from server.brain.ledger import BudgetLedger
from server.brain.model_catalog import ModelCatalog
from server.brain.profiles import load_profiles
from server.brain.session import BrainSession
from server.brain.test_fallback import FixtureProvider, RATE, BACKUP_RATE, until
from server.brain.test_runtime import MODEL
from server.brain.test_session import FakeContext, FakeVoice
from server.brain import test_session as session_fixtures
from server.brain.test_observe_budget import FakeClock
from server.brain.testing_timers import ManualTimers

ROOT = Path(__file__).resolve().parents[2]
MESSAGE = 'Nguồn trả lời chính đang lỗi. Đang thử nguồn dự phòng; tiền vẫn tính trong trần ngày chung.'


class MetadataTests(unittest.IsolatedAsyncioTestCase):
    partial = session_fixtures.SessionTests.partial
    final = session_fixtures.SessionTests.final
    draft_ready = session_fixtures.SessionTests.draft_ready

    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger = BudgetLedger(Path(self.tmp.name)/'ledger', cap_vnd=1000)
        self.ledger.clock = FakeClock()
        self.primary, self.backup = FixtureProvider('http_503'), FixtureProvider()
        self.ctx, self.voice = FakeContext(), FakeVoice()
        self.circuit = CircuitBreaker(FallbackPolicy(enabled=True), clock=self.ledger.clock.mono)
        self.target = FallbackTarget(self.backup, 'fixture-backup', BACKUP_RATE,
                                     model_name='Model kiểm thử dự phòng')
        self.engine = BrainEngine(self.primary, self.ledger, {MODEL: RATE}, Policy(hedge_enabled=False),
                                  fallback_target=self.target, fallback_circuit=self.circuit, timers=ManualTimers())
        self.models = ModelCatalog({MODEL: RATE}, {}, key_present=lambda p: False)
        self.brain = BrainSession(self.ctx, self.voice, self.engine, load_profiles(ROOT/'profiles'), models=self.models)
        self.voice.brain = self.brain

    async def asyncTearDown(self):
        self.primary.release.set(); self.backup.release.set()
        async with asyncio.timeout(session_fixtures.FIXTURE_TIMEOUT_S):
            await self.brain.close()
            await self.engine.wait_drained()

    def done(self):
        return [m for m in self.ctx.messages if m['type'] == 'assistant_done'][-1]

    def check_source(self, provider, is_fallback):
        done = self.done(); row = self.brain._cost()['last']
        self.assertEqual(done['fallback_tried'], row['fallback_tried'])
        self.assertEqual(done['answered_provider'], provider)
        self.assertIs(done['answered_provider_is_fallback'], is_fallback)
        self.assertEqual(row['provider'], provider)
        self.assertIs(row['provider_is_fallback'], is_fallback)
        resumed = next(m for m in self.brain.resume_messages() if m['type'] == 'cost')
        self.assertEqual(resumed['rows'][-1]['fallback_tried'], row['fallback_tried'])
        self.assertEqual(resumed['rows'][-1]['provider'], provider)
        self.assertIs(resumed['rows'][-1]['provider_is_fallback'], is_fallback)

    async def test_fallback_winner_resume_notice_catalog_and_no_direct_selection(self):
        await self.final(self.partial())
        self.check_source('fixture_backup', True)
        row = self.brain._cost()['last']
        self.assertEqual(set(row['llm_by_provider']), {'shopaikey', 'fixture_backup'})
        self.assertEqual(row['llm_vnd'], sum(p['vnd'] for p in row['llm_by_provider'].values()))
        notice = next(m for m in self.ctx.messages if m.get('code') == 'llm_provider_fallback')
        self.assertEqual((notice['turn'], notice['provider'], notice['message']), (1, 'fixture_backup', MESSAGE))
        item = next(r for r in self.brain.model_catalog() if r['id'] == 'fixture-backup')
        self.assertEqual(set(item), {'id', 'name', 'available', 'reason', 'est_vnd_per_turn'})
        self.assertEqual(item['name'], 'Model kiểm thử dự phòng')
        self.assertFalse(item['available']); self.assertEqual(item['reason'], 'fallback_only')
        self.assertGreater(item['est_vnd_per_turn'], 0)
        self.assertEqual(self.brain.apply_settings(light_model='fixture-backup'), set())
        self.assertNotIn('fixture-backup', {r['id'] for r in self.models.rows()})

    async def test_discarded_backup_draft_and_late_end_do_not_replace_primary_answer(self):
        await self.brain.on_voice_event(self.partial()); await self.draft_ready()
        self.assertIsNone(self.brain._cost()['last']['provider'])  # Chưa promote.
        old = self.brain.draft.cost_run
        old_id = next(rid for rid, info in self.brain.costs.requests.items()
                      if info['kind'] == 'llm' and info.get('provider') == 'fixture_backup')
        await self.brain.on_voice_event({'type': 'user.speech_resume', 'turn': 1, 'utt_id': 1})
        self.primary.outcome = 'complete'
        await self.final(self.partial(2, 'Câu hỏi đã đổi.'))
        self.check_source('shopaikey', False)
        self.assertTrue(old.discarded)
        self.assertTrue(self.done()['fallback_tried'])
        row = self.brain._cost()['last']
        self.assertIn('fixture_backup', row['llm_by_provider'])
        self.assertGreater(row['discarded_vnd'], 0)
        self.engine.trace({'type': 'attempt_end', 'attempt_id': old_id, 'provider': 'fixture_backup',
                           'model': 'fixture-backup', 'discard_reason': 'superseded'})
        await asyncio.sleep(0)
        self.check_source('shopaikey', False)

    async def test_both_fail_no_winner_never_claim_backup_answer(self):
        self.backup.outcome = 'http_503'
        await self.final(self.partial())
        self.check_source(None, None)
        self.assertTrue(self.done()['interrupted'])
        self.assertTrue(self.done()['fallback_tried'])
        self.assertEqual(set(self.brain._cost()['last']['llm_by_provider']), {'shopaikey', 'fixture_backup'})

    async def test_notice_throttled_but_each_turn_keeps_persistent_source(self):
        self.circuit.policy = replace(self.circuit.policy, failure_window_s=120)
        await self.final(self.partial(turn=1))
        await self.final(self.partial(turn=2))
        notices = lambda: [m for m in self.ctx.messages if m.get('code') == 'llm_provider_fallback']
        self.assertEqual(len(notices()), 1)
        self.check_source('fixture_backup', True)
        self.ledger.clock.advance(60)
        await self.final(self.partial(turn=3))
        self.assertEqual([n['turn'] for n in notices()], [1, 3])
        # Circuit đã mở: lượt sau đi thẳng dự phòng, vẫn có metadata.
        await self.final(self.partial(turn=4))
        self.assertEqual(self.primary.calls, 3)
        self.check_source('fixture_backup', True)

    async def test_catalog_rejects_missing_or_control_character_name(self):
        for name in ('', ' ', '\nmodel', 'x'*129, None):
            with self.subTest(name=name), self.assertRaises(ValueError): replace(self.target, model_name=name)
        self.engine.policy = replace(self.engine.policy, max_output_tokens=240)
        larger = next(r for r in self.brain.model_catalog() if r['id'] == 'fixture-backup')
        self.engine.policy = replace(self.engine.policy, max_output_tokens=60)
        smaller = next(r for r in self.brain.model_catalog() if r['id'] == 'fixture-backup')
        self.assertGreater(larger['est_vnd_per_turn'], smaller['est_vnd_per_turn'])

    async def test_disabled_has_no_new_fields_catalog_or_notice(self):
        await self.brain.close()
        self.primary.outcome = 'complete'
        self.engine = BrainEngine(self.primary, self.ledger, {MODEL: RATE}, Policy(hedge_enabled=False), timers=ManualTimers())
        self.ctx, self.voice = FakeContext(), FakeVoice()
        self.brain = BrainSession(self.ctx, self.voice, self.engine, load_profiles(ROOT/'profiles'), models=self.models)
        self.voice.brain = self.brain
        await self.final(self.partial())
        for row in (self.brain._cost()['last'], *self.brain._cost(include_rows=True)['rows']):
            self.assertNotIn('fallback_tried', row)
            self.assertNotIn('provider', row); self.assertNotIn('provider_is_fallback', row)
        self.assertNotIn('fallback_tried', self.done())
        self.assertNotIn('answered_provider', self.done())
        self.assertNotIn('answered_provider_is_fallback', self.done())
        self.assertEqual(self.brain.model_catalog(), self.models.rows())
        self.assertFalse([m for m in self.ctx.messages if m.get('code') == 'llm_provider_fallback'])

    async def test_throttled_failed_attempt_still_reports_tried(self):
        await self.final(self.partial(turn=1))
        self.backup.outcome = 'http_503'
        await self.final(self.partial(turn=2))
        self.check_source(None, None)
        self.assertTrue(self.done()['fallback_tried'])
        self.assertEqual(len([m for m in self.ctx.messages if m.get('code') == 'llm_provider_fallback']), 1)

    async def test_primary_only_and_backup_budget_denied_are_not_tried(self):
        self.primary.outcome = 'complete'
        await self.final(self.partial(turn=1))
        self.check_source('shopaikey', False)
        self.assertFalse(self.done()['fallback_tried'])
        self.primary.outcome = 'http_503'
        # Đủ giữ chỗ primary, không đủ backup sau khi primary lỗi giữ unknown.
        self.ledger.cap = type(self.ledger.cap)(str(self.ledger.snapshot()['total_vnd'])) + 10
        await self.final(self.partial(turn=2))
        self.check_source(None, None)
        self.assertFalse(self.done()['fallback_tried'])
        self.assertEqual(self.backup.calls, 0)

    async def test_observe_run_gains_turn_after_attempt_and_keeps_tried(self):
        run = self.brain.costs.run(None)
        self.brain.costs.register('observe-fixture', run, 'llm')
        self.brain.costs.trace({'type': 'attempt_start', 'attempt_id': 'observe-fixture',
                               'provider': 'fixture_backup', 'model': 'fixture-backup'})
        run.turn = 12
        self.brain.costs.finish(run, promoted=True)
        self.assertEqual(self.brain.costs.assistant_metadata(run), {
            'answered_provider': None, 'answered_provider_is_fallback': None, 'fallback_tried': True})
        self.assertTrue(self.brain._cost(12)['last']['fallback_tried'])
