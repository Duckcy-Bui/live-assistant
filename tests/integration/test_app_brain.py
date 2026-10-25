"""AppSession + BrainSession + Engine/Provider/Ledger thật; chỉ giả HTTP/voice/page.

Không mở micro/loa, không socket, không đọc key thật. FakeVoice là cổng TTS của
owner; không thay BrainSession bằng một bộ điều phối mô phỏng khác.
"""
import asyncio
from server.app.tests.waits import WAIT_S
import base64
from contextlib import asynccontextmanager
from dataclasses import replace
import json
from pathlib import Path
import time

import httpx
import pytest

from bench.timing import assess_turn
from server.app import protocol as P
from server.app.session import AppSession
from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.profiles import load_profiles
from server.brain.session import BrainSession
from server.brain.test_session import FakeVoice

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]
MODEL = 'claude-haiku-4-5-20251001'
RATES = {MODEL: {'quotaType': 0, 'input': 1, 'completion': 5,
                 'cacheRead': .1, 'cacheWrite': 1.25, 'reserve_vnd': 5}}


class PagePort:
    def __init__(self, ctx):
        self.ctx, self.messages, self.ack = ctx, [], 'unchanged'

    def send_json(self, msg):
        self.messages.append(msg)
        if msg['type'] != 'frame_request' or self.ack == 'silent':
            return
        frame = self.ctx.latest_frame()
        if self.ack == 'missing':
            self.ctx.on_frame_unavailable(msg['id'])
        else:
            self.ctx.on_frame_unchanged({'id': msg['id'], 'frame_seq':
                                       frame.seq + (1 if self.ack == 'wrong_seq' else 0)})


@asynccontextmanager
async def session(tmp_path):
    requests, traces = [], []

    async def handler(request):
        requests.append(json.loads(request.content))
        events = [
            {'type': 'message_start', 'message': {'usage': {'input_tokens': 100}}},
            {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'Câu trả lời mẫu.'}},
            {'type': 'message_delta', 'usage': {'output_tokens': 10}},
            {'type': 'message_stop'},
        ]
        body = ''.join('data: ' + json.dumps(e) + '\n\n' for e in events)
        return httpx.Response(200, headers={'content-type': 'text/event-stream'}, content=body)

    book = BudgetLedger(tmp_path / 'app.sqlite3', cap_vnd=100, day=lambda: '2026-10-22')
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        engine = BrainEngine(AsyncProvider(client=client, key_reader=lambda: 'fixture-key'),
                             book, RATES, Policy(hedge_enabled=False))
        catalog = load_profiles(ROOT / 'profiles')
        ctx = AppSession('qa-integration', lambda hooks: FakeVoice(),
                         lambda ctx, voice: BrainSession(ctx, voice, engine, catalog, trace=traces.append))
        ctx.voice.brain = ctx.brain
        ctx.controls['vision'] = 'on'
        ctx.conn = PagePort(ctx)
        image = (ROOT / 'tests/fixtures/terminal-error.jpg').read_bytes()
        ctx.on_frame(P.FrameIn(7, P.now_ms(), 1280, 720, 0, 1, 0, image))
        try:
            yield ctx, requests, book, traces
        finally:
            await ctx.brain.close()


def utterance(revision=1, text='Hỏi câu mẫu.', turn=1):
    return {'type': 'user.utterance_partial', 'turn': turn, 'utt_id': turn,
            'revision': revision, 'text': text, 'profile_epoch': 1,
            'speech_end_mono_ns': time.monotonic_ns() - 800_000_000,
            'speech_end_ms': P.now_ms() - 5000}


async def ready(ctx):
    async def poll():
        while not (ctx.brain.draft.result and ctx.voice.streams[-1].tts.done()):
            await asyncio.sleep(.001)
    await asyncio.wait_for(poll(), WAIT_S)


async def final(ctx, event):
    ev = {**event, 'type': 'user.utterance', 'from_partial_revision': event['revision'],
          'turn_final_ms': P.now_ms()}
    await ctx.brain.on_voice_event(ev)
    await asyncio.wait_for(asyncio.shield(ctx.brain.draft.task), WAIT_S)
    # FakeSpeech.done() có thể về trước task settle TTS, như callback cost thật.
    if ctx.voice.streams[-1].tts:
        await ctx.voice.streams[-1].tts
    return ev


def test_static_frame_confirmation_promotes_after_five_seconds_without_new_llm(tmp_path):
    async def scenario():
        async with session(tmp_path) as (ctx, requests, book, traces):
            frame = ctx.latest_frame()
            frame.received_mono -= 5
            frame.last_confirmed_mono -= 5
            ev = utterance()
            await ctx.brain.on_voice_event(ev)
            await ready(ctx)
            assert frame.last_confirmed_mono > frame.received_mono + 4
            assert not ctx.voice.outputs
            assert not any(m['type'].startswith('assistant_') for m in ctx.conn.messages)
            before = book.snapshot()['total_vnd']
            # Không đợi wall clock 5s: tuổi xác nhận tăng 5s, nội dung/epoch vẫn như cũ.
            frame.last_confirmed_mono -= 5
            event = await final(ctx, ev)
            assert len(requests) == ctx.stats.frames_unchanged_ok == 1
            assert ctx.stats.frames == 1  # unchanged không upload JPEG lần hai.
            block = requests[0]['messages'][-1]['content'][0]
            assert base64.b64decode(block['source']['data']) == frame.jpeg
            done = next(m for m in ctx.conn.messages if m['type'] == 'assistant_done')
            assert done['with_frame'] and not done['interrupted']
            assert done['timing']['promote_ms'] >= event['turn_final_ms']
            assert book.snapshot()['total_vnd'] == before
            assert any(t['type'] == 'speculative_promoted' for t in traces)
    asyncio.run(scenario())


@pytest.mark.parametrize('ack', ['missing', 'wrong_seq', 'silent'])
def test_final_without_confirmation_omits_even_cached_image_and_sends_notice(tmp_path, ack):
    async def scenario():
        async with session(tmp_path) as (ctx, requests, book, traces):
            ctx.conn.ack = ack
            # Chỉ rút thời gian chờ để test nhanh; runtime vẫn dùng cấu hình policy.
            ctx.brain.policy = replace(ctx.brain.policy, max_frame_age_ms=30)
            await final(ctx, utterance())
            blocks = requests[0]['messages'][-1]['content']
            assert all(b['type'] != 'image' for b in blocks)
            assert 'không có ảnh hiện tại' in str(blocks).lower()
            assert any(m.get('code') == 'frame_unavailable' for m in ctx.conn.messages)
            assert not ctx._pending
            if ack == 'wrong_seq':
                assert ctx.stats.frames_unchanged_rejected == 1
    asyncio.run(scenario())


def test_resume_cancels_pending_frame_wait_before_http_or_cost(tmp_path):
    async def scenario():
        async with session(tmp_path) as (ctx, requests, book, traces):
            ctx.conn.ack = 'silent'
            await ctx.brain.on_voice_event(utterance())
            while not ctx._pending:
                await asyncio.sleep(0)
            await ctx.brain.on_voice_event({'type': 'user.speech_resume', 'turn': 1})
            assert not ctx._pending and not requests
            assert book.snapshot()['total_vnd'] == 0
            assert not ctx.voice.outputs
    asyncio.run(asyncio.wait_for(scenario(), WAIT_S))


def test_discard_retains_llm_and_tts_cost_then_new_final_charges_once(tmp_path):
    async def scenario():
        async with session(tmp_path) as (ctx, requests, book, traces):
            await ctx.brain.on_voice_event(utterance())
            await ready(ctx)
            discarded = book.snapshot()['total_vnd']
            assert discarded > 2  # TTS giả 2đ cộng usage LLM thật qua parser.
            await ctx.brain.on_voice_event({'type': 'user.speech_resume', 'turn': 1})
            assert not ctx.brain.history and not ctx.voice.outputs
            assert book.snapshot()['total_vnd'] == discarded
            await final(ctx, utterance(2, 'Câu đã sửa.'))
            assert len(requests) == 2
            assert book.snapshot()['total_vnd'] == pytest.approx(discarded * 2)
            # Replay cost event không cộng tiền lần nữa.
            rid = ctx.voice.streams[0].request_id
            await ctx.brain.on_voice_event({'type': 'voice.cost', 'tts_request_id': rid})
            assert ctx.brain._cost()['session'] == pytest.approx(discarded * 2)
    asyncio.run(scenario())


def test_paused_vision_does_not_request_or_send_cached_image(tmp_path):
    async def scenario():
        async with session(tmp_path) as (ctx, requests, book, traces):
            await ctx.set_controls(vision='paused')
            await final(ctx, utterance())
            assert ctx.latest_frame() is None
            assert not any(m['type'] == 'frame_request' for m in ctx.conn.messages)
            assert all(b['type'] != 'image' for b in requests[0]['messages'][-1]['content'])
    asyncio.run(scenario())


def test_app_normalizes_playback_clock_then_bench_uses_final_and_roundtrip(tmp_path):
    async def scenario():
        async with session(tmp_path) as (ctx, requests, book, traces):
            received = []
            async def on_client(msg):
                received.append(msg)
            ctx.voice.on_client = on_client
            ctx.on_ping({'clock': {'offset_ms': 1000, 'rtt_ms': 4}})
            for name, value in {'speech_end_ms': 1000, 'turn_final_ms': 6000,
                                'llm_first_text_ms': 5000, 'tts_first_byte_ms': 6050}.items():
                ctx._mark(1, name, value)
            await ctx.on_tts_state({'type': 'tts_state', 'turn': 1, 'seg': 0,
                                    'state': 'start', 't_ms': 5200, 'output_latency_ms': 70})
            assert received[0]['t_ms'] == 6200 and received[0]['t_ms_page'] == 5200
            row = {**ctx.turn_timing(1), 'mode': 'mock', 'timing_clock': 'server',
                   'device_id': 'fixture', 'clock_sync_uncertainty_ms': ctx.clock.rtt_ms / 2,
                   'device_roundtrip_ms': 200,
                   'device_calibration': {'id': 'mock', 'device_id': 'fixture', 'conditions_match': True}}
            result = assess_turn(row)
            assert result['perceived_latency_ms'] == 400
            assert result['latency_from_speech_end_ms'] == 5400
            assert result['output_latency_ms'] == 70  # Không cộng thêm vào roundtrip.
            assert result['input_latency_ms'] is None
            assert result['acceptance'] == 'unassessed'
    asyncio.run(scenario())
