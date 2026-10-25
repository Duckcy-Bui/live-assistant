"""T5.68: chốt bằng phím (Enter) dùng lại bản STT tạm (speculative, speech_pause 450 ms) khi được, chạy lại khi không.

VAD Silero thật trên fixture, Whisper giả (có độ trễ để giả lập GPU đang bận), TTS giả. Không GPU, không API.
"""
import asyncio
import time

import numpy as np
from conftest import load16k
from server.voice.tests.wait_helpers import completed

from server.voice.tests.test_session import SENT, Rig, ScriptedModel, true_bounds


class SlowModel(ScriptedModel):
    """Whisper giả mất `delay_s` mỗi lần (chạy trong thread của Stt như model thật)."""

    def __init__(self, texts, delay_s=0.3):
        super().__init__(texts)
        self.delay_s = delay_s

    def transcribe(self, audio, **kw):
        time.sleep(self.delay_s)
        return super().transcribe(audio, **kw)


def speech():
    """Câu mẫu, cắt bỏ đuôi im lặng của file (để im lặng sau đó do test quyết định)."""
    x = load16k(SENT)
    _, t_end = true_bounds(x)
    return x[: (t_end + 30) * 16]


def rig(texts=('Câu thứ nhất.', 'Câu chạy lại.'), delay_s=0.0, **kw):
    r = Rig(texts=list(texts), end_of_turn_silence_ms=5000, **kw)
    r.model = SlowModel(list(texts), delay_s)
    return r


async def silence_until(r, kind, max_s=2.0):
    """Đưa im lặng từng gói 20 ms tới khi có sự kiện `kind`."""
    for _ in range(int(max_s / 0.02)):
        if r.ev(kind):
            return True
        await r.silence(0.02)
    return bool(r.ev(kind))


def utt(r):
    u = r.ev('user.utterance')
    assert len(u) == 1, r.events
    return u[0]


def test_enter_at_turn_pending_awaits_running_early_no_second_whisper():
    """Như bench H/I: Enter ngay khi trang nhận turn_pending (bản tạm vừa bắt đầu). Chờ chính bản tạm, không chạy lại."""
    async def go():
        r = rig(delay_s=0.3)
        s = r.make()
        await r.silence(0.3)
        await r.feed(speech())
        assert await silence_until(r, 'user.turn_pending')
        await s.on_client({'type': 'turn_commit', 'by': 'key'})
        return r
    r = asyncio.run(go())
    u = utt(r)
    assert u['commit_by'] == 'key' and u['text'] == 'Câu thứ nhất.'
    assert len(r.model.prompts) == 1, 'không chạy Whisper lần hai'
    assert u['stt_source'] == 'early' and u['stt_early_busy_at_commit'] is True
    assert 200 <= u['stt_wait_ms'] <= 600, 'phải chờ phần còn lại của bản tạm'
    assert u['voice_after_pause_ms'] == 0


def test_enter_after_early_done_no_wait():
    async def go():
        r = rig(delay_s=0.1)
        s = r.make()
        await r.silence(0.3)
        await r.feed(speech())
        assert await silence_until(r, 'user.turn_pending')
        await r.silence(0.3)
        await completed(s.early)           # bản tạm đã xong thật
        await s.on_client({'type': 'turn_commit', 'by': 'key'})
        return r
    r = asyncio.run(go())
    u = utt(r)
    assert len(r.model.prompts) == 1
    assert u['stt_source'] == 'early' and u['stt_early_busy_at_commit'] is False
    assert u['stt_wait_ms'] < 50


def test_enter_before_pause_runs_full_once():
    """Enter khi chưa im đủ 450 ms: chưa có bản tạm, chạy Whisper một lần cho cả câu."""
    async def go():
        r = rig()
        s = r.make()
        await r.silence(0.3)
        await r.feed(speech())
        await r.silence(0.2)
        await s.on_client({'type': 'turn_commit', 'by': 'key'})
        return r
    r = asyncio.run(go())
    u = utt(r)
    assert r.ev('user.turn_pending') == []
    assert len(r.model.prompts) == 1 and u['stt_source'] == 'full' and u['voice_after_pause_ms'] is None


def _resume_then_enter(tail: np.ndarray, flag_ms: int):
    async def go():
        r = rig(commit_reuse_tail_voice_ms=flag_ms)
        s = r.make()
        await r.silence(0.3)
        await r.feed(speech())
        assert await silence_until(r, 'user.turn_pending')
        await r.drain()
        await r.feed(tail)                  # tiếng mới sau bản tạm
        await r.silence(0.15)               # chưa đủ 450 ms để có bản tạm mới
        await s.on_client({'type': 'turn_commit', 'by': 'key'})
        return r
    return asyncio.run(go())


def test_new_speech_after_early_reruns_whole_utterance_even_with_flag():
    for flag in (0, 160):
        r = _resume_then_enter(speech(), flag)
        u = utt(r)
        assert len(r.ev('user.speech_resume')) == 1
        assert len(r.model.prompts) == 2, 'có tiếng mới: phải chạy lại cả câu'
        assert u['text'] == 'Câu chạy lại.' and u['stt_source'] == 'full'
        assert u['voice_after_pause_ms'] > 160


def short_blip() -> np.ndarray:
    """~0,1 s tiếng nói lấy giữa câu mẫu (đủ để VAD báo speech_resume)."""
    x = speech()
    mid = len(x) // 2
    return x[mid: mid + 1600]


def test_short_blip_after_early_flag_off_reruns_flag_on_reuses():
    r = _resume_then_enter(short_blip(), 0)
    u = utt(r)
    assert len(r.ev('user.speech_resume')) == 1, 'tiếng ngắn phải làm VAD báo nói tiếp, nếu không ca này vô nghĩa'
    tail = u['voice_after_pause_ms']
    assert tail is not None and 0 < tail <= 160
    assert len(r.model.prompts) == 2 and u['stt_source'] == 'full', 'mặc định (cờ tắt): giữ hành vi cũ'

    r = _resume_then_enter(short_blip(), 160)
    u = utt(r)
    assert len(r.model.prompts) == 1 and u['stt_source'] == 'early_short_tail'
    assert u['text'] == 'Câu thứ nhất.' and u['voice_after_pause_ms'] == tail


def test_short_tail_rule_only_for_key_commit():
    """Chốt do im lặng 5 s: sau tiếng ngắn đã có speech_pause mới (bản tạm mới), không cần luật đuôi ngắn."""
    async def go():
        r = rig(commit_reuse_tail_voice_ms=160)
        r.make()
        await r.silence(0.3)
        await r.feed(speech())
        assert await silence_until(r, 'user.turn_pending')
        await r.drain()
        await r.feed(short_blip())
        await r.silence(5.3)
        await r.drain()
        return r
    r = asyncio.run(go())
    u = utt(r)
    assert u['commit_by'] == 'silence' and u['stt_source'] == 'early' and u['voice_after_pause_ms'] == 0
    assert len(r.model.prompts) == 2, 'bản tạm thứ hai (sau tiếng ngắn) được dùng lại'


def test_flag_defaults_off_and_reads_from_config():
    from server.voice.config import VoiceConfig
    assert VoiceConfig().commit_reuse_tail_voice_ms == 0
    assert VoiceConfig.from_dict({'commit_reuse_tail_voice_ms': 160}).commit_reuse_tail_voice_ms == 160
