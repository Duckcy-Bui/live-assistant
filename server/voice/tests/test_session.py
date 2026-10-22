"""Test VoiceSession: VAD thật trên fixture, STT giả (không GPU), TTS giả. Không gọi API thật."""
import asyncio
from types import SimpleNamespace

import numpy as np
import pytest
from conftest import load16k, to_pcm16

from server.voice.config import SttConfig, TtsConfig, VoiceConfig
from server.voice.session import VoiceSession
from server.voice.stt import Stt
from server.voice.tts import FakeTts

T0 = 1_800_000_000_000.0   # t_ms của gói AUDIO_IN đầu tiên


class ScriptedModel:
    """Giả WhisperModel: trả lần lượt các câu trong `texts`, ghi lại prompt."""

    def __init__(self, texts, logprob=-0.2):
        self.texts = list(texts)
        self.prompts = []
        self.logprob = logprob

    def transcribe(self, audio, **kw):
        self.prompts.append(kw.get('initial_prompt'))
        t = self.texts.pop(0) if self.texts else 'câu thêm'
        seg = SimpleNamespace(text=t, start=0.0, end=len(audio) / 16000, avg_logprob=self.logprob,
                              no_speech_prob=0.0, compression_ratio=1.0)
        return iter([seg]), None


class Rig:
    def __init__(self, texts=('Câu thứ nhất.',), **cfg_kw):
        self.cfg = VoiceConfig(**cfg_kw)
        self.cfg.tts = TtsConfig(engine='fake', timeout_s=1.0)
        self.model = ScriptedModel(texts)
        self.events, self.controls, self.audio = [], [], []
        self.pos_ms = 0.0

    async def emit(self, e):
        self.events.append(e)

    async def send_control(self, m):
        self.controls.append(m)

    async def send_audio(self, a):
        self.audio.append(a)

    def make(self, engine=None):
        self.s = VoiceSession(self.cfg, self.emit, self.send_audio, self.send_control,
                              stt=Stt(SttConfig(), model=self.model), engine=engine or FakeTts(ms_per_char=30))
        return self.s

    async def feed(self, x: np.ndarray, realtime=False):
        pcm = to_pcm16(x)
        for i in range(0, len(pcm), 640):
            await self.s.feed_mic(pcm[i:i + 640], T0 + self.pos_ms)
            self.pos_ms += 20
            await asyncio.sleep(0.02 if realtime else 0)

    async def silence(self, sec, realtime=False):
        await self.feed(np.zeros(int(sec * 16000), np.float32), realtime)

    def ev(self, t):
        return [e for e in self.events if e['type'] == t]


SENT = 'gemini-2.5-flash-preview-tts__Kore__s0.mp3'      # một câu, không ngừng giữa câu
COMMA = 'gpt-4o-mini-tts__coral__s3.mp3'                 # có ngừng ~0,6 s ở dấu phẩy


def true_bounds(x):
    f = x[: len(x) // 160 * 160].reshape(-1, 160)
    on = np.where(20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-9) > -40)[0]
    return on[0] * 10, (on[-1] + 1) * 10   # ms


def test_utterance_with_l01_timing_and_early_stt_reused():
    async def go():
        r = Rig()
        r.make()
        await r.silence(0.5)
        x = load16k(SENT)
        await r.feed(x)
        await r.silence(1.2)
        await asyncio.sleep(0.05)
        return r, x
    r, x = asyncio.run(go())
    u = r.ev('user.utterance')
    assert len(u) == 1 and u[0]['text'] == 'Câu thứ nhất.'
    assert len(r.model.prompts) == 1, 'STT sớm được dùng lại, không chạy Whisper lần hai'
    assert u[0]['from_partial_revision'] == 1
    t_start, t_end = true_bounds(x)
    true_end_ms = T0 + 500 + t_end
    assert abs(u[0]['speech_end_ms'] - true_end_ms) <= 150, 'speech_end_ms = khung có giọng cuối (L-01)'
    assert 650 <= u[0]['turn_final_ms'] - u[0]['speech_end_ms'] <= 750
    assert abs(u[0]['speech_start_ms'] - (T0 + 500 + t_start)) <= 150
    assert [c['state'] for c in r.controls if c['type'] == 'state'] == ['user_speaking', 'thinking']
    assert r.ev('user.utterance_partial') == [], 'speculative_stt mặc định tắt'
    assert len(r.ev('user.transcript_preview')) == 1


def test_resume_after_pause_reruns_stt_and_emits_resume():
    async def go():
        r = Rig(texts=['phần đầu', 'Bạn commit rồi push lên branch feature, sau đó tạo pull request.'],
                speculative_stt=True)
        r.make()
        await r.silence(0.5)
        await r.feed(load16k(COMMA))
        await r.silence(1.2)
        await asyncio.sleep(0.05)
        return r
    r = asyncio.run(go())
    res = r.ev('user.speech_resume')
    assert len(res) == 1 and res[0]['revision'] == 1, 'brain hủy speculation của revision 1'
    p = r.ev('user.utterance_partial')
    # ngừng ở dấu phẩy -> partial 1; nói tiếp; ngừng 450 ms trước khi chốt -> partial 2 (cả câu)
    assert [(x['revision'], x['text'][:9]) for x in p] == [(1, 'phần đầu'), (2, 'Bạn commi')]
    u = r.ev('user.utterance')
    assert len(u) == 1 and u[0]['from_partial_revision'] == 2 and u[0]['text'].startswith('Bạn commit')
    assert len(r.model.prompts) == 2, 'không chạy Whisper lần ba khi chốt'


def test_prompt_change_applies_at_next_utterance():
    async def go():
        r = Rig(texts=['một', 'hai'])
        s = r.make()
        e1 = s.set_stt_prompt('NestWidget, Brief')
        await r.silence(0.3)
        x = load16k(SENT)
        await r.feed(x[: len(x) // 2])
        e2 = s.set_stt_prompt('pytest, Git')        # đổi khi đang nói: chưa áp dụng cho câu này
        await r.feed(x[len(x) // 2:])
        await r.silence(1.2)
        await r.feed(x)
        await r.silence(1.2)
        await asyncio.sleep(0.05)
        return r, e1, e2
    r, e1, e2 = asyncio.run(go())
    assert r.model.prompts == ['NestWidget, Brief', 'pytest, Git']
    u = r.ev('user.utterance')
    assert [x['profile_epoch'] for x in u] == [e1, e2]


def test_rejected_goes_to_idle_not_brain():
    async def go():
        r = Rig(texts=['Hãy subscribe cho kênh nhé'])
        r.make()
        await r.silence(0.3)
        await r.feed(load16k(SENT))
        await r.silence(1.2)
        await asyncio.sleep(0.05)
        return r
    r = asyncio.run(go())
    assert r.ev('user.utterance') == []
    assert r.ev('user.utterance_rejected')[0]['reason'] == 'hallucination'
    assert r.s.state == 'idle'


def test_barge_in_cancels_speech_when_full_duplex():
    async def go():
        r = Rig(half_duplex=False)
        s = r.make(engine=FakeTts(ms_per_char=200, chunk_ms=20))
        st = s.speak(1)
        st.feed('Đây là một câu trả lời dài để còn đang phát khi người dùng nói chen vào.')
        st.end()
        await asyncio.sleep(0.05)
        assert s.state == 'speaking'
        await r.feed(load16k(SENT))
        await asyncio.sleep(0.1)
        return r, await st.done()
    r, res = asyncio.run(go())
    assert res.reason == 'barge_in' and not res.completed
    assert any(c['type'] == 'tts_stop' and c['reason'] == 'barge_in' for c in r.controls)
    assert r.ev('user.speech_start')[0]['barge_in'] is True


def test_half_duplex_ignores_speech_while_speaking():
    async def go():
        r = Rig(half_duplex=True)
        s = r.make(engine=FakeTts(ms_per_char=200, chunk_ms=20))
        st = s.speak(1)
        st.feed('Đây là một câu trả lời dài để còn đang phát khi người dùng nói chen vào.')
        st.end()
        await asyncio.sleep(0.05)
        await r.feed(load16k(SENT))
        await asyncio.sleep(0.05)
        events_while = list(r.events)
        await st.cancel('user_stop')
        await asyncio.sleep(0.05)
        await r.silence(0.3)
        await r.feed(load16k(SENT))   # nói sau khi trợ lý im: nghe bình thường
        await r.silence(1.2)
        await asyncio.sleep(0.05)
        return r, events_while
    r, events_while = asyncio.run(go())
    assert not any(e['type'] == 'user.speech_start' for e in events_while)
    assert len(r.ev('user.utterance')) == 1


def test_pause_listening_drops_audio_and_partial_utterance():
    async def go():
        r = Rig()
        s = r.make()
        await r.silence(0.3)
        x = load16k(SENT)
        await r.feed(x[: len(x) // 2])
        s.set_listening(False)
        await r.feed(x[len(x) // 2:])
        await r.silence(1.2)
        s.set_listening(True)
        await r.silence(1.0)
        await asyncio.sleep(0.05)
        return r, s
    r, s = asyncio.run(go())
    assert r.ev('user.utterance') == [] and r.model.prompts == []
    assert s.state == 'idle'


def test_interrupt_from_page_and_speech_done_goes_idle():
    async def go():
        r = Rig()
        s = r.make(engine=FakeTts(ms_per_char=200, chunk_ms=20))
        st = s.speak(5)
        st.feed('Một câu khá dài để kịp bấm dừng.')
        st.end()
        await asyncio.sleep(0.05)
        await s.on_client({'type': 'interrupt', 'reason': 'button'})
        res = await st.done()
        await asyncio.sleep(0.02)
        return r, s, res
    r, s, res = asyncio.run(go())
    assert res.reason == 'user_stop' and s.state == 'idle'
    assert [c['state'] for c in r.controls if c['type'] == 'state'][-1] == 'idle'
