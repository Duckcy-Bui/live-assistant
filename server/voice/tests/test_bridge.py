"""Test tích hợp VoiceBridge với tầng /ws thật (server/app), brain giả của server/app, VAD Silero thật trên
audio fixture, STT giả và TTS giả. Không gọi API thật, không cần GPU."""
import asyncio
import contextlib
import threading

import pytest

pytest.importorskip('fastapi')
pytest.importorskip('uvicorn')
pytest.importorskip('websockets')

import uvicorn  # noqa: E402
from conftest import load16k, to_pcm16  # noqa: E402

from server.app import protocol as P  # noqa: E402
from server.app.fakes import FakeBrain  # noqa: E402
from server.app.tests.conftest import _free_port, page  # noqa: E402
from server.app.ws import AppConfig, create_app  # noqa: E402
from server.voice.bridge import VoiceBridge, make_voice_factory  # noqa: E402
from server.voice.config import SttConfig, TtsConfig, VoiceConfig  # noqa: E402
from server.voice.stt import Stt  # noqa: E402
from server.voice.tts import FakeTts  # noqa: E402
from test_session import ScriptedModel  # noqa: E402
from server.voice.tests.wait_helpers import TEST_WAIT_S  # noqa: E402

SENT = 'gemini-2.5-flash-preview-tts__Kore__s0.mp3'


@contextlib.contextmanager
def run_app(half_duplex=False, texts=('Bạn mở file README nhé.',), ms_per_char=20):
    cfg = VoiceConfig(half_duplex=half_duplex, end_of_turn_silence_ms=700)
    cfg.tts = TtsConfig(engine='fake', timeout_s=2.0)
    made = []

    def stt():
        return Stt(SttConfig(), model=ScriptedModel(texts))

    vf0 = make_voice_factory(cfg, load_models=False, stt=stt, engine=lambda: FakeTts(ms_per_char=ms_per_char))

    def vf(hooks):
        v = vf0(hooks)
        made.append(v)
        return v

    port = _free_port()
    app = create_app(AppConfig(port=port, hello_timeout_s=TEST_WAIT_S, idle_timeout_s=2 * TEST_WAIT_S), vf,
                     lambda ctx, voice: FakeBrain(ctx, voice, think_s=0.05, speed=20))
    ready = threading.Event()
    class ReadyServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets=sockets)
            if self.started:
                ready.set()
    server = ReadyServer(uvicorn.Config(app, host='127.0.0.1', port=port, log_level='warning',
                                           ws_max_size=P.MAX_FRAME_BYTES + 1024, ws_ping_interval=None))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    try:
        assert ready.wait(TEST_WAIT_S), 'fixture /ws chưa startup xong'
        yield port, made
    finally:
        server.should_exit = True
        th.join(TEST_WAIT_S)
        assert not th.is_alive(), 'fixture /ws chưa dừng'


async def send_pcm(p, pcm: bytes, realtime=False):
    for i in range(0, len(pcm), 640):
        await p.ws.send(P.encode_audio_in(p.audio_seq, pcm[i:i + 640]))
        p.audio_seq += 1
        if realtime:
            await asyncio.sleep(0.02)


async def speak_utterance(p, realtime=False):
    await send_pcm(p, b'\x00\x00' * (16000 * 3 // 10), realtime)
    await send_pcm(p, to_pcm16(load16k(SENT)), realtime)
    await send_pcm(p, b'\x00\x00' * (16000 * 12 // 10), realtime)


async def ack_until_done(p, turn):
    """Đóng vai trang: báo tts_state start/end cho từng câu, tới khi nhận assistant_done."""
    while True:
        m = await p.recv(TEST_WAIT_S)
        if isinstance(m, dict) and m.get('type') == 'tts_end' and m['turn'] == turn:
            await p.send({'type': 'tts_state', 'turn': turn, 'seg': m['seg'], 'state': 'start', 't_ms': P.now_ms()})
            await p.send({'type': 'tts_state', 'turn': turn, 'seg': m['seg'], 'state': 'end',
                          'played_ms': m['samples'] // 24, 't_ms': P.now_ms()})
        if isinstance(m, dict) and m.get('type') == 'assistant_done' and m['turn'] == turn:
            return m


def test_full_turn_through_ws():
    async def go(port):
        async with page(port) as p:
            await p.hello()
            await speak_utterance(p)
            st = await p.until_type('state', state='user_speaking')
            turn = st['turn']
            assert turn == 1
            await p.until_type('frame_request')                       # L-03: tầng /ws xin khung
            prev = await p.until_type('user_text', final=False)
            fin = await p.until_type('user_text', final=True)
            assert prev['turn'] == fin['turn'] == turn and fin['text'] == 'Bạn mở file README nhé.'
            done = await ack_until_done(p, turn)
            return p, done
    with run_app() as (port, made):
        p, done = asyncio.run(go(port))
    types = p.types()
    assert 'tts_start' in types and any(t.startswith('TTS_OUT t1') for t in types)
    assert done['interrupted'] is False and done['text'].startswith('Mình nghe: Bạn mở file README nhé.')
    t = done['timing']   # tên mốc L-14, do tầng /ws (ctx.turn_timing) ghi
    assert t['speech_end_ms'] is not None and t['turn_final_ms'] is not None
    assert t['tts_first_byte_ms'] is not None and t['playback_start_ms'] is not None
    assert t['speech_end_ms'] <= t['turn_final_ms'] <= t['tts_first_byte_ms'], t
    assert 'first_audio_sent_ms' not in t
    assert [m['state'] for m in p.got if isinstance(m, dict) and m.get('type') == 'state'][:2] == [
        'user_speaking', 'thinking']


def test_barge_in_through_ws_full_duplex():
    async def go(port):
        async with page(port) as p:
            await p.hello()
            await speak_utterance(p)
            await p.until(lambda m: not isinstance(m, dict) and m.turn == 1)   # TTS_OUT đầu tiên của lượt 1
            await speak_utterance(p, realtime=True)                            # nói chen
            stop = await p.until_type('tts_stop', turn=1)
            done = await p.until_type('assistant_done', turn=1)
            # state user_speaking của lượt 2 đến trước tts_stop (đã đọc qua), nên tìm trong mọi message đã nhận
            st2 = [m for m in p.got if isinstance(m, dict) and m.get('type') == 'state'
                   and m.get('state') == 'user_speaking' and m.get('turn') == 2]
            return stop, done, st2
    with run_app(half_duplex=False, ms_per_char=200) as (port, made):
        stop, done, st2 = asyncio.run(go(port))
    assert stop['reason'] == 'barge_in'
    assert done['interrupted'] is True
    assert st2, 'lượt nói chen được cấp số lượt mới qua next_turn()'


def test_rejected_utterance_dropped_on_page():
    async def go(port):
        async with page(port) as p:
            await p.hello()
            await speak_utterance(p)
            return await p.until_type('user_text', final=True)
    with run_app(texts=['Hãy subscribe cho kênh nhé']) as (port, made):
        m = asyncio.run(go(port))
    assert m.get('dropped') is True and m['text'] == ''


def test_set_budget_used_for_tts():
    class Budget:
        def __init__(self):
            self.reserved = []

        async def reserve(self, rid, upper):
            self.reserved.append(rid)
            return True

        def settle(self, rid, vnd, status):
            pass

        def mark_unknown(self, rid):
            pass

    async def go():
        sent = []

        class Hooks:
            async def emit(self, ev):
                sent.append(ev)

            async def send_audio(self, a):
                pass

            async def send_control(self, m):
                pass

            def next_turn(self):
                return 42
        b = VoiceBridge(Hooks(), VoiceConfig(), stt=Stt(SttConfig(), model=ScriptedModel([])),
                        engine=FakeTts(ms_per_char=5))
        budget = Budget()
        b.set_budget(budget)
        st = b.speak(42)
        st.feed('Một câu.')
        st.end()
        await st.done()
        return budget
    assert len(asyncio.run(go()).reserved) == 1


def test_stt_notices_match_ui_copy_section_12():
    """T5.25 (la-po 316fb2a): chữ notice STT phải đúng nguyên văn ui-copy mục 12."""
    import re
    from pathlib import Path
    from server.voice.bridge import STT_NOTICES
    doc = (Path(__file__).resolve().parents[3] / 'docs/spec/ui-copy.md').read_text(encoding='utf-8')
    for code in ('stt_recovering', 'stt_recovered', 'stt_unavailable'):
        m = re.search(rf'\| `notice code={code}`, `level=(\w+)` \| \*\*(.+?)\*\* \|', doc)
        assert m, code
        assert STT_NOTICES[code] == (m.group(1), m.group(2)), code
