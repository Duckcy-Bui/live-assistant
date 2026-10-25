"""Controller/BrainSession/Engine/Ledger thật; cổng HTTP, voice và WS giả."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch
import unittest

from server.brain import test_session as fixtures
from server.brain.memory import MemoryController
from server.brain.memory_policy import MemoryPolicy
from server.brain.memory_store import MemoryStore
from server.brain.providers import StreamEvent, Usage
from server.brain.test_memory_store import VALUE, SCOPE, save
from server.brain.testing_timers import ManualTimers


class SummaryProvider:
    def __init__(self):
        self.calls=[];self.release=asyncio.Event();self.started=asyncio.Event()
        self.block=False;self.closed=0;self.output=json.dumps(VALUE,ensure_ascii=False)
    async def stream(self,model,prompt,**kw):
        self.calls.append((model,prompt,kw));self.started.set()
        try:
            yield StreamEvent('usage',usage=Usage(100,0),usage_source='message_start')
            if self.block: await self.release.wait()
            yield StreamEvent('text',text=self.output)
            yield StreamEvent('usage',usage=Usage(100,50))
            yield StreamEvent('done')
        finally: self.closed+=1
    async def aclose(self): pass


class MemorySpeech(fixtures.FakeSpeech):
    async def done(self):
        result=await super().done()
        if self.tts: await self.tts
        return result


class MemoryTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.SessionTests.setUp
    asyncTearDown=fixtures.SessionTests.asyncTearDown

    async def asyncSetUp(self):
        await fixtures.SessionTests.asyncSetUp(self)
        self.provider=SummaryProvider();self.engine.provider=self.provider
        # Kiểm nguồn/ACK/kho nhớ, không kiểm tốc độ SQLite hay lịch CPU.
        self.engine.timers=ManualTimers()
        self.brain.policy.memory=True;self.brain.policy.voice_commands=True
        self.store=MemoryStore(Path(self.tmp.name)/'memory')
        self.brain.memory=MemoryController(self.brain,self.store,maintenance=False)
        self.ledger.memory_policy=self.brain.memory.policy
        self.voice.finish_control=lambda turn: True
        def speak(turn, *, prefetch=False, budget=None):
            stream=MemorySpeech(self.voice,turn,budget);self.voice.streams.append(stream);return stream
        self.voice.speak=speak
        self.ctx.controls['listen']='on'
        async def stop(**kw):
            self.ctx.active=False
            await self.brain.on_client({'type':'session_stop'})
        self.ctx.stop_session=stop
        self.rid=0

    async def request(self,op,profile='chung',rid=None,wait=True,**kw):
        self.rid+=1;rid=rid or 'r'+str(self.rid)
        msg={'type':'memory_request','request_id':rid,'op':op,'profile_id':profile,**kw}
        async with asyncio.timeout(fixtures.FIXTURE_TIMEOUT_S):
            await self.brain.on_client(msg)
            task=self.brain.memory.task
            if wait and task: await asyncio.shield(task)
            for stream in self.voice.streams:
                if stream.tts: await asyncio.shield(stream.tts)
        return next(m for m in reversed(self.ctx.messages) if m.get('type')=='memory_result' and m['request_id']==rid)

    def source(self,text='Tôi đang kiểm thử dữ liệu mẫu.',profile='chung'):
        self.brain.memory.capture({'profile':profile,'role':'user','turn':1,'text':text})

    async def enable(self):
        return await self.request('set_enabled',enabled=True,expected_epoch=self.store.state('chung')['epoch'])

    async def draft_save(self,draft,**kw):
        return await self.request('save',draft_id=draft['draft_id'],content=draft['content'],
            expected_epoch=draft['expected_epoch'],expected_revision=draft['expected_revision'],confirmed=True,**kw)

    async def test_summary_has_only_final_same_profile_sources_no_image_no_auto_save(self):
        self.source();self.source('Khác hồ sơ','code')
        self.brain.memory.capture({'profile':'chung','role':'assistant','turn':1,'text':'Đã đọc phần này.',
                                   'interrupted':True})
        self.brain.memory.capture({'profile':'chung','role':'assistant','turn':2,'text':''})
        result=await self.request('summarize')
        self.assertTrue(result['ok']);draft=result['draft']
        self.assertFalse(draft['can_save']);self.assertEqual(draft['scope']['message_count'],2)
        self.assertEqual(draft['scope']['missing_ack_count'],1)
        self.assertEqual(draft['scope']['interrupted_count'],1)
        model,prompt,kw=self.provider.calls[0]
        self.assertNotIn('Khác hồ sơ',prompt);self.assertIsNone(kw['image']);self.assertFalse(kw['history'])
        self.assertEqual(self.ctx.frame_requests,0);self.assertFalse(self.voice.streams)
        self.assertEqual(self.store.list('chung')['notes'],[])
        self.assertEqual((await self.draft_save(draft))['code'],'disabled')
        row=self.brain._cost()['last']
        self.assertEqual(row['output_tokens'],50);self.assertGreater(row['llm_vnd'],0)

    async def test_manual_save_edit_idempotency_and_delete_blocks_old_draft(self):
        await self.enable()
        draft=(await self.request('draft_new',content=VALUE))['draft']
        first=await self.draft_save(draft,rid='save')
        duplicate=await self.draft_save(draft,rid='save')
        self.assertEqual(first,duplicate);note=first['note']
        draft=(await self.request('get',summary_id=note['id']))['draft']
        self.assertEqual(draft['expected_revision'],1)
        preview=await self.request('delete_preview',summary_id=note['id'])
        result=await self.request('delete',confirm_token=preview['confirm_token'],confirmed=True)
        self.assertEqual(result['deleted_count'],1)
        self.assertEqual((await self.draft_save(draft))['code'],'conflict')
        self.assertFalse(self.store.list('chung')['notes']);self.assertFalse(self.provider.calls)

    async def test_save_rejects_boolean_epoch_or_revision(self):
        await self.enable()
        draft=(await self.request('draft_new',content=VALUE))['draft']
        for epoch,revision in ((True,0),(draft['expected_epoch'],False)):
            reply=await self.request('save',draft_id=draft['draft_id'],content=VALUE,confirmed=True,
                                     expected_epoch=epoch,expected_revision=revision)
            self.assertEqual(reply['code'],'invalid')
        self.assertFalse(self.store.list('chung')['notes'])

    async def test_cross_instance_epoch_prevents_cached_get_replay(self):
        note=save(self.store)
        await self.request('get',rid='read',summary_id=note['id'])
        other=MemoryStore(self.store.root)
        other.delete('chung',[note['id']],epoch=other.state('chung')['epoch'],confirmed=True)
        reply=await self.request('get',rid='read',summary_id=note['id'])
        self.assertEqual(reply['code'],'conflict');self.assertNotIn('note',reply)

    async def test_recall_previous_profile_only_no_llm_and_tts_cost(self):
        old=save(self.store,session='old')
        save(self.store,profile='code',session='other',value={**VALUE,'next_step':'Nội dung khác hồ sơ'})
        reply=await self.request('recall',speak=True)
        self.assertEqual(reply['summary_id'],old['id']);self.assertNotIn('khác hồ sơ',reply['text'])
        self.assertFalse(self.provider.calls);self.assertEqual(self.ctx.frame_requests,0)
        self.assertEqual(self.brain._cost()['last']['tts_vnd'],2)
        self.assertEqual(self.brain._cost()['last']['llm_vnd'],0)
        self.assertEqual(self.brain._context(self.brain.profile),[])

    async def test_stopped_allows_local_save_but_no_summary_or_recall_requests(self):
        await self.enable();draft=(await self.request('draft_new',content=VALUE))['draft']
        await self.ctx.stop_session(by='page')
        self.assertTrue((await self.draft_save(draft))['ok'])
        self.assertTrue((await self.request('list'))['ok'])
        for op in ('summarize','recall'):
            self.assertEqual((await self.request(op,speak=True))['code'],'stopped')
        self.assertFalse(self.provider.calls);self.assertFalse(self.voice.streams)

    async def test_delete_during_summary_drains_and_never_recreates_note(self):
        old=save(self.store);self.source();self.provider.block=True
        await self.request('summarize',rid='summary',wait=False)
        await asyncio.wait_for(self.provider.started.wait(),fixtures.FIXTURE_TIMEOUT_S)
        task=self.brain.memory.task
        preview=await self.request('delete_preview',summary_id=old['id'],wait=False)
        await self.request('delete',confirm_token=preview['confirm_token'],confirmed=True,wait=False)
        await asyncio.gather(task,return_exceptions=True)
        self.assertEqual(self.provider.closed,0)
        self.assertTrue(self.engine.draining)
        self.provider.release.set();await self.engine.wait_drained()
        self.assertFalse(self.brain.memory.drafts);self.assertFalse(self.store.list('chung')['notes'])
        self.assertFalse(self.voice.outputs)
        self.assertTrue(all(r['status']=='estimated' for r in self.ledger.snapshot()['requests'].values()))
        self.assertGreater(self.brain._cost()['last']['llm_vnd'],0)

    async def test_secret_source_and_invalid_json_never_save(self):
        self.source('api_key=fixture-secret')
        result=await self.request('summarize')
        self.assertEqual(result['code'],'unsafe_content');self.assertFalse(self.provider.calls)
        self.brain.memory.sources['chung'].clear();self.source();self.provider.output='not json'
        result=await self.request('summarize')
        self.assertFalse(result['ok']);self.assertFalse(self.brain.memory.drafts)
        self.assertFalse(self.store.list('chung')['notes'])

    async def test_evasion_sources_never_open_summary_provider(self):
        for source in ['mật kh\u200bẩu là VN_FIXTURE_ONLY',r'mật kh\u200bẩu là VN_FIXTURE_ONLY',
                       'mật khẩu của em là VN_FIXTURE_ONLY','CCCD: ０００００００００００１',
                       'mật kh\nẩu là VN_FIXTURE_ONLY',r'mật kh\nẩu là VN_FIXTURE_ONLY']:
            self.brain.memory.sources['chung'].clear()
            self.source(source)
            result=await self.request('summarize')
            self.assertEqual(result['code'],'unsafe_content')
            self.assertFalse(self.provider.calls)
            self.assertFalse(self.brain.memory.drafts)

    async def test_source_bounds_and_missing_ack_are_explicit(self):
        self.brain.memory.policy=replace(MemoryPolicy(),max_source_messages=2)
        for i in range(4): self.source('Đoạn '+str(i))
        result=await self.request('summarize')
        self.assertEqual(result['draft']['scope']['kind'],'tail_only')
        prompt=json.loads(self.provider.calls[0][1])
        self.assertEqual([r['text'] for r in prompt['messages']],['Đoạn 2','Đoạn 3'])

    async def test_summary_stop_and_immediate_stop_leave_no_background_output(self):
        self.source()
        await self.brain.memory.voice_command({'turn':3},'memory_summary_stop')
        await asyncio.wait_for(asyncio.shield(self.brain.memory.task),fixtures.FIXTURE_TIMEOUT_S)
        self.assertFalse(self.ctx.active);self.assertTrue(self.brain.memory.drafts)
        self.assertFalse(self.store.list('chung')['notes'])

    async def test_master_false_has_no_maintenance_no_storage_or_calls(self):
        from server.brain.app_adapter import make_brain_factory
        from server.brain.test_app_adapter import PRICING,ROOT
        import tomllib
        conf=tomllib.loads((ROOT/'config/config.toml').read_text())
        conf['brain']['policy']['memory']=False  # Fixture off, không phụ thuộc cờ vận hành L-41.
        with patch('server.brain.runtime.MemoryStore',side_effect=AssertionError('store forbidden')):
            factory=make_brain_factory(conf,pricing=PRICING,ledger=self.ledger,trace=lambda e:None)
        self.assertIsNone(factory.memory_store)
        self.brain.policy.memory=False
        self.assertEqual((await self.request('summarize'))['code'],'disabled')
        self.assertFalse(self.provider.calls)

    async def test_stop_disconnect_and_profile_cancel_drain_without_late_draft(self):
        for action in ('stop','disconnect','profile'):
            self.ctx.active=True;self.source();self.provider.block=True
            self.provider.started.clear();self.provider.release.clear()
            await self.request('summarize',wait=False)
            await asyncio.wait_for(self.provider.started.wait(),fixtures.FIXTURE_TIMEOUT_S)
            task=self.brain.memory.task
            closed=self.provider.closed
            if action=='stop': await self.ctx.stop_session(by='page')
            elif action=='disconnect': await self.brain.on_disconnect()
            else: await self.brain.on_client({'type':'profile_set','id':'code'})
            await asyncio.gather(task,return_exceptions=True)
            self.assertEqual(self.provider.closed,closed)
            self.provider.release.set();await self.engine.wait_drained()
            self.assertFalse(self.brain.memory.drafts);self.assertFalse(self.voice.outputs)
            self.assertFalse(self.store.list('chung')['notes'])

    async def test_delete_confirmation_is_profile_bound_and_expires(self):
        from server.brain.test_observe_budget import FakeClock
        clock=FakeClock();self.brain.memory.clock=clock
        note=save(self.store)
        preview=await self.request('delete_preview',summary_id=note['id'])
        self.assertEqual((await self.request('delete',profile='code',
            confirm_token=preview['confirm_token'],confirmed=True))['code'],'conflict')
        clock.advance(self.brain.memory.policy.confirm_ttl_s)
        self.assertEqual((await self.request('delete',confirm_token=preview['confirm_token'],confirmed=True))['code'],'conflict')
        self.assertEqual(len(self.store.list('chung')['notes']),1)

    async def test_state_error_in_worker_is_reported_without_unhandled_task(self):
        self.source()
        await self.request('summarize',wait=False)
        with patch.object(self.store,'state',side_effect=OSError('fixture')):
            await asyncio.wait_for(asyncio.shield(self.brain.memory.task),fixtures.FIXTURE_TIMEOUT_S)
        errors=[m for m in self.ctx.messages if m.get('type')=='memory_result' and not m['ok']]
        self.assertEqual(errors[-1]['code'],'io');self.assertFalse(self.provider.calls)

    async def test_ambiguous_previous_work_asks_without_guessing_and_disabled_voice_is_visible(self):
        save(self.store,value={**VALUE,'pending':['Việc A chưa xong','Việc B chưa xong']})
        reply=await self.request('recall')
        self.assertIn('Bạn muốn tiếp tục việc nào',reply['text'])
        self.assertFalse(self.provider.calls)
        self.brain.policy.memory=False
        await self.brain.memory.voice_command({'turn':9},'memory_recall')
        self.assertTrue(any(m.get('type')=='notice' and m.get('code')=='memory_disabled' for m in self.ctx.messages))
        self.assertFalse(self.voice.streams)


class MemoryBridgeTests(unittest.IsolatedAsyncioTestCase):
    """AppSession + VoiceBridge + SpeechStream thật, ACK giả; không tải model."""
    from server.brain.test_commands import AppCommandTests as _fixtures
    setUp=_fixtures.setUp
    asyncSetUp=_fixtures.asyncSetUp
    asyncTearDown=_fixtures.asyncTearDown
    final=_fixtures.final

    async def test_missing_playback_ack_is_not_a_summary_source(self):
        self.brain.policy.memory=True
        store=MemoryStore(Path(self.tmp.name)/'memory')
        self.brain.memory=MemoryController(self.brain,store,maintenance=False)
        self.app.conn.send_json=lambda message:self.sent.append(message)
        with patch('server.voice.speaker.ACK_GRACE_S',0):
            await self.final('Tôi chưa kiểm tra kết quả.',1)
        rows=self.brain.memory.sources['chung']
        self.assertEqual([r['role'] for r in rows],['user'])
        self.assertEqual(self.brain.memory.missing['chung'],1)
        self.assertTrue(self.audio)
        done=[m for m in self.sent if m.get('type')=='assistant_done'][-1]
        self.assertEqual(done['seg_status'],['unacked'])

    async def test_final_ack_capture_summary_tts_and_local_save_via_app_envelope(self):
        self.brain.policy.memory=True
        store=MemoryStore(Path(self.tmp.name)/'memory')
        self.brain.memory=MemoryController(self.brain,store,maintenance=False)
        await self.final('Tôi đang kiểm thử mẫu.',1)
        rows=self.brain.memory.sources['chung']
        self.assertEqual([r['role'] for r in rows],['user','assistant'])
        self.assertEqual(rows[1]['text'],self.brain.history[-1]['text'])
        provider=SummaryProvider();self.engine.provider=provider
        await self.app.on_memory({'type':'memory_request','request_id':'summary','op':'summarize',
                                  'profile_id':'chung','speak':True})
        await asyncio.wait_for(asyncio.shield(self.brain.memory.task),fixtures.FIXTURE_TIMEOUT_S)
        draft=next(m['draft'] for m in self.sent if m.get('draft'))
        self.assertTrue(draft);self.assertEqual(len(provider.calls),1)
        done=[m for m in self.sent if m.get('type')=='assistant_done' and m.get('source')=='memory'][-1]
        self.assertTrue(done['text']);self.assertEqual(done['sentences_total'],done['sentences_played'])
        cost=self.brain._cost()['last']
        self.assertGreater(cost['tts_vnd'],0);self.assertGreater(cost['llm_vnd'],0)
        self.assertNotIn('unknown',cost['tts_by_engine'])
        # Lời nhắc memory không quay lại làm nguồn tổng kết mới.
        self.assertEqual(len(self.brain.memory.sources['chung']),2)
        self.assertFalse(store.list('chung')['notes'])
        await self.app.on_memory({'type':'memory_request','request_id':'enable','op':'set_enabled',
                                  'profile_id':'chung','enabled':True,'expected_epoch':0})
        await self.app.on_memory({'type':'memory_request','request_id':'manual','op':'draft_new',
                                  'profile_id':'chung','content':VALUE})
        draft=next(m['draft'] for m in reversed(self.sent) if m.get('draft'))
        await self.app.on_memory({'type':'memory_request','request_id':'save','op':'save','profile_id':'chung',
            'draft_id':draft['draft_id'],'content':VALUE,'confirmed':True,
            'expected_epoch':draft['expected_epoch'],'expected_revision':draft['expected_revision']})
        self.assertEqual(len(store.list('chung')['notes']),1)
        self.assertEqual(len(provider.calls),1)
