"""T5.7: App/Brain/Voice thật, provider/TTS/ACK giả; không mạng/GPU/thiết bị."""
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import re
from types import SimpleNamespace
import time
import unicodedata
from unittest.mock import patch

import pytest

from server.app.session import AppSession
from server.app.tests.waits import WAIT_S, wait_until
from server.brain.commands import parse_command
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.profiles import load_profiles
from server.brain.session import BrainSession, SessionPolicy
from server.brain.test_runtime import FakeProvider, MODEL, RATES
from server.voice.bridge import VoiceBridge
from server.voice.config import VoiceConfig, TtsConfig
from server.voice.tts import FakeTts
from server.voice.vad import StreamingVad

ROOT = Path(__file__).resolve().parents[1]


def confusing_examples():
    """Lấy đủ câu trong phần Dễ nhầm, kể cả bảng hồ sơ VC01–04."""
    rows = []
    for line in (ROOT/'docs/spec/voice-commands.md').read_text().splitlines():
        if '**Dễ nhầm:**' in line:
            rows.extend(re.findall('“([^”]+)”', line))
        elif line.startswith('| VC-0'):
            rows.extend(re.findall('“([^”]+)”', line.split('|')[-2]))
    return list(dict.fromkeys(rows))


EXAMPLES = confusing_examples()
# Những ví dụ dẫn sang VC khác phải thực hiện đúng ý định, không cấm mọi lệnh.
CROSS_VC = {'Tôi muốn nghe lại câu trả lời': 'repeat', 'Nghe lại giúp tôi': 'clarify',
            'Dừng phiên': 'stop_session', 'Dừng': 'short_stop', 'thôi': 'short_stop',
            # VC12 chỉ nêu ví dụ không được dừng nhầm; hai câu này thuộc VC14.
            'Tóm tắt buổi': 'memory_summary',
            'Tóm tắt rồi dừng phiên': 'memory_summary_stop'}


class Rig:
    async def drain(self):
        if self.app.brain.control_task:
            await asyncio.wait_for(asyncio.shield(self.app.brain.control_task), WAIT_S)
        if self.app.brain.draft:
            await asyncio.wait_for(asyncio.shield(self.app.brain.draft.task), WAIT_S)
        if self.acks:
            await asyncio.wait_for(asyncio.gather(*self.acks), WAIT_S)

    def event(self, text, turn, kind='user.utterance'):
        return {'type': kind, 'turn': turn, 'utt_id': turn, 'text': text, 'revision': 1,
                'profile_epoch': self.app.voice.session.epoch,
                'speech_end_mono_ns': time.monotonic_ns()-800_000_000,
                'turn_final_ms': time.time()*1000}

    async def final(self, text, turn, was_speaking=False):
        self.app.voice.session.turn = turn
        self.app.voice.session.state = 'thinking'
        # Cùng đường emit mà STT/VAD dùng; không gửi text_in thay lời nói.
        await self.app.voice._emit({**self.event(text, turn, 'user.speech_start'),
                                    'was_speaking': was_speaking})
        event = self.event(text, turn)
        await asyncio.wait_for(self.app.voice._emit(event), WAIT_S)
        await self.drain()
        return event


@asynccontextmanager
async def rig(tmp_path):
    r = Rig()
    r.ledger = BudgetLedger(tmp_path/'fake-ledger.sqlite3', cap_vnd=1000)
    r.provider = FakeProvider([.001]*30)
    r.models, r.sent, r.audio, r.acks = [], [], [], []
    original = r.provider.stream
    async def stream(model, *args, **kwargs):
        r.models.append(model)
        async for event in original(model, *args, **kwargs):
            yield event
    r.provider.stream = stream
    # Các ca này đo tác dụng phụ/lệnh, không đo latency. Cho scheduler/SQLite/CPU
    # đủ dư địa, tránh timeout2–3s của fixture biến câu nội dung thành lỗi dưới tải.
    policy = Policy(hedge_enabled=False, attempt_first_text_timeout_s=WAIT_S,
                    total_turn_timeout_s=WAIT_S, close_timeout_s=WAIT_S)
    rates = {m: {**RATES[MODEL], 'reserve_vnd': 5}
             for m in (policy.light_model, policy.heavy_model)}
    r.engine = BrainEngine(r.provider, r.ledger, rates, policy)
    r.tts = FakeTts(ms_per_char=1)
    r.tts.cost_vnd = lambda *args, **kwargs: .5
    config = VoiceConfig(tts=TtsConfig(engine='fake', timeout_s=WAIT_S))
    def voice(hooks):
        with patch('server.voice.session.StreamingVad',
                   lambda cfg, **kw: StreamingVad(cfg, model=False)):
            return VoiceBridge(hooks, config, stt=object(), engine=r.tts)
    catalog = load_profiles(ROOT/'profiles')
    r.app = AppSession('attack-fixture', voice, lambda ctx, port:
                       BrainSession(ctx, port, r.engine, catalog,
                                    policy=SessionPolicy(voice_commands=True, memory=False,
                                                         final_audio_timeout_s=WAIT_S)))
    def send_json(msg):
        r.sent.append(msg)
        if msg['type'] == 'tts_end':
            r.acks.append(asyncio.create_task(r.app.voice.on_client({
                'type': 'tts_state', 'turn': msg['turn'], 'seg': msg['seg'],
                'state': 'end', 'played_ms': 1000, 't_ms': time.time()*1000})))
    r.app.conn = SimpleNamespace(send_json=send_json,
                                 send_tts=lambda *args: r.audio.append(args))
    try:
        yield r
    finally:
        await r.app.close()
        if r.acks:
            await asyncio.gather(*r.acks)


def test_spec_examples_cover_all_command_sections():
    assert len(EXAMPLES) >= 44
    assert set(CROSS_VC) <= set(EXAMPLES)
    # Khi spec thêm một mục Dễ nhầm, bộ tham số tự mở rộng theo.
    assert {'Đừng tạm dừng nghe', 'Đừng kết thúc phiên', 'Đừng nghĩ kỹ, trả lời ngắn thôi',
            'Đọc chữ hết', 'Tóm tắt rồi dừng phiên'} <= set(EXAMPLES)


@pytest.mark.parametrize('text', EXAMPLES)
@pytest.mark.parametrize('nfd_upper', [False, True])
def test_confusing_examples_parser_has_no_unintended_command(text, nfd_upper):
    value = unicodedata.normalize('NFD', text.upper()) if nfd_upper else text
    command = parse_command(value)
    assert (command.action if command else None) == CROSS_VC.get(text)


@pytest.mark.parametrize('text', EXAMPLES)
def test_confusing_examples_real_session_side_effects(tmp_path, text):
    async def scenario():
        async with rig(tmp_path) as r:
            controls = dict(r.app.controls)
            profile = r.app.brain.profile.id
            await r.final(text, 1)
            action = CROSS_VC.get(text)
            assert r.app.controls == controls
            assert r.app.brain.profile.id == profile
            assert not r.app.brain.next_heavy
            # Câu ghép VC14 có chủ đích dừng sau khi tóm tắt hoặc báo không thể tạo.
            # VC14 đơn không tự dừng; không ánh xạ câu ghép thành VC12 để bỏ tóm tắt.
            stops_session = action in {'stop_session', 'memory_summary_stop'}
            assert r.app.active == (not stops_session)
            assert r.app.voice.session.listening == (not stops_session)
            assert r.provider.calls == (0 if action else 1)
            assert r.models == ([] if action else [r.engine.policy.light_model])
            if action in {'memory_summary', 'memory_summary_stop'}:
                assert not r.app.brain.policy.memory
                assert not r.app.brain.memory.available
                assert r.app.brain.memory.store is None
                assert not r.app.brain.memory.drafts
                assert not r.app.brain.memory.busy
                assert all(not rows for rows in r.app.brain.memory.sources.values())
                assert not r.tts.calls and not r.audio
                assert r.ledger.snapshot()['total_vnd'] == 0
                replies = [m for m in r.sent if m['type'] == 'memory_result']
                assert len(replies) == 1 and replies[0]['code'] == 'disabled'
                assert not replies[0]['ok'] and 'draft' not in replies[0]
                stopped_at = [i for i, msg in enumerate(r.sent) if msg['type'] == 'session_stop']
                if action == 'memory_summary_stop':
                    assert len(stopped_at) == 1 and stopped_at[0] > r.sent.index(replies[0])
                else:
                    assert stopped_at == []
                assert any(m.get('code') == 'memory_disabled' and
                           m.get('message') == 'Ghi nhớ đang tắt cho hồ sơ này.'
                           for m in r.sent if m['type'] == 'notice')
            elif action == 'stop_session':
                assert not r.tts.calls and not r.audio
            elif action == 'short_stop':
                assert any('Bạn muốn hủy câu trả lời hay dừng phiên?' in m.get('text', '')
                           for m in r.sent if m['type'] == 'assistant_done')
            elif action == 'repeat':
                assert any('Chưa có câu trả lời đã đọc' in m.get('text', '')
                           for m in r.sent if m['type'] == 'assistant_done')
    asyncio.run(scenario())


@pytest.mark.parametrize('text', ['Dừng phiên', 'Kết thúc phiên', 'Dừng phiên rồi bật nghe lại'])
def test_stop_blocks_late_voice_text_replay_and_new_api(tmp_path, text):
    async def scenario():
        async with rig(tmp_path) as r:
            await r.final('Một câu hỏi trước khi dừng', 1)
            await r.final('Nghĩ kỹ', 2)
            assert r.app.brain.next_heavy
            calls = (r.provider.calls, len(r.tts.calls), len(r.audio))
            cost = r.ledger.snapshot()['total_vnd']
            stop = await r.final(text, 3)
            assert not r.app.active and not r.app.voice.session.listening
            assert not r.app.brain.next_heavy
            assert r.app.latest_frame() is None
            for turn, content in enumerate(['Tiếp tục nghe', 'Nghĩ kỹ câu này',
                                            'Nói lại', 'Một câu hỏi mới'], 4):
                await r.final(content, turn)
                await r.app.brain.on_voice_event(r.event(content, turn, 'user.utterance_partial'))
                await r.app.brain.on_client({'type': 'text_in', 'text': content})
            await r.app.brain.on_voice_event(stop)
            await r.drain()
            assert (r.provider.calls, len(r.tts.calls), len(r.audio)) == calls
            assert r.ledger.snapshot()['total_vnd'] == cost
            assert not r.app.active and not r.app.brain.next_heavy
            assert r.provider.active == 0
    asyncio.run(scenario())


def test_deep_flag_only_next_content_not_intervening_control(tmp_path):
    async def scenario():
        async with rig(tmp_path) as r:
            await r.final('Nghĩ kỹ', 1)
            assert r.app.brain.next_heavy and not r.models
            await r.final('Tiếp tục nghe', 2)
            assert r.app.brain.next_heavy and not r.models
            await r.final('Một câu hỏi nội dung', 3)
            assert not r.app.brain.next_heavy
            await r.final('Một câu hỏi tiếp theo', 4)
            assert r.models == [r.engine.policy.heavy_model, r.engine.policy.light_model]
    asyncio.run(scenario())


def test_deep_prefetch_preserves_flag_then_promotes_once(tmp_path):
    async def scenario():
        async with rig(tmp_path) as r:
            await r.final('Nghĩ kỹ', 1)
            partial = r.event('Giải thích lỗi này', 2, 'user.utterance_partial')
            await r.app.voice._emit(partial)
            await wait_until(lambda: r.app.brain.draft and r.app.brain.draft.result,
                             why="bản soạn chưa có kết quả")
            assert r.app.brain.next_heavy
            assert r.models == [r.engine.policy.heavy_model]
            await r.app.voice._emit({**partial, 'type': 'user.utterance',
                                      'turn_final_ms': time.time()*1000,
                                      'from_partial_revision': 1})
            await r.drain()
            assert not r.app.brain.next_heavy
            assert r.provider.calls == 1
            await r.final('Câu hỏi kế tiếp', 3)
            assert r.models == [r.engine.policy.heavy_model, r.engine.policy.light_model]
    asyncio.run(scenario())


def test_stop_detaches_running_prefetch_and_never_starts_confirmation_tts(tmp_path):
    async def scenario():
        async with rig(tmp_path) as r:
            r.provider.delays = [0]
            started,release = asyncio.Event(),asyncio.Event()
            original = r.provider.stream
            async def stream(*args, **kwargs):
                async for event in original(*args, **kwargs):
                    started.set()
                    await release.wait()
                    yield event
            r.provider.stream = stream
            await r.app.voice._emit(r.event('Câu hỏi đang soạn', 1, 'user.utterance_partial'))
            await asyncio.wait_for(started.wait(), WAIT_S)
            assert r.provider.active == 1
            await r.final('Dừng phiên', 2)
            assert not r.app.active and not r.app.voice.session.listening
            assert r.provider.active == 1 and r.provider.closed == 0
            assert len(r.engine.draining)==1
            assert r.provider.calls == 1 and not r.tts.calls and not r.audio
            cost = r.ledger.snapshot()['total_vnd']
            assert cost > 0  # Hủy không làm biến mất tiền giữ chỗ của lần đã gửi.
            release.set()
            await asyncio.wait_for(r.engine.wait_drained(), WAIT_S)
            assert r.provider.active==0 and r.provider.closed==1
            cost=r.ledger.snapshot()['total_vnd']
            await r.final('Tiếp tục nghe rồi nghĩ kỹ', 3)
            assert r.provider.calls == 1 and not r.tts.calls
            assert r.ledger.snapshot()['total_vnd'] == cost
    asyncio.run(scenario())


@pytest.mark.parametrize('reset', ['voice_profile', 'page_profile', 'voice_stop', 'page_stop', 'disconnect'])
def test_deep_flag_cleared_on_profile_stop_or_disconnect(tmp_path, reset):
    async def scenario():
        async with rig(tmp_path) as r:
            await r.final('Nghĩ kỹ', 1)
            assert r.app.brain.next_heavy
            if reset == 'voice_profile':
                await r.final('Chuyển sang code', 2)
            elif reset == 'page_profile':
                await r.app.brain.on_client({'type': 'profile_set', 'id': 'code'})
            elif reset == 'voice_stop':
                await r.final('Dừng phiên', 2)
            elif reset == 'page_stop':
                await r.app.stop_session(by='button')
            else:
                await r.app.brain.on_disconnect()
            await r.drain()
            assert not r.app.brain.next_heavy and not r.models
            if 'stop' in reset:
                await r.app.start_session({'controls': {'vision': 'off', 'listen': 'on'}})
            await r.final('Câu hỏi sau khi đổi trạng thái', 3)
            assert r.models == [r.engine.policy.light_model]
    asyncio.run(scenario())


@pytest.mark.parametrize('text', ['Dừng', 'Thôi'])
def test_short_stop_during_playback_keeps_session_sources_without_tts(tmp_path, text):
    async def scenario():
        async with rig(tmp_path) as r:
            await r.final(text, 1, was_speaking=True)
            assert r.app.active and r.app.voice.session.listening
            assert r.app.controls == {'vision': 'off', 'listen': 'on'}
            assert not r.models and not r.tts.calls and not r.audio
    asyncio.run(scenario())


@pytest.mark.parametrize('text', ['Dừng phiên', 'Tạm dừng nghe', 'Chuyển sang code', 'Nghĩ kỹ'])
def test_partial_command_cannot_control_sources_or_arm_heavy(tmp_path, text):
    async def scenario():
        async with rig(tmp_path) as r:
            await r.app.voice._emit(r.event(text, 1, 'user.utterance_partial'))
            await r.drain()
            assert r.app.active and r.app.voice.session.listening
            assert r.app.brain.profile.id == 'chung'
            assert not r.app.brain.next_heavy
            assert not r.models and not r.tts.calls
    asyncio.run(scenario())
