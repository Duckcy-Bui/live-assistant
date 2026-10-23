"""L-46: N03 qua session/engine/provider/ledger thật, HTTP và đồng hồ giả."""
import asyncio
from pathlib import Path
import tempfile
import unittest

from server.brain.engine import Policy
from server.brain.ledger import BudgetLedger, TurnBudgetGate
from server.brain import test_after_text_deadline as fixtures
from server.brain.test_runtime import MODEL


class AdmissionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger = BudgetLedger(Path(self.tmp.name)/'ledger.sqlite3', cap_vnd=100)
        self.gate = TurnBudgetGate(self.ledger, 'turn', 40)

    async def test_only_bucket_denial_waits_then_checks_day_again(self):
        self.assertTrue(await self.gate.reserve('primary', 25))
        waiting = asyncio.Event()
        task = asyncio.create_task(self.gate.reserve_hedge('hedge', 25, on_deferred=waiting.set))
        await waiting.wait()
        self.assertFalse(task.done())
        self.assertNotIn('hedge', self.ledger.snapshot()['requests'])
        self.assertTrue(await self.ledger.reserve('another-session', 75))
        self.gate.promote()
        self.assertFalse(await task)  # Ngày hết trong lúc chờ, không được vượt trần.
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 100)

    async def test_daily_denial_and_duplicate_never_wait(self):
        self.assertTrue(await self.gate.reserve('primary', 25))
        self.assertTrue(await self.ledger.reserve('another-session', 75))
        def unexpected(): self.fail('Không được hoãn vì ngày hết hoặc id trùng')
        self.assertFalse(await self.gate.reserve_hedge('hedge', 25, on_deferred=unexpected))
        self.assertFalse(await self.gate.reserve_hedge('primary', 25, on_deferred=unexpected))
        self.assertEqual(len(self.ledger.snapshot()['requests']), 2)

    async def test_promote_during_admission_does_not_lose_wakeup(self):
        self.assertTrue(await self.gate.reserve('primary', 25))
        original = self.ledger.reserve_with_reason
        async def promote_before_return(*args, **kwargs):
            reason = await original(*args, **kwargs)
            if reason == 'speculative_cap': self.gate.promote()
            return reason
        self.ledger.reserve_with_reason = promote_before_return
        self.assertTrue(await self.gate.reserve_hedge('hedge', 25))
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 50)
        with self.ledger._connect() as conn:
            self.assertEqual(conn.execute('SELECT bucket FROM requests WHERE id="hedge"').fetchone()[0], "turn")

    async def test_ordinary_reservation_still_fails_at_speculative_cap(self):
        self.assertTrue(await self.gate.reserve('primary', 25))
        self.assertFalse(await self.gate.reserve('tts', 20))
        self.assertFalse(await self.gate.reserve('other-revision', 25))
        self.gate.promote()
        self.assertTrue(await self.gate.reserve('tts', 20))


class DeferredHedgeTests(unittest.IsolatedAsyncioTestCase):
    # Tái sử dụng setup session thật; không kế thừa để tránh chạy lại suite L-44.
    setUp = fixtures.DraftDeadlineTests.setUp
    partial = fixtures.DraftDeadlineTests.partial
    step = fixtures.DraftDeadlineTests.step
    promote = fixtures.DraftDeadlineTests.promote

    async def asyncSetUp(self):
        await fixtures.DraftDeadlineTests.asyncSetUp(self)
        await self.http.client.aclose()
        self.http = fixtures.HttpFixture(self.timers, primary_no_header=True)
        self.engine.provider = self.http.provider
        self.engine.policy = Policy()
        self.engine.rates[MODEL]['reserve_vnd'] = 25

    async def asyncTearDown(self):
        await fixtures.DraftDeadlineTests.asyncTearDown(self)

    async def begin(self):
        p = self.partial()
        await self.brain.on_voice_event(p)
        await fixtures.until(lambda: len(self.http.calls) == 1)
        return p

    async def deferred(self):
        await self.step(3.9)
        # Bám vào tín hiệu gate thật, không sleep theo thời gian thật để đoán SQL xong.
        gate = self.brain.draft.gate.gate
        await fixtures.until(lambda: bool(gate._promoted._waiters))
        self.assertEqual(self.http.calls, [0])
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 25)
        self.assertFalse(self.engine.draining)
        self.assertFalse(self.voice.outputs)

    async def answer(self):
        body = self.http.bodies[0]
        body.send(fixtures.text('Câu trả lời từ hedge.'))
        body.finish()
        draft = self.brain.draft
        await draft.task
        if draft.speech.tts: await draft.speech.tts
        self.assertIsNone(draft.error)
        self.assertEqual(draft.result.text, 'Câu trả lời từ hedge.')
        self.assertEqual(len(draft.result.attempts), 2)
        self.assertEqual(draft.result.attempts[1]['state'], 'complete')
        self.assertEqual(''.join(m['delta'] for m in self.ctx.messages if m['type'] == 'assistant_text'),
                         'Câu trả lời từ hedge.')
        self.assertFalse([m for m in self.ctx.messages if m.get('code') == 'provider_error'])
        self.assertTrue(self.voice.outputs)

    async def test_n03_deferred_at_3_9_promote_4_07_primary_no_header_8_021(self):
        p = await self.begin()
        await self.deferred()
        await self.promote(p, 4.07)
        await fixtures.until(lambda: len(self.http.calls) == 2)
        self.assertEqual(self.http.calls, [0, 4.07])
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 50)
        await self.step(8.021)
        await fixtures.until(lambda: any(e.get('outcome') == 'header_timeout' for e in self.traces))
        await self.step(8.2)
        await self.answer()
        hedge = self.brain.draft.result.attempts[1]
        self.assertAlmostEqual(hedge['ttft_ms'], 4130)  # Từ gửi, không gồm chờ promote.
        self.assertAlmostEqual(self.ledger.snapshot()['total_vnd'], 25 + 2.22625 + 2)
        self.assertEqual(len(self.ledger.snapshot()['requests']), 3)  # 2 LLM + 1 TTS, không trùng.

    async def test_hedge_due_after_promote_uses_day_budget(self):
        p = await self.begin()
        await self.promote(p, 3)
        await self.step(3.9)
        await fixtures.until(lambda: len(self.http.calls) == 2)
        self.assertEqual(self.http.calls, [0, 3.9])
        await self.answer()
        # Primary đã gửi vẫn sống để drain, không cancel vì hedge thắng.
        self.assertEqual(len(self.engine.draining), 1)

    async def test_day_exhausted_before_promote_denies_second_http(self):
        p = await self.begin()
        await self.deferred()
        self.assertTrue(await self.ledger.reserve('another-session', 75))
        await self.promote(p, 4.07)
        await fixtures.until(lambda: any(e.get('outcome') == 'budget_denied' for e in self.traces))
        await self.step(8.021)
        await self.brain.draft.task
        self.assertIsNotNone(self.brain.draft.error)
        self.assertEqual(self.http.calls, [0])
        self.assertEqual(self.ledger.snapshot()['total_vnd'], 100)
        self.assertFalse([m for m in self.ctx.messages if m['type'] == 'assistant_text'])

    async def test_resume_cancels_unsent_hedge_without_drain_or_late_http(self):
        await self.begin()
        await self.deferred()
        gate = self.brain.draft.gate
        await self.brain.on_voice_event({'type': 'user.speech_resume', 'turn': 1, 'utt_id': 1})
        await fixtures.until(lambda: len(self.engine.pending) == 1)
        self.assertEqual(len(self.engine.draining), 1)  # Chỉ primary đã gửi.
        gate.promote()
        await self.step(8.021)
        await self.engine.wait_drained()
        self.assertEqual(self.http.calls, [0])
        self.assertEqual(len(self.ledger.snapshot()['requests']), 1)
        self.assertTrue(any(e.get('outcome') == 'cancelled_before_send' for e in self.traces))

    async def test_no_promote_total_deadline_removes_waiting_hedge(self):
        await self.begin()
        await self.deferred()
        gate = self.brain.draft.gate
        await self.step(8.021)
        await self.step(12)
        await self.brain.draft.task
        await self.engine.wait_drained()
        self.assertEqual(self.brain.draft.error, 'total_turn_timeout')
        self.assertFalse(self.engine.draining)
        gate.promote()
        await self.step(13)
        self.assertEqual(self.http.calls, [0])

    async def test_primary_wins_while_hedge_waits_then_promote_never_sends_it(self):
        await self.http.client.aclose()
        self.http = fixtures.HttpFixture(self.timers)
        self.engine.provider = self.http.provider
        p = await self.begin()
        await self.deferred()
        body = self.http.bodies[0]
        body.send(fixtures.text('Primary trả lời.'))
        body.finish()
        await fixtures.until(lambda: self.brain.draft.result is not None)
        await self.promote(p, 4.07)
        await self.brain.draft.task
        await self.engine.wait_drained()
        self.assertEqual(self.http.calls, [0])
        self.assertFalse(self.engine.draining)
        self.assertEqual(len(self.brain.draft.result.attempts), 2)
        self.assertEqual(self.brain.draft.result.attempts[1]['state'], 'cancelled_before_send')
