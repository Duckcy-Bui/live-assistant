"""T5.13: cửa observe/ledger thật, clock/frame/provider/TTS giả, không API/GPU."""
import asyncio
from server.app.tests.waits import WAIT_S
from contextlib import asynccontextmanager
from dataclasses import replace
from decimal import Decimal
import json
from types import SimpleNamespace

import pytest

from test_voice_command_attacks import rig as voice_rig
from server.brain.ledger import BudgetLedger
from server.brain.observe import Observer
from server.brain.observe_policy import ObservePolicy
from server.brain.providers import StreamEvent, Usage


class Clock:
    now = 10000.
    def mono(self): return self.now
    def wall(self): return 1800000000 + self.now
    def advance(self, seconds): self.now += seconds


class Provider:
    def __init__(self):
        self.answer = {'quyet_dinh': 'im', 'dau_hieu': '', 'cau': ''}
        self.calls = []; self.entered = asyncio.Event(); self.wait = None; self.closed = 0
    async def stream(self, model, prompt, **kwargs):
        self.calls.append((model, prompt, kwargs)); self.entered.set()
        try:
            if self.wait: await self.wait.wait()
            yield StreamEvent('text', text=json.dumps(self.answer, ensure_ascii=False))
            yield StreamEvent('usage', usage=Usage(100, 5))
            yield StreamEvent('done')
        finally:
            self.closed += 1
    async def aclose(self): pass


@asynccontextmanager
async def observe_rig(tmp_path):
    async with voice_rig(tmp_path) as r:
        r.clock, r.p, r.provider = Clock(), ObservePolicy(), Provider()
        r.ledger.clock = r.clock; r.ledger.observe_policy = r.p; r.ledger.cap = Decimal(20000)
        r.engine.provider = r.provider
        r.app.brain.policy.observe = True
        r.obs = r.app.brain.observer = Observer(r.app.brain, r.p, autowake=False)
        r.app.controls = {'listen': 'on', 'vision': 'on'}
        r.app.sharing = {'active': True}
        r.meta = {'source_epoch': 1, 'baseline_id': 1, 'revision': 1, 'visible': True,
                  'change_bp': 800, 'tile_max_bp': 0, 'stable_ms': 2000, 'visual_idle_ms': 2000}
        r.frames = []
        async def frame(reason, timeout, **kwargs):
            r.frames.append(reason)
            r.app._frame = SimpleNamespace(jpeg=f"fixture-{r.meta['baseline_id']}".encode(),
                last_confirmed_mono=r.clock.mono(), observe=dict(r.meta))
            return r.app._frame
        r.app.request_frame = frame
        async def candidate(**changes):
            r.meta.update(changes)
            await r.app.brain.on_client({'type': 'observe_candidate', **r.meta})
        async def finish():
            task = r.obs.task
            if task: await asyncio.wait_for(asyncio.shield(task), WAIT_S)
            if r.acks: await asyncio.gather(*r.acks)
        r.candidate, r.finish = candidate, finish
        await r.app.brain.on_client({'type': 'observe_set', 'enabled': True})
        r.clock.advance(10)
        try:
            yield r
        finally:
            # Một số ca đặt cờ busy/draft giả chỉ để kiểm cửa, không để cleanup hiểu là task thật.
            if isinstance(r.app.brain.draft, SimpleNamespace): r.app.brain.draft = None
            r.engine.busy = False


@pytest.mark.parametrize('gate', ['user_busy','assistant_speaking','waiting_final','engine_busy',
    'draft','poisoned','vision_off','vision_paused','listen_off','listen_paused','no_share',
    'inactive','hidden','button_off','master_off'])
def test_no_observe_frame_llm_or_tts_when_busy_or_without_permission(tmp_path, gate):
    async def scenario():
        async with observe_rig(tmp_path) as r:
            if gate == 'user_busy': r.obs.user_busy = True
            elif gate == 'assistant_speaking': r.app.voice.session.state = 'speaking'
            elif gate == 'waiting_final': r.app.voice.session.state = 'thinking'
            elif gate == 'engine_busy': r.engine.busy = True
            elif gate == 'draft': r.app.brain.draft = SimpleNamespace(finished=False)
            elif gate == 'poisoned': r.engine.poisoned = True
            elif gate.startswith('vision_'): r.app.controls['vision'] = gate.split('_')[1]
            elif gate.startswith('listen_'): r.app.controls['listen'] = gate.split('_')[1]
            elif gate == 'no_share': r.app.sharing = None
            elif gate == 'inactive': r.app.active = False
            elif gate == 'button_off':
                await r.app.brain.on_client({'type': 'observe_set', 'enabled': False})
            elif gate == 'master_off': r.app.brain.policy.observe = False
            await r.candidate(visible=gate != 'hidden')
            await r.finish()
            assert not r.frames and not r.provider.calls and not r.tts.calls and not r.audio
            assert r.ledger.observe_snapshot(r.p)['views'] == 0
    asyncio.run(scenario())


@pytest.mark.parametrize('kind,quiet', [('user',5),('assistant',10)])
def test_both_quiet_boundaries_use_fake_clock(tmp_path, kind, quiet):
    async def scenario():
        async with observe_rig(tmp_path) as r:
            setattr(r.obs, kind+'_last', r.clock.mono())
            await r.candidate()
            r.clock.advance(quiet-.01); await r.obs.tick(); await r.finish()
            assert not r.provider.calls and not r.frames
            r.clock.advance(.01); await r.obs.tick(); await r.finish()
            assert len(r.provider.calls) == 1 and len(r.frames) == 1
            assert not r.tts.calls
    asyncio.run(scenario())


@pytest.mark.parametrize('speak,cooldown', [(False,60),(True,180)])
def test_view_and_speech_cooldowns_include_exact_boundary(tmp_path, speak, cooldown):
    async def scenario():
        async with observe_rig(tmp_path) as r:
            if speak:
                r.provider.answer = {'quyet_dinh':'noi','dau_hieu':'FixtureError',
                                     'cau':'Ảnh báo lỗi mới; bạn kiểm tra thông báo nhé.'}
            await r.candidate(); await r.finish()
            assert len(r.provider.calls) == 1
            r.clock.advance(60 if speak else 0)
            r.meta['baseline_id'] = 2
            r.provider.answer = {'quyet_dinh':'im','dau_hieu':'','cau':''}
            await r.candidate()
            r.clock.advance(cooldown-(60 if speak else 0)-.01)
            await r.obs.tick(); await r.finish()
            assert len(r.provider.calls) == 1
            r.clock.advance(.01); await r.obs.tick(); await r.finish()
            assert len(r.provider.calls) == 2
            assert len(r.tts.calls) == int(speak)
    asyncio.run(scenario())


@pytest.mark.parametrize('action', ['button_off','pause_vision','pause_listen','stop','profile','disconnect','user_start'])
def test_inflight_cancel_keeps_money_and_no_late_observe_audio(tmp_path, action):
    async def scenario():
        async with observe_rig(tmp_path) as r:
            r.provider.wait = asyncio.Event()
            await r.candidate()
            await asyncio.wait_for(r.provider.entered.wait(),WAIT_S)
            if action == 'button_off':
                await r.app.brain.on_client({'type':'observe_set','enabled':False})
            elif action == 'pause_vision': await r.app.set_controls(vision='paused')
            elif action == 'pause_listen': await r.app.set_controls(listen='paused')
            elif action == 'stop': await r.app.stop_session(by='button')
            elif action == 'profile': await r.app.brain.on_client({'type':'profile_set','id':'code'})
            elif action == 'disconnect': await r.app.brain.on_disconnect()
            else:
                await r.app.brain.on_voice_event({'type':'user.speech_start','turn':1,'utt_id':1})
            assert r.provider.closed == 0 and len(r.provider.calls) == 1
            assert len(r.engine.draining)==1  # L36: ngừng phát nhưng HTTP còn đọc nền.
            assert r.obs.task is None
            assert not r.tts.calls and not r.audio
            snap = r.ledger.observe_snapshot(r.p)
            assert snap['views'] == 1 and snap['held_vnd'] == 0 and snap['observe_vnd'] > 0
            r.provider.wait.set()
            await asyncio.wait_for(r.engine.wait_drained(),WAIT_S)
            r.clock.advance(1); await r.obs.tick()
            assert r.provider.closed==1 and len(r.provider.calls) == 1 and not r.audio
    asyncio.run(scenario())


def book(tmp_path, clock, policy=None, day=lambda:'2026-10-22'):
    return BudgetLedger(tmp_path/'observe.sqlite3',cap_vnd=20000,clock=clock,
                        observe_policy=policy or ObservePolicy(),day=day)


@pytest.mark.parametrize('status',['reserved','unknown','estimated','final'])
def test_restart_counts_all_request_states_in_hour_and_observe_money(tmp_path,status):
    async def scenario():
        c,p=Clock(),ObservePolicy()
        b=book(tmp_path,c,p)
        assert b.begin_observe('one',p)
        assert await b.reserve_observe('llm',20,'one','llm',p)
        if status=='unknown': b.mark_unknown('llm')
        elif status!='reserved': b.settle('llm',20,status)
        b.close_observe('one'); c.advance(60)
        restarted=book(tmp_path,c,p)
        assert restarted.observe_snapshot(p)['observe_vnd']==20
        assert restarted.snapshot()['requests']['llm']['status']==status
        assert await restarted.reserve('dialogue',6936)
        # 20 +6936 +45 dự phòng quan sát =7001 >quỹgiờ7000.
        assert not restarted.begin_observe('two',p)
        assert restarted.observe_snapshot(p)['views']==1
    asyncio.run(scenario())


def test_observe_400_counts_overreserve_actual_and_full_next_hold(tmp_path):
    async def scenario():
        c,p=Clock(),ObservePolicy();b=book(tmp_path,c,p)
        assert b.begin_observe('expensive-upstream',p)
        assert await b.reserve_observe('actual',20,'expensive-upstream','llm',p)
        b.settle('actual',355,'final')  # upstream vượt dự phòng vẫn phải ghi đủ.
        b.close_observe('expensive-upstream');c.advance(60)
        assert b.begin_observe('at400',p)  # 355 thật +45 hold =400, đúng biên.
        assert b.observe_snapshot(p)['held_vnd']==45
        assert await b.reserve_observe('second',20,'at400','llm',p)
        b.mark_unknown('second');b.close_observe('at400');c.advance(60)
        assert b.observe_snapshot(p)['observe_vnd']==375
        assert not b.begin_observe('over400',p)  # Cần đủ cả45, không chỉ20 LLM.
        assert book(tmp_path,c,p).observe_snapshot(p)['observe_vnd']==375
    asyncio.run(scenario())


@pytest.mark.parametrize('limit',['views','speeches','frames'])
def test_12_6_24_are_sliding_global_limits_across_ledger_connections(tmp_path,limit):
    async def scenario():
        c,p=Clock(),ObservePolicy();b=book(tmp_path,c,p)
        if limit=='frames':
            # Tách cửa frame24 khỏi view12 để chứng minh chính frame25 bị chặn.
            p=replace(p,max_views=100)
        count=6 if limit=='speeches' else 12
        gap=180 if limit=='speeches' else 60
        for i in range(count):
            current=book(tmp_path,c,p);group=f'g{i}'
            assert current.begin_observe(group,p)
            assert current.observe_frame(group,p)
            if limit=='frames':
                assert current.observe_frame(group,p)
                assert not current.observe_frame(group,p)
            if limit=='speeches':
                assert await current.reserve_observe('t'+str(i),25,group,'tts',p)
                current.mark_unknown('t'+str(i))
            current.close_observe(group);c.advance(gap)
        snap=b.observe_snapshot(p)
        assert snap[limit] == {'views':12,'speeches':6,'frames':24}[limit]
        assert not book(tmp_path,c,p).begin_observe('extra',p)
        c.advance(3600-count*gap-.01)
        assert not b.begin_observe('still-in-window',p)
        c.advance(.01)
        assert b.begin_observe('first-expired',p)
    asyncio.run(scenario())


@pytest.mark.parametrize('change,tile,stable,eligible',[
    (799,0,2000,False),(800,0,2000,True),(99,2500,2000,False),
    (100,2499,2000,False),(100,2500,2000,True),(800,0,1999,False),
    (800,0,2000,True)])
def test_thresholds_for_whole_frame_small_region_and_stability(tmp_path,change,tile,stable,eligible):
    async def scenario():
        async with observe_rig(tmp_path) as r:
            await r.candidate(change_bp=change,tile_max_bp=tile,stable_ms=stable)
            await r.finish()
            assert bool(r.provider.calls)==eligible
            assert bool(r.frames)==eligible
            assert not r.tts.calls
    asyncio.run(scenario())


@pytest.mark.parametrize('age,eligible',[(119.99,True),(120,True),(120.01,False)])
def test_pending_candidate_ttl_never_resurrects_stale_frame(tmp_path,age,eligible):
    async def scenario():
        async with observe_rig(tmp_path) as r:
            r.app.voice.session.state='speaking'
            await r.candidate()
            r.clock.advance(age)
            r.app.voice.session.state='idle'
            await r.obs.tick();await r.finish()
            assert bool(r.provider.calls)==eligible
            assert not r.tts.calls
    asyncio.run(scenario())


def test_observe_button_off_is_not_reenabled_by_vision_resume(tmp_path):
    async def scenario():
        async with observe_rig(tmp_path) as r:
            await r.app.brain.on_client({'type':'observe_set','enabled':False})
            await r.app.set_controls(vision='paused')
            await r.app.set_controls(vision='on')
            r.clock.advance(180)
            await r.candidate();await r.finish()
            assert not r.obs.enabled and not r.frames and not r.provider.calls
    asyncio.run(scenario())


def test_midnight_restart_and_clock_rollback_do_not_reset_observe_allowance(tmp_path):
    async def scenario():
        c,p=Clock(),ObservePolicy();b=book(tmp_path,c,p,day=lambda:'day1')
        assert b.begin_observe('old-day',p)
        assert await b.reserve_observe('old-unknown',20,'old-day','llm',p)
        b.mark_unknown('old-unknown');b.close_observe('old-day')
        midnight=book(tmp_path,c,p,day=lambda:'day2')
        assert midnight.snapshot()['total_vnd']==0
        assert midnight.observe_snapshot(p)['observe_vnd']==20
        assert not midnight.begin_observe('too-soon',p)
        c.advance(-500)
        assert midnight.observe_snapshot(p)['observe_vnd']==20
        assert not midnight.begin_observe('after-clock-rollback',p)
    asyncio.run(scenario())


def test_multiple_sessions_race_for_single_group_and_hourly_hold(tmp_path):
    async def scenario():
        c,p=Clock(),ObservePolicy();b=book(tmp_path,c,p)
        assert await b.reserve('dialogue',6955)
        ledgers=[book(tmp_path,c,p) for _ in range(8)]
        admitted=await asyncio.gather(*(asyncio.to_thread(x.begin_observe,f's{i}',p)
                                       for i,x in enumerate(ledgers)))
        assert sum(admitted)==1
        assert b.observe_snapshot(p)['held_vnd']==45
        assert not await b.reserve('competing-dialogue',.01)
        winner=admitted.index(True)
        b.close_observe(f's{winner}')
        assert await b.reserve('after-release',.01)
        assert b.observe_snapshot(p)['views']==1
    asyncio.run(scenario())
