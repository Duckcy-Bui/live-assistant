"""Test VoiceSession: VAD thật trên fixture, STT giả (không GPU), TTS giả. Không gọi API thật."""
import asyncio
from types import SimpleNamespace

import numpy as np
import pytest
from conftest import load16k, to_pcm16
from server.voice.tests.wait_helpers import Signals, completed

from server.voice.config import SttConfig, TtsConfig, VadConfig, VoiceConfig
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
        cfg_kw.setdefault('end_of_turn_silence_ms', 700)   # test cũ: chốt sau 700 ms; test L-17 đặt 5000
        self.cfg = VoiceConfig(**cfg_kw)
        self.cfg.tts = TtsConfig(engine='fake', timeout_s=1.0)
        self.model = ScriptedModel(texts)
        self.events, self.controls, self.audio = [], [], []
        self.pos_ms = 0.0
        self.signals = Signals()

    async def emit(self, e):
        self.events.append(e)
        self.signals.changed.set()

    async def send_control(self, m):
        self.controls.append(m)
        self.signals.changed.set()

    async def send_audio(self, a):
        self.audio.append(a)
        self.signals.changed.set()

    def make(self, engine=None):
        self.s = VoiceSession(self.cfg, self.emit, self.send_audio, self.send_control,
                              stt=Stt(SttConfig(), model=self.model), engine=engine or FakeTts(ms_per_char=30))
        return self.s

    async def feed(self, x: np.ndarray, realtime=False):
        pcm = to_pcm16(x)
        for i in range(0, len(pcm), 640):
            self.pos_ms += 20
            # như trang thật (L-30): t_ms = Date.now() lúc nhận gói từ worklet = CUỐI gói
            await self.s.feed_mic(pcm[i:i + 640], T0 + self.pos_ms)
            await asyncio.sleep(0.02 if realtime else 0)

    async def silence(self, sec, realtime=False):
        await self.feed(np.zeros(int(sec * 16000), np.float32), realtime)

    async def wait_event(self, kind, count=1):
        await self.signals.until(lambda: len(self.ev(kind)) >= count)

    async def wait_state(self, state):
        await self.signals.until(lambda: self.s.state == state and
                                 any(c.get('state') == state for c in self.controls))

    async def drain(self):
        # Chỉ dùng khi không có stream đang phát/reload vô hạn: chờ các task phiên
        # đã spawn (STT/partial/state), không đoán thời gian thread hoàn tất.
        async def done():
            seen = set()
            while pending := [t for t in self.s._tasks if t not in seen]:
                seen.update(pending)
                results = await asyncio.gather(*pending, return_exceptions=True)
                for result in results:
                    if isinstance(result, BaseException) and not isinstance(result, asyncio.CancelledError):
                        raise result
        await completed(done())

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
        await r.drain()
        return r, x
    r, x = asyncio.run(go())
    u = r.ev('user.utterance')
    assert len(u) == 1 and u[0]['text'] == 'Câu thứ nhất.'
    assert len(r.model.prompts) == 1, 'STT sớm được dùng lại, không chạy Whisper lần hai'
    assert u[0]['from_partial_revision'] is None   # chốt ở 700 ms, trước speech_settle: chưa có bản soạn nào
    assert u[0]['commit_by'] == 'silence'
    t_start, t_end = true_bounds(x)
    true_end_ms = T0 + 500 + t_end
    assert abs(u[0]['speech_end_ms'] - true_end_ms) <= 150, 'speech_end_ms = khung có giọng cuối (L-01)'
    assert 650 <= u[0]['turn_final_ms'] - u[0]['speech_end_ms'] <= 750
    assert abs(u[0]['speech_start_ms'] - (T0 + 500 + t_start)) <= 150
    assert [c['state'] for c in r.controls if c['type'] == 'state'] == ['user_speaking', 'thinking']
    assert r.ev('user.utterance_partial') == []
    assert len(r.ev('user.transcript_preview')) == 1


def test_resume_after_pause_reruns_stt_and_emits_resume():
    async def go():
        r = Rig(texts=['phần đầu', 'Bạn commit rồi push lên branch feature, sau đó tạo pull request.'],
                end_of_turn_silence_ms=5000, vad=VadConfig(settle_ms=500))   # settle 500 để chỗ ngừng 0,6 s cũng mở bản soạn
        r.make()
        await r.silence(0.5)
        await r.feed(load16k(COMMA))
        await r.silence(5.2)
        await r.drain()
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
        await r.drain()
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
        await r.drain()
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
        await r.wait_state('speaking')
        assert s.state == 'speaking'
        await r.feed(load16k(SENT))
        await completed(st.done())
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
        await r.wait_state('speaking')
        await r.feed(load16k(SENT))
        await asyncio.sleep(0)
        events_while = list(r.events)
        await st.cancel('user_stop')
        await r.wait_state('idle')  # _after_speech đặt echo_until trước tín hiệu idle
        await asyncio.sleep(max(0, s.echo_until - asyncio.get_running_loop().time()))  # đúng hạn echo, không đợi task
        await r.silence(0.3)
        await r.feed(load16k(SENT))   # nói sau khi trợ lý im: nghe bình thường
        await r.silence(1.2)
        await r.drain()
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
        await r.drain()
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
        await r.wait_state('speaking')
        await s.on_client({'type': 'interrupt', 'reason': 'button'})
        res = await st.done()
        await r.wait_state('idle')
        return r, s, res
    r, s, res = asyncio.run(go())
    assert res.reason == 'user_stop' and s.state == 'idle'
    assert [c['state'] for c in r.controls if c['type'] == 'state'][-1] == 'idle'


# ---------- L-17 / L-22 ----------

def test_l17_five_second_window_pending_and_same_turn():
    async def go():
        r = Rig(texts=['phần đầu', 'cả câu'], end_of_turn_silence_ms=5000)
        r.make()
        await r.silence(0.3)
        x = load16k(SENT)
        await r.feed(x)
        await r.silence(2.0)           # ngừng 2 s < 5 s: vẫn cùng lượt
        await r.feed(x)
        await r.silence(5.2)
        await r.drain()
        return r
    r = asyncio.run(go())
    starts, u = r.ev('user.speech_start'), r.ev('user.utterance')
    assert len(starts) == 1 and len(u) == 1 and u[0]['commit_by'] == 'silence'
    pend = r.ev('user.turn_pending')
    assert len(pend) == 2 and pend[0]['remaining_ms'] == 4550 and pend[0]['turn'] == starts[0]['turn']
    assert len(r.ev('user.speech_resume')) == 1
    assert 4900 <= u[0]['turn_final_ms'] - u[0]['speech_end_ms'] <= 5100
    # bản soạn ở lần ngừng 2 s (chữ 'phần đầu') khác câu chốt ('cả câu') -> không promote
    assert [p['text'] for p in r.ev('user.utterance_partial')] == ['phần đầu', 'cả câu']
    assert u[0]['from_partial_revision'] == 2


def test_l17_commit_by_key():
    async def go():
        r = Rig(end_of_turn_silence_ms=5000)
        s = r.make()
        await r.silence(0.3)
        x = load16k(SENT)
        await r.feed(x)
        await r.silence(1.0)
        await s.on_client({'type': 'turn_commit', 'by': 'key'})
        await r.drain()
        return r, x
    r, x = asyncio.run(go())
    u = r.ev('user.utterance')
    assert len(u) == 1 and u[0]['commit_by'] == 'key'
    _, t_end = true_bounds(x)          # file mẫu có ~0,45 s im lặng ở đuôi
    assert abs(u[0]['speech_end_ms'] - (T0 + 300 + t_end)) <= 150
    assert abs(u[0]['turn_final_ms'] - (T0 + 300 + len(x) / 16 + 1000)) <= 64


@pytest.mark.parametrize('heard,want_text,commit', [
    ('Mở file README. Xong.', 'Mở file README.', True),
    ('Chạy npm install, hết rồi.', 'Chạy npm install', True),
    ('Hãy đọc hết.', None, False),            # "hết" là một phần của câu, không phải lệnh gửi ngay
    ('Làm xong chưa?', None, False),
])
def test_l17_commit_word(heard, want_text, commit):
    async def go():
        r = Rig(texts=[heard], end_of_turn_silence_ms=5000)
        r.make()
        await r.silence(0.3)
        await r.feed(load16k(SENT))
        await r.silence(1.0)
        await r.drain()
        return r
    r = asyncio.run(go())
    u = r.ev('user.utterance')
    if commit:
        assert len(u) == 1 and u[0]['commit_by'] == 'voice_word' and u[0]['text'] == want_text
    else:
        assert u == [], 'chưa đủ 5 s im lặng, chưa chốt'


def test_l22_partial_only_when_text_changes_and_capped():
    async def go():
        r = Rig(texts=['một', 'một.', 'hai', 'ba', 'bốn', 'năm', 'sáu'], end_of_turn_silence_ms=5000,
                max_partials_per_turn=3)
        r.make()
        await r.silence(0.3)
        x = load16k(SENT)
        for _ in range(7):
            await r.feed(x)
            await r.silence(1.0)       # mỗi lần ngừng 1 s: có STT tạm và speech_settle
            await r.drain()
        return r
    r = asyncio.run(go())
    assert len(r.ev('user.transcript_preview')) == 7
    # 'một.' trùng 'một' sau chuẩn hoá -> bỏ; tối đa 3 bản mỗi lượt
    assert [p['text'] for p in r.ev('user.utterance_partial')] == ['một', 'hai', 'ba']


def test_prefetch_buffers_until_promote_and_resume_drops_it():
    async def go():
        r = Rig(end_of_turn_silence_ms=5000)
        s = r.make(engine=FakeTts(ms_per_char=20))
        await r.silence(0.3)
        await r.feed(load16k(SENT))
        await r.silence(1.0)
        st = s.speak(s.utt_turn, prefetch=True)
        st.feed('Câu đầu soạn sẵn. Câu hai.')
        st.end()
        await completed(st.segs[0].task)
        before = (list(r.audio), [c for c in r.controls if c['type'] != 'state'])
        await r.feed(load16k(SENT))     # nói tiếp -> bỏ bản soạn
        await completed(st.done())
        res = await st.done()
        return r, before, res, st
    r, (audio, controls), res, st = asyncio.run(go())
    assert audio == [] and controls == [], 'chưa promote thì không gửi gì xuống trang'
    assert not res.completed and res.spoken_text == '' and not st.promoted
    assert not any(c['type'] == 'tts_stop' for c in r.controls)


def test_prefetch_promote_plays_in_order():
    async def go():
        r = Rig(end_of_turn_silence_ms=5000)
        s = r.make(engine=FakeTts(ms_per_char=20))
        st = s.speak(9, prefetch=True)
        st.feed('Câu một. Câu hai. Câu ba.')
        st.end()
        await completed(st.segs[0].task)
        n_before = len(r.audio)
        synth_before = len(s.engine.calls)
        await st.promote()
        res = await st.done()
        return r, n_before, synth_before, res, s
    r, n_before, synth_before, res, s = asyncio.run(go())
    assert n_before == 0 and synth_before == 1, 'chỉ soạn sẵn prefetch_segments=1 câu'
    assert [c['seg'] for c in r.controls if c['type'] == 'tts_start'] == [0, 1, 2]
    assert res.timing['promote_ms'] and len(s.engine.calls) == 3


def test_finish_control_returns_to_idle_without_speech():
    async def go():
        r = Rig()
        s = r.make()
        await r.silence(0.3)
        await r.feed(load16k(SENT))
        await r.silence(1.2)
        await r.drain()
        u = r.ev('user.utterance')[0]
        assert s.state == 'thinking'
        assert s.finish_control(u['turn'] + 1) is False      # lượt khác: không đổi
        ok = s.finish_control(u['turn'])
        await r.drain()
        return r, s, ok
    r, s, ok = asyncio.run(go())
    assert ok and s.state == 'idle' and r.audio == [] and s.stream is None
    assert [c['state'] for c in r.controls if c['type'] == 'state'][-1] == 'idle'


def test_speech_start_reports_prev_state_and_was_speaking():
    from server.voice.tts import FakeTts

    async def go():
        r = Rig(half_duplex=False)
        s = r.make(engine=FakeTts(ms_per_char=200, chunk_ms=20))
        st = s.speak(1)
        st.feed('Một câu trả lời dài để còn đang phát khi người dùng nói chen.')
        st.end()
        await r.wait_state('speaking')
        await r.feed(load16k(SENT))
        await completed(st.done())
        await st.done()
        return r
    r = asyncio.run(go())
    ev = r.ev('user.speech_start')[0]
    assert ev['prev_state'] == 'speaking' and ev['was_speaking'] is True and ev['barge_in'] is True


def test_l30_t_ms_is_end_of_packet():
    """Gói đầu tiên mang t_ms = T0 + 20 (cuối gói). Mẫu 0 của luồng phải quy về T0, không phải T0 + 20."""
    async def go():
        r = Rig()
        s = r.make()
        await r.feed(np.zeros(320 * 5, np.float32))   # 5 gói 20 ms
        return s
    s = asyncio.run(go())
    assert s._t_ms_at(0) == T0
    assert s._t_ms_at(320 * 2 + 160) == T0 + 50
    assert s.last_end_ms == T0 + 100


def test_l30_without_t_ms_uses_receive_time_as_end():
    import time as _t

    async def go():
        r = Rig()
        s = r.make()
        before = _t.time() * 1000
        await s.feed_mic(b'\x00\x00' * 320)
        after = _t.time() * 1000
        return s, before, after
    s, before, after = asyncio.run(go())
    assert before - 20 <= s._t_ms_at(0) <= after - 20 + 1
    assert before <= s.last_end_ms <= after + 1
