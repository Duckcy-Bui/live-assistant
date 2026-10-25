"""T5.18 (L-34): voice không bao giờ tự dừng nghe; lỗi STT/VAD/stream thì tự hồi phục. Offline, không GPU."""
import asyncio
import time
import threading
from server.voice.tests.wait_helpers import TEST_WAIT_S
from types import SimpleNamespace

import numpy as np
import pytest
from conftest import load16k

from server.voice import session as S
from server.voice.config import SttConfig
from server.voice.stt import Stt
from server.voice.tts import FakeTts
from test_session import SENT, Rig, ScriptedModel


class FlakyModel(ScriptedModel):
    """Lần gọi thứ `fail_on` (đếm từ 1) ném lỗi hoặc treo."""

    def __init__(self, texts, fail_on=(1,), mode='oom'):
        super().__init__(texts)
        self.n, self.fail_on, self.mode = 0, set(fail_on), mode
        self.release, self.finished = threading.Event(), threading.Event()

    def transcribe(self, audio, **kw):
        self.n += 1
        if self.n in self.fail_on:
            if self.mode == 'oom':
                raise RuntimeError('CUDA failed with error out of memory')
            try:
                assert self.release.wait(TEST_WAIT_S), 'test chưa thả thread STT giả'
                return iter([]), None
            finally:
                self.finished.set()
        return super().transcribe(audio, **kw)


def make(r, model, reload_ok=True, timeout=10.0):
    s = r.make()
    s.stt = Stt(SttConfig(timeout_s=timeout), model=model)
    calls = []

    def reload_sync():
        calls.append(1)
        if not reload_ok:
            raise RuntimeError('CUDA failed with error out of memory')
        return 'float16'
    s.stt.reload_sync = reload_sync
    return s, calls


async def utter(r, silence=1.2):
    def finals():
        return len(r.ev('user.utterance')) + len(r.ev('user.utterance_rejected'))
    before = finals()
    await r.silence(0.3)
    await r.feed(load16k(SENT))
    await r.silence(silence)
    await r.signals.until(lambda: finals() > before)


@pytest.fixture(autouse=True)
def fast_backoff(monkeypatch):
    monkeypatch.setattr(S, 'STT_RELOAD_BACKOFF_S', (0.0, 0.02, 0.05))


def test_stt_oom_drops_turn_reloads_and_keeps_listening():
    async def go():
        r = Rig()
        s, calls = make(r, FlakyModel(['câu hai'], fail_on=(1,)))
        await utter(r)
        await r.signals.until(lambda: any(e.get('code') == 'stt_recovered' for e in r.events))
        first = (list(r.ev('user.utterance_rejected')), s.state)
        await utter(r)
        return r, calls, first
    r, calls, (rej, state) = asyncio.run(go())
    assert rej and rej[0]['reason'] == 'stt_error' and state == 'idle'
    codes = [e.get('code') for e in r.events if e['type'] in ('voice.notice', 'voice.error')]
    assert 'stt_failed' in codes and 'stt_recovering' in codes and 'stt_recovered' in codes
    assert len(calls) == 1
    assert [u['text'] for u in r.ev('user.utterance')] == ['câu hai']     # lượt sau chạy bình thường


def test_stt_hang_times_out_and_recovers():
    async def go():
        r = Rig()
        model = FlakyModel(['sau khi treo'], fail_on=(1,), mode='hang')
        s, calls = make(r, model, timeout=0.2)
        t0 = time.monotonic()
        await utter(r)
        took = time.monotonic() - t0
        model.release.set()
        assert await asyncio.to_thread(model.finished.wait, TEST_WAIT_S)
        await r.signals.until(lambda: any(e.get('code') == 'stt_recovered' for e in r.events))
        await utter(r)
        return r, took
    r, took = asyncio.run(go())
    assert took < 0.9, 'micro không bị chặn lâu hơn timeout'
    assert r.ev('user.utterance_rejected')[0]['reason'] == 'stt_error'
    assert [u['text'] for u in r.ev('user.utterance')] == ['sau khi treo']


def test_reload_keeps_retrying_and_reports_unavailable():
    async def go():
        r = Rig()
        s, calls = make(r, FlakyModel(['x'], fail_on=(1,)), reload_ok=False)
        await utter(r)
        await r.signals.until(lambda: sum(e.get('code') == 'stt_unavailable' for e in r.events) >= 3)
        await utter(r)                                # trong lúc đang nạp lại: bỏ lượt ngay, không chặn
        n = len(calls)
        s._stt_reload.cancel()
        return r, n
    r, n = asyncio.run(go())
    assert n >= 3
    assert any(e.get('code') == 'stt_unavailable' for e in r.events)
    assert [x['reason'] for x in r.ev('user.utterance_rejected')] == ['stt_error', 'stt_error']


def test_stream_error_ends_speech_and_unmutes_half_duplex():
    async def go():
        r = Rig(half_duplex=True)
        s = r.make(engine=FakeTts(ms_per_char=50, chunk_ms=20))
        n = {'k': 0}

        async def broken_send(a):
            n['k'] += 1
            if n['k'] == 3:
                raise ConnectionError('trang mất kết nối')
        s.send_audio = broken_send
        st = s.speak(1)
        st.send_audio = broken_send
        st.feed('Một câu trả lời để gửi vài gói audio.')
        st.end()
        res = await asyncio.wait_for(st.done(), TEST_WAIT_S)
        await r.wait_state('idle')
        await asyncio.sleep(max(0, s.echo_until - time.monotonic()))  # đúng hạn echo của phiên
        await utter(r)
        return r, s, res
    r, s, res = asyncio.run(go())
    assert res.completed is False and res.reason == 'error'
    assert len(r.ev('user.utterance')) == 1, 'micro nghe lại được sau khi stream lỗi'


def test_vad_error_resets_and_continues(monkeypatch):
    async def go():
        r = Rig()
        s = r.make()
        orig = s.vad.push
        state = {'n': 0}

        def flaky(pcm):
            state['n'] += 1
            if state['n'] == 5:
                raise RuntimeError('onnxruntime lỗi')
            return orig(pcm)
        s.vad.push = flaky
        await utter(r)
        return r
    r = asyncio.run(go())
    assert any(e.get('code') == 'vad_reset' for e in r.events)
    assert len(r.ev('user.utterance')) == 1


def test_long_silence_still_listening():
    async def go():
        r = Rig()
        r.make()
        await r.silence(60.0)
        await utter(r)
        return r
    r = asyncio.run(go())
    assert len(r.ev('user.utterance')) == 1
