"""T5.24: đổi lệnh nói từ lượt sau; không thay policy dùng chung giữa phiên."""
import unittest

from server.brain import test_session as fixtures
from server.brain.session import BrainSession, SessionPolicy


class SettingsTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.SessionTests.setUp
    asyncSetUp=fixtures.SessionTests.asyncSetUp
    asyncTearDown=fixtures.SessionTests.asyncTearDown
    partial=fixtures.SessionTests.partial
    final=fixtures.SessionTests.final
    draft_ready=fixtures.SessionTests.draft_ready

    async def test_change_between_partial_and_final_waits_for_next_turn(self):
        p=self.partial(text='Dừng phiên',turn=1)
        await self.brain.on_voice_event(p);await self.draft_ready()
        self.assertEqual(self.brain.apply_settings({'voice_commands':True}),{'voice_commands'})
        self.assertFalse(self.brain.policy.voice_commands)
        await self.final(p)
        self.assertEqual(self.provider.calls,1)
        self.assertTrue(self.ctx.active)
        self.voice.finish_control=lambda turn:True
        async def stop(**kw): self.ctx.active=False
        self.ctx.stop_session=stop
        self.ctx.turn=1
        await self.brain.on_client({'type':'text_in','text':'Dừng phiên'})
        self.assertFalse(self.ctx.active);self.assertEqual(self.provider.calls,1)

    async def test_invalid_values_rejected_and_keyword_alias_supported(self):
        for value in (None,1,'true',[],{}):
            self.assertEqual(self.brain.apply_settings({'voice_commands':value}),set())
        self.assertEqual(self.brain.apply_settings({'memory':True}),set())
        self.assertEqual(self.brain.apply_settings(voice_commands=True),{'voice_commands'})
        await self.brain.on_voice_event({'type':'user.speech_start','turn':9,'utt_id':9})
        self.assertTrue(self.brain.policy.voice_commands)
        self.brain.next_heavy=True
        self.brain.apply_settings({'voice_commands':False})
        await self.brain.on_voice_event({'type':'user.speech_start','turn':10,'utt_id':10})
        self.assertFalse(self.brain.next_heavy)
        self.assertFalse(self.brain.policy.voice_commands)

    async def test_policy_object_is_private_to_each_session(self):
        shared=SessionPolicy()
        a=BrainSession(fixtures.FakeContext(),fixtures.FakeVoice(),self.engine,self.catalog,policy=shared)
        # Dùng engine khác để trace/session không đè nhau.
        engine=fixtures.BrainEngine(self.provider,self.ledger,self.rates,self.engine.policy)
        b=BrainSession(fixtures.FakeContext(),fixtures.FakeVoice(),engine,self.catalog,policy=shared)
        a.apply_settings({'voice_commands':True});a._begin_settings_turn((1,1))
        self.assertTrue(a.policy.voice_commands)
        self.assertFalse(b.policy.voice_commands);self.assertFalse(shared.voice_commands)
        await a.close();await b.close()
