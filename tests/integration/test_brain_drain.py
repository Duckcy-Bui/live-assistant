"""T4.33/L36: tấn công stream HTTP giả có chốt EOF; không API/GPU/key thật."""
import asyncio
from server.app.tests.waits import WAIT_S
from contextlib import asynccontextmanager
from dataclasses import replace
import json

import httpx
import pytest

from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError
from server.brain.session import BrainSession, SessionPolicy
from server.brain.test_session import FakeContext, FakeVoice

MODEL='claude-haiku-4-5-20251001'
RATES={MODEL:{'quotaType':0,'input':1,'completion':5,'cacheRead':.1,'cacheWrite':1.25,'reserve_vnd':8}}


def wire(event): return ('data: '+json.dumps(event,ensure_ascii=False)+'\n\n').encode()


class GatedSSE(httpx.AsyncByteStream):
    def __init__(self, *, initial_text=None, final_text='không được phát chữ muộn', input_tokens=100,
                 output_tokens=7, initial_bytes=None):
        self.waiting=asyncio.Event();self.release=asyncio.Event()
        self.closed=False;self.final_sent=False;self.early_close=False
        self.initial_text=initial_text;self.final_text=final_text
        self.input_tokens=input_tokens;self.output_tokens=output_tokens
        self.initial_bytes=initial_bytes
        self.physical_eof=False;self.stop_sent=asyncio.Event();self.tail_release=asyncio.Event();self.tail_release.set()
    async def __aiter__(self):
        if self.initial_bytes:yield self.initial_bytes
        yield wire({'type':'message_start','message':{'usage':{'input_tokens':self.input_tokens,'output_tokens':0}}})
        if self.initial_text:
            yield wire({'type':'content_block_delta','delta':{'type':'text_delta','text':self.initial_text}})
        self.waiting.set()
        await self.release.wait()
        if self.final_text:
            yield wire({'type':'content_block_delta','delta':{'type':'text_delta','text':self.final_text}})
        yield wire({'type':'message_delta','usage':{'output_tokens':self.output_tokens}})
        self.final_sent=True
        self.stop_sent.set()
        yield wire({'type':'message_stop'})
        await self.tail_release.wait()
        yield b': trailing transport bytes\n\n'
        self.physical_eof=True
    async def aclose(self):
        self.early_close=not self.physical_eof;self.closed=True


@asynccontextmanager
async def runtime(tmp_path,bodies,**overrides):
    calls=[];traces=[];closed=asyncio.Event()
    async def handler(request):
        body=bodies[len(calls)];calls.append(request)
        return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=body)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider=AsyncProvider(client=client,key_reader=lambda:'fixture-not-a-key')
        original_close=provider.aclose
        async def provider_close():
            closed.set();await original_close()
        provider.aclose=provider_close
        book=BudgetLedger(tmp_path/'drain.sqlite3',cap_vnd=20000)
        p=replace(Policy(),hedge_enabled=False,attempt_first_text_timeout_s=1,total_turn_timeout_s=2,
                  header_timeout_s=1,stream_idle_timeout_s=2,drain_timeout_s=3,close_timeout_s=.2)
        p=replace(p,**overrides)
        engine=BrainEngine(provider,book,RATES,p,trace=traces.append)
        try:
            yield engine,book,traces,calls,closed
        finally:
            for b in bodies:b.release.set();b.tail_release.set()
            await asyncio.wait_for(engine.wait_drained(),WAIT_S)
            await engine.aclose()


async def start_and_cancel(engine,body,output):
    async def text(delta):output.append(delta)
    task=asyncio.create_task(engine.generate('fixture',on_text=text))
    await asyncio.wait_for(body.waiting.wait(),WAIT_S)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):await task


def test_default_boundaries_are_30_90_and_four_drains():
    p=Policy()
    assert (p.stream_idle_timeout_s,p.drain_timeout_s,p.max_draining)==(30,90,4)
    assert SessionPolicy().final_audio_timeout_s==12
    assert p.drain_notice_interval_s==60


def test_cancel_keeps_http_open_until_final_usage_and_never_delivers_late_text(tmp_path):
    async def scenario():
        b=GatedSSE();output=[]
        async with runtime(tmp_path,[b]) as (e,book,trace,calls,_):
            await start_and_cancel(e,b,output)
            assert not b.closed and len(e.draining)==1 and not e.busy
            assert book.snapshot()['unknown_vnd']==8
            b.release.set();await asyncio.wait_for(e.wait_drained(),WAIT_S)
            assert b.closed and not b.early_close and not output and not e.draining
            assert book.snapshot()['unknown_vnd']==0
            assert book.snapshot()['total_vnd']==pytest.approx(.43875)
            assert len(calls)==1
            assert 'không được phát' not in json.dumps(trace,ensure_ascii=False)
            end=next(x for x in trace if x['type']=='attempt_end')
            assert end['usage']['output_tokens']==7
    asyncio.run(scenario())


def test_message_stop_waits_for_physical_eof_before_http_close_and_settlement(tmp_path):
    async def scenario():
        b=GatedSSE(final_text='complete');b.release.set();b.tail_release.clear()
        async with runtime(tmp_path,[b]) as (e,book,trace,calls,_):
            out=[]
            async def text(delta):out.append(delta)
            task=asyncio.create_task(e.generate('fixture',on_text=text))
            await asyncio.wait_for(b.stop_sent.wait(),WAIT_S)
            await asyncio.sleep(0)
            assert not b.closed and not b.physical_eof and not task.done()
            assert book.snapshot()['unknown_vnd']==8
            b.tail_release.set();result=await asyncio.wait_for(task,WAIT_S)
            assert result.text=='complete' and b.closed and b.physical_eof and not b.early_close
            assert book.snapshot()['unknown_vnd']==0
    asyncio.run(scenario())


@pytest.mark.parametrize('fault',[b'data: {broken\n\n',b'data: \xff\xfe\n\n'])
def test_malformed_sse_is_drained_to_eof_without_output_or_retry(tmp_path,fault):
    async def scenario():
        b=GatedSSE(initial_bytes=fault)
        async with runtime(tmp_path,[b]) as (e,book,trace,calls,_):
            out=[]
            async def text(delta):out.append(delta)
            task=asyncio.create_task(e.generate('fixture',on_text=text))
            await asyncio.wait_for(b.waiting.wait(),WAIT_S);await asyncio.sleep(0)
            assert not b.closed and not task.done()
            b.release.set()
            with pytest.raises(ProviderError,match='invalid_sse'):await task
            assert b.closed and b.physical_eof and not b.early_close and not out
            assert book.snapshot()['unknown_vnd']==8 and len(calls)==1
    asyncio.run(scenario())


def test_hedge_loser_drains_while_following_turn_can_complete(tmp_path):
    async def scenario():
        loser=GatedSSE()
        winner=GatedSSE(final_text='winner');winner.release.set()
        following=GatedSSE(final_text='following');following.release.set()
        output=[]
        async with runtime(tmp_path,[loser,winner,following],hedge_enabled=True,
                           light_hedge_after_s=.02) as (e,book,trace,calls,_):
            async def text(delta):output.append(delta)
            result=await e.generate('fixture',on_text=text)
            assert result.hedged and output==['winner'] and not loser.closed
            await e.generate('next',on_text=text)
            assert output==['winner','following'] and len(calls)==3
            assert len(e.draining)==1 and book.snapshot()['unknown_vnd']==8
            loser.release.set();await e.wait_drained()
            assert not loser.early_close and output==['winner','following']
            assert book.snapshot()['total_vnd']==pytest.approx(3*.43875)
    asyncio.run(scenario())


@pytest.mark.parametrize('kind',['barge_in','session_stop','final_deadline','session_close'])
def test_session_cancel_paths_detach_but_keep_http_until_eof(tmp_path,kind):
    async def scenario():
        from pathlib import Path
        from server.brain.profiles import load_profiles
        b=GatedSSE(initial_text='Câu mẫu chưa hoàn tất.' if kind=='final_deadline' else None)
        async with runtime(tmp_path,[b]) as (e,book,trace,calls,provider_closed):
            ctx,voice=FakeContext(),FakeVoice()
            ctx.controls={'vision':'off','listen':'on'};ctx.frame=None
            catalog=load_profiles(Path(__file__).resolve().parents[2]/'profiles')
            brain=BrainSession(ctx,voice,e,catalog,policy=SessionPolicy(final_audio_timeout_s=.05))
            voice.brain=brain
            partial={'type':'user.utterance_partial','turn':1,'utt_id':1,'revision':1,'text':'Hỏi mẫu',
                     'profile_epoch':voice.epoch,'speech_end_mono_ns':__import__('time').monotonic_ns()-800_000_000}
            try:
                await brain.on_voice_event(partial)
                await asyncio.wait_for(b.waiting.wait(),WAIT_S)
                if kind=='barge_in':
                    await brain.on_voice_event({'type':'user.speech_start','turn':2,'utt_id':2})
                elif kind=='session_stop':
                    ctx.active=False;await brain.on_client({'type':'session_stop'})
                elif kind=='session_close':await brain.close()
                else:
                    await brain.on_voice_event({**partial,'type':'user.utterance','from_partial_revision':1,
                                               'turn_final_ms':__import__('time').time()*1000})
                    task=brain.draft.task
                    with pytest.raises(asyncio.CancelledError):await asyncio.wait_for(asyncio.shield(task),WAIT_S)
                assert not b.closed and len(e.draining)==1 and not provider_closed.is_set()
                b.release.set();await asyncio.wait_for(e.wait_drained(),WAIT_S)
                assert b.closed and not b.early_close and len(calls)==1
                assert book.snapshot()['unknown_vnd']==0
                assert not any('không được phát' in m.get('delta','') for m in ctx.messages)
            finally:await brain.close()
    asyncio.run(scenario())


@pytest.mark.parametrize('mode,expected',[('idle','idle_30s'),('drain','drain_90s')])
def test_forced_timeout_keeps_full_unknown_and_warns_without_content(tmp_path,mode,expected):
    async def scenario():
        b=GatedSSE();out=[]
        opts={'stream_idle_timeout_s':.05} if mode=='idle' else {'drain_timeout_s':.05}
        async with runtime(tmp_path,[b],**opts) as (e,book,trace,calls,_):
            await start_and_cancel(e,b,out)
            await asyncio.wait_for(e.wait_drained(),WAIT_S)
            assert b.closed and b.early_close and not out
            assert book.snapshot()['total_vnd']==book.snapshot()['unknown_vnd']==8
            warning=next(x for x in trace if x['type']=='drain_warning')
            assert warning['level']=='WARNING' and warning['model']==MODEL and warning['attempt_id']
            assert warning.get('reason')==expected
            assert 'không được phát' not in json.dumps(warning,ensure_ascii=False)
    asyncio.run(scenario())


def test_pool_full_evicts_oldest_drain_only_and_never_blocks_new_generation(tmp_path):
    async def scenario():
        bodies=[GatedSSE() for _ in range(5)]
        fast=GatedSSE(final_text='new foreground');fast.release.set()
        out=[]
        async with runtime(tmp_path,[*bodies,fast]) as (e,book,trace,calls,_):
            for body in bodies[:4]:await start_and_cancel(e,body,out)
            assert len(e.draining)==4 and not any(b.closed for b in bodies)
            oldest=next(iter(e.draining))
            await start_and_cancel(e,bodies[4],out)
            assert len(e.draining)==4 and oldest not in e.draining
            assert bodies[0].closed and bodies[0].early_close
            assert all(not b.closed for b in bodies[1:])
            async def text(delta):out.append(delta)
            result=await asyncio.wait_for(e.generate('next',on_text=text),WAIT_S)
            assert result.text=='new foreground' and len(e.draining)==4
            for b in bodies[1:]:b.release.set()
            await e.wait_drained()
            assert book.snapshot()['unknown_vnd']==8
            assert book.snapshot()['total_vnd']==pytest.approx(8+5*.43875)
            warnings=[x for x in trace if x['type']=='drain_warning']
            assert len(warnings)==1 and warnings[0].get('reason')=='pool_full'
            assert warnings[0]['attempt_id']==oldest
    asyncio.run(scenario())


def test_drain_notice_is_throttled_to_once_per_60_seconds(tmp_path):
    async def scenario():
        from pathlib import Path
        from server.brain.profiles import load_profiles
        from types import SimpleNamespace
        clock=[10000.]
        async with runtime(tmp_path,[]) as (engine,_,_,_,_):
            engine.budget.clock=SimpleNamespace(mono=lambda:clock[0],wall=lambda:1800000000+clock[0])
            ctx,voice=FakeContext(),FakeVoice()
            brain=BrainSession(ctx,voice,engine,load_profiles(Path(__file__).resolve().parents[2]/'profiles'))
            voice.brain=brain
            for i in range(3):
                engine.trace({'type':'drain_warning','reason':'pool_full','level':'WARNING',
                              'model':MODEL,'attempt_id':f'fixture-{i}'})
            await asyncio.sleep(0)
            try:
                notices=[m for m in ctx.messages if m.get('code')=='llm_drain_incomplete']
                assert len(notices)==1
                clock[0]+=59.99
                engine.trace({'type':'drain_warning','reason':'pool_full','model':MODEL,'attempt_id':'late-before'})
                await asyncio.sleep(0)
                assert len([m for m in ctx.messages if m.get('code')=='llm_drain_incomplete'])==1
                clock[0]+=.01
                engine.trace({'type':'drain_warning','reason':'pool_full','model':MODEL,'attempt_id':'at60'})
                await asyncio.sleep(0)
                assert len([m for m in ctx.messages if m.get('code')=='llm_drain_incomplete'])==2
            finally:await brain.close()
    asyncio.run(scenario())
