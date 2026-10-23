"""L-35: BrainSession/Engine/Ledger thật, provider và giọng giả; không API."""
import asyncio
from dataclasses import replace
from decimal import Decimal
import unittest

from server.brain import test_session as fixtures
from server.brain.test_runtime import MODEL
from server.brain.test_observe_budget import FakeClock
from server.brain.cost_tracker import TrackedGate
from server.brain.ledger import TurnBudgetGate


class TurnCostTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.SessionTests.setUp
    asyncTearDown=fixtures.SessionTests.asyncTearDown
    partial=fixtures.SessionTests.partial
    final=fixtures.SessionTests.final
    draft_ready=fixtures.SessionTests.draft_ready

    async def asyncSetUp(self):
        await fixtures.SessionTests.asyncSetUp(self)
        original=self.brain.on_voice_event
        async def voice_event(event):
            if event.get('type')=='voice.cost' and 'turn_id' not in event:
                stream=next(s for s in self.voice.streams if s.request_id==event['tts_request_id'])
                event={**event,'turn_id':stream.turn,'engine':'openai','model':'gpt-4o-mini-tts',
                       'cost_status':'estimated','vnd':2}
            return await original(event)
        self.brain.on_voice_event=voice_event

    def last(self, turn=None): return self.brain._cost(turn)['last']

    async def test_completed_turn_has_actual_model_tokens_and_both_costs(self):
        await self.final(self.partial())
        row=self.last()
        self.assertEqual(row['turn'],1); self.assertTrue(row['completed'])
        self.assertEqual(row['models'],[MODEL]); self.assertEqual(row['llm_model'],MODEL)
        self.assertEqual((row['input_tokens'],row['output_tokens']),(100,10))
        self.assertEqual((row['llm_vnd'],row['tts_vnd'],row['total_vnd']),(.4875,2,2.4875))
        self.assertEqual(row['tts_by_engine']['openai']['vnd'],2)
        self.assertEqual(row['discarded_vnd'],0)
        self.assertAlmostEqual(row['credit_usd'],2.4875/3250)
        self.assertTrue(row['estimated']); self.assertFalse(row['unknown'])
        self.assertEqual(self.brain._cost()['hour_rate'],2.4875)
        self.assertNotIn('Hỏi thử',str(self.brain._cost()))

    async def test_discarded_revision_is_subset_not_added_twice(self):
        p=self.partial(); await self.brain.on_voice_event(p); await self.draft_ready()
        await self.brain.on_voice_event({'type':'user.speech_resume','turn':1,'utt_id':1})
        self.assertFalse(self.last()['completed'])
        await self.final(self.partial(2,'Chữ đã khác.'))
        row=self.last()
        self.assertEqual(row['discarded_vnd'],2.4875)
        self.assertEqual(row['total_vnd'],4.975)
        self.assertEqual(row['total_vnd'],row['llm_vnd']+row['tts_vnd'])
        self.assertEqual([a['discarded'] for a in row['llm_attempts']],[True,False])
        self.assertEqual((row['input_tokens'],row['output_tokens']),(200,20))

    async def test_late_tts_updates_old_turn_and_duplicate_does_not_double_count(self):
        await self.final(self.partial(turn=1)); await self.final(self.partial(turn=2))
        await self.ledger.reserve('late-tts',8); self.ledger.mark_unknown('late-tts')
        event={'type':'voice.cost','turn_id':1,'tts_request_id':'late-tts','engine':'openai',
               'model':'gpt-4o-mini-tts','vnd':8,'cost_status':'unknown'}
        await self.brain.on_voice_event(event)
        row=[m['last'] for m in self.ctx.messages if m['type']=='cost'][-1]
        self.assertEqual(row['turn'],1); self.assertEqual(row['tts_vnd'],10)
        self.assertTrue(row['unknown']); self.assertTrue(row['completed'])
        total=self.brain._cost()['session']; count=len(self.ctx.messages)
        await self.brain.on_voice_event(event)
        self.assertEqual(self.brain._cost()['session'],total)
        self.assertEqual(len(self.ctx.messages),count)
        resumed=self.brain.resume_messages()[-1]
        self.assertEqual([r['turn'] for r in resumed['rows']],[1,2])
        self.assertEqual(resumed['rows'][0]['tts_vnd'],10)
        self.assertEqual(resumed['rows'][1]['tts_vnd'],2)

    async def test_hedge_drain_updates_same_row_with_final_usage_after_done(self):
        self.provider.delays=[10,.001]
        other='claude-haiku-fixture'
        self.engine.rates[other]=dict(self.rates[MODEL])
        self.engine.policy=replace(self.engine.policy,hedge_enabled=True,light_hedge_after_s=.02,light_hedge_model=other)
        await self.final(self.partial())
        row=self.last()
        self.assertTrue(row['unknown']); self.assertIsNone(row['input_tokens'])
        self.assertEqual(row['models'],[MODEL,other]); self.assertEqual(row['llm_model'],other)
        self.assertEqual({a['source'] for a in row['llm_attempts']},{'primary','hedge'})
        self.assertEqual(len(row['llm_attempts']),2)
        self.assertTrue(row['completed'])
        self.provider.release.set(); await self.engine.wait_drained(); await asyncio.sleep(0)
        row=[m['last'] for m in self.ctx.messages if m['type']=='cost'][-1]
        self.assertEqual((row['input_tokens'],row['output_tokens']),(200,20))
        self.assertEqual(row['llm_vnd'],.975); self.assertFalse(row['unknown'])
        self.assertEqual(row['discarded_vnd'],0) # hedge loser đã nằm trong tiền LLM, không phải draft bị bỏ.
        self.assertEqual(row['total_vnd'],2.975)
        self.assertTrue(all(m['delta']=='reply-1' for m in self.ctx.messages if m['type']=='assistant_text'))

    async def test_network_failure_missing_usage_stays_null_and_reserved_not_zero(self):
        self.provider.fail_after_text=True
        await self.final(self.partial())
        row=self.last()
        self.assertTrue(row['unknown']); self.assertIsNone(row['input_tokens'])
        self.assertIsNone(row['output_tokens']); self.assertEqual(row['llm_vnd'],5)
        self.assertIsNone(row['llm_attempts'][0]['input_tokens'])

    async def test_piper_zero_and_control_no_llm_and_custom_exchange(self):
        self.voice.finish_control=lambda turn:True
        self.brain.costs.exchange=Decimal(2000)
        await self.brain._control_text({'turn':7},'Đã hủy câu trả lời.')
        await self.brain.on_voice_event({'type':'voice.cost','turn_id':7,'tts_request_id':'piper-free',
            'engine':'piper','model':'fixture-local','vnd':0,'cost_status':'final','credit_usd':123})
        row=self.last(7)
        self.assertEqual(row['models'],[]); self.assertEqual(row['input_tokens'],0)
        self.assertEqual(row['tts_by_engine']['piper']['vnd'],0)
        self.assertFalse(row['unknown']); self.assertFalse(row['estimated'])
        await self.ledger.reserve('tts-custom',3); self.ledger.settle('tts-custom',2,'estimated')
        await self.brain.on_voice_event({'type':'voice.cost','turn_id':7,'tts_request_id':'tts-custom',
            'engine':'openai','model':'fixture','vnd':2,'cost_status':'estimated','credit_usd':999})
        self.assertEqual(self.last(7)['credit_usd'],.001)
        self.assertEqual(self.last(7)['tts_by_engine']['openai']['credit_usd'],.001)

    async def test_midnight_keeps_session_and_rolling_hour_uses_all_ledger_requests(self):
        clock=FakeClock(); self.ledger.clock=clock; day=['2026-10-22']; self.ledger.day=lambda:day[0]
        await self.ledger.reserve('foreign',10)
        first=TrackedGate(TurnBudgetGate(self.ledger,'fixture',speculative=False),self.brain.costs,
                          self.brain.costs.run(1),'llm')
        await first.reserve('owned-1',9); first.settle('owned-1',6,'estimated')
        self.assertEqual(self.brain._cost()['session'],6)
        self.assertEqual(self.brain._cost()['hour_rate'],16)
        day[0]='2026-10-23'; clock.advance(1)
        second=TrackedGate(TurnBudgetGate(self.ledger,'fixture',speculative=False),self.brain.costs,
                           self.brain.costs.run(2),'tts')
        await second.reserve('owned-2',3); second.mark_unknown('owned-2')
        cost=self.brain._cost()
        self.assertEqual((cost['session'],cost['today'],cost['hour_rate']),(9,3,19))
        clock.advance(3599)
        self.assertEqual(self.brain._cost()['hour_rate'],3)
        self.assertEqual(self.brain._cost()['session'],9)
        clock.advance(1)
        self.assertEqual(self.brain._cost()['hour_rate'],0)


    async def test_shop_text_notice_survives_resume_without_inventing_cost(self):
        await self.final(self.partial(turn=1)); await self.final(self.partial(turn=2))
        before = self.brain._cost()['session']
        notice = {'type':'voice.notice','code':'tts_text_sent','turn_id':1,
                  'engine':'openai','tts_request_id':self.voice.streams[0].request_id}
        await self.brain.on_voice_event(notice)
        await self.brain.on_voice_event(notice)
        rows = self.brain._cost(include_rows=True)['rows']
        self.assertTrue(rows[0]['tts_text_sent'])
        self.assertFalse(rows[1]['tts_text_sent'])
        self.assertEqual(self.brain._cost()['session'],before)
        self.assertTrue(self.brain.resume_messages()[-1]['rows'][0]['tts_text_sent'])

    async def test_shop_text_notice_uses_request_owner_when_turn_is_missing_or_stale(self):
        await self.final(self.partial(turn=1)); await self.final(self.partial(turn=2))
        before = self.brain._cost()['session']
        notice = {'type': 'voice.notice', 'code': 'tts_text_sent', 'engine': 'openai',
                  'tts_request_id': self.voice.streams[0].request_id}
        # Notice muộn thuộc request lượt 1; không gán sang lượt hiện tại hoặc turn sai.
        for extra in ({}, {'turn_id': 2}):
            self.brain.costs.turns[1]['tts_text_sent'] = False
            await self.brain.on_voice_event({**notice, **extra})
            rows = {row['turn']: row for row in self.brain._cost(include_rows=True)['rows']}
            self.assertTrue(rows[1]['tts_text_sent'])
            self.assertFalse(rows[2]['tts_text_sent'])
            self.assertEqual(self.brain._cost()['session'], before)
        resumed = {row['turn']: row for row in self.brain.resume_messages()[-1]['rows']}
        self.assertTrue(resumed[1]['tts_text_sent'])
        self.assertFalse(resumed[2]['tts_text_sent'])


class CostBridgeTests(unittest.IsolatedAsyncioTestCase):
    from server.brain.test_commands import AppCommandTests as _fixtures
    setUp=_fixtures.setUp
    asyncSetUp=_fixtures.asyncSetUp
    asyncTearDown=_fixtures.asyncTearDown
    final=_fixtures.final

    async def test_real_voice_bridge_cost_event_has_turn_engine_and_ledger_amount(self):
        await self.final('Một câu hỏi thử.',1)
        row=self.brain._cost()['last']
        self.assertEqual(row['turn'],1)
        self.assertTrue(row['completed'])
        self.assertGreater(row['llm_vnd'],0)
        self.assertGreater(row['tts_vnd'],0)
        self.assertNotIn('unknown',row['tts_by_engine'])
        self.assertEqual(sum(b['vnd'] for b in row['tts_by_engine'].values()),row['tts_vnd'])
        self.assertEqual(row['total_vnd'],self.ledger.snapshot()['total_vnd'])
        self.assertEqual(row['input_tokens'],100)
        self.assertEqual(row['output_tokens'],10)
