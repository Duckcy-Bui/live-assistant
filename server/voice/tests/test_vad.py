import numpy as np
import pytest
from conftest import load16k, to_pcm16

from server.voice.config import VadConfig
from server.voice.vad import SR, StreamingVad

FILES = ['gemini-2.5-flash-preview-tts__Kore__s1.mp3', 'gpt-4o-mini-tts__coral__s3.mp3',
         'tts-1-hd__nova__s0.mp3', 'gemini-2.5-flash-preview-tts__Kore__s4.mp3']
GAPS = [1.5, 1.2, 2.0, 1.0, 2.5]


def bounds(x):
    f = x[: len(x) // 160 * 160].reshape(-1, 160)
    on = np.where(20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-9) > -40)[0]
    return on[0] * 160, (on[-1] + 1) * 160


@pytest.fixture(scope='module')
def stream():
    parts, truth, pos = [], [], 0
    for i, f in enumerate(FILES):
        sil = np.zeros(int(GAPS[i] * SR), np.float32)
        parts.append(sil); pos += len(sil)
        x = load16k(f); b0, b1 = bounds(x)
        truth.append(((pos + b0) * 1000 / SR, (pos + b1) * 1000 / SR))
        parts.append(x); pos += len(x)
    parts.append(np.zeros(int(GAPS[-1] * SR), np.float32))
    return np.concatenate(parts), truth


def run(x, cfg=None, packet_bytes=640, speaking=False):
    v = StreamingVad(cfg or VadConfig())
    v.set_speaking(speaking)
    pcm = to_pcm16(x)
    evs = []
    for i in range(0, len(pcm), packet_bytes):
        evs += v.push(pcm[i:i + packet_bytes])
    return evs


def test_four_utterances_with_700ms(stream):
    x, truth = stream
    evs = run(x)
    starts = [e for e in evs if e.kind == 'speech_start']
    ends = [e for e in evs if e.kind == 'speech_end']
    assert len(starts) == len(ends) == 4
    for (t0, t1), s, e in zip(truth, starts, ends):
        assert 150 <= s.t_audio_ms - t0 <= 300, 'báo bắt đầu trễ ~0,2 s'
        assert 650 <= e.t_audio_ms - t1 <= 800, 'báo hết câu trễ ~0,7 s'
        assert not e.forced


def test_pause_resume_on_comma(stream):
    """Câu giọng coral có chỗ ngừng ~0,6 s ở dấu phẩy: phải ra speech_pause rồi speech_resume, không cắt câu."""
    x, truth = stream
    evs = run(x)
    t0, t1 = truth[1]
    inside = [e.kind for e in evs if t0 <= e.t_audio_ms <= t1 + 900]
    assert inside[:3] == ['speech_start', 'speech_pause', 'speech_resume']
    assert inside[-1] == 'speech_end'


def test_pause_and_end_carry_audio(stream):
    x, truth = stream
    evs = run(x)
    for e in evs:
        if e.kind in ('speech_pause', 'speech_end'):
            assert e.audio is not None and e.audio.dtype == np.float32
        else:
            assert e.audio is None
    ends = [e for e in evs if e.kind == 'speech_end']
    for (t0, t1), e in zip(truth, ends):
        dur_ms = len(e.audio) * 1000 / SR
        # tiếng thật + pre-roll (≤ ~0,5 s) + im lặng 700 ms ở cuối
        assert (t1 - t0) + 600 <= dur_ms <= (t1 - t0) + 1400


def test_packet_size_does_not_matter(stream):
    x, _ = stream
    a = [(e.kind, e.t_audio_ms) for e in run(x, packet_bytes=640)]
    b = [(e.kind, e.t_audio_ms) for e in run(x, packet_bytes=1001)]  # lẻ byte, cắt ngang mẫu
    assert a == b


def test_short_silence_threshold_splits_sentence(stream):
    """Ghi lại lý do chọn 700 ms: với 500 ms câu có ngừng ở dấu phẩy bị cắt làm đôi."""
    x, _ = stream
    evs = run(x, VadConfig(end_silence_ms=500, early_stt_ms=300))
    assert sum(e.kind == 'speech_end' for e in evs) == 5


def test_noise_only_gives_no_events():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 0.003, SR * 5).astype(np.float32)  # nhiễu trắng ~ -50 dBFS
    assert run(x) == []


def test_max_utterance_forces_end(stream):
    x, truth = stream
    evs = run(x, VadConfig(max_utterance_s=2.0))
    forced = [e for e in evs if e.kind == 'speech_end' and e.forced]
    assert forced, 'câu dài hơn 2 s phải bị cắt ép'
    assert all(len(e.audio) <= 2.0 * SR + 512 for e in forced)


def test_speaking_needs_longer_speech(stream):
    x, truth = stream
    normal = [e.t_audio_ms for e in run(x) if e.kind == 'speech_start']
    speaking = [e.t_audio_ms for e in run(x, speaking=True) if e.kind == 'speech_start']
    assert len(normal) == len(speaking) == 4
    assert all(b - a >= 64 for a, b in zip(normal, speaking))


def test_reset_drops_partial_utterance(stream):
    x, truth = stream
    v = StreamingVad()
    t0, _ = truth[0]
    cut = int((t0 / 1000 + 1.0) * SR)  # giữa câu đầu
    evs = v.push(to_pcm16(x[:cut]))
    assert [e.kind for e in evs] == ['speech_start']
    v.reset()
    assert v.in_speech is False and v.samples == 0 and v.utt == []


def test_no_max_utterance_when_zero(stream):
    x, truth = stream
    evs = run(x, VadConfig(max_utterance_s=0, end_silence_ms=5000))
    assert not any(e.forced for e in evs if e.kind == 'speech_end')
