"""GĐ3 full-duplex: trace xác suất VAD, phát lại, quét ngưỡng. Không gọi API, không cần GPU."""
import asyncio
import json

import numpy as np
from conftest import load16k, to_pcm16

from server.voice.config import VadConfig
from server.voice.spike.duplex_sweep import evaluate, load_trace, sweep
from server.voice.vad import CHUNK_MS, StreamingVad
from test_session import SENT, T0, Rig


def test_replay_matches_live_vad():
    x = np.concatenate([np.zeros(8000, np.float32), load16k(SENT), np.zeros(16000, np.float32)])
    probs = []
    live = StreamingVad(VadConfig(), on_prob=lambda p, sp: probs.append(p))
    ev_live = [(e.kind, e.t_audio_ms) for e in live.push(to_pcm16(x))]
    rep = StreamingVad(VadConfig(), model=False)
    ev_rep = [(e.kind, e.t_audio_ms) for e in (rep.replay(p) for p in probs) if e]
    assert ev_live and ev_live == ev_rep


def test_threshold_while_speaking_only_applies_when_speaking():
    probs = [0.0] * 10 + [0.65] * 30 + [0.0] * 40
    def starts(speaking, th):
        v = StreamingVad(VadConfig(threshold_while_speaking=th), model=False)
        v.set_speaking(speaking)
        return [e for e in (v.replay(p) for p in probs) if e and e.kind == 'speech_start']
    assert starts(False, 0.8) and not starts(True, 0.8) and starts(True, None)


def test_session_trace_has_numbers_only(tmp_path):
    path = tmp_path / 'vad.jsonl'

    async def go():
        r = Rig(texts=['Bí mật không được ghi.'], vad_trace_path=str(path))
        s = r.make()
        await r.silence(0.3)
        await r.feed(load16k(SENT))
        await r.silence(1.0)
        await s.on_client({'type': 'tts_state', 'turn': 1, 'seg': 0, 'state': 'start'})
        await asyncio.sleep(0.05)
        await s.close()
    asyncio.run(go())
    text = path.read_text(encoding='utf-8')
    assert 'Bí mật' not in text
    rows = [json.loads(l) for l in text.splitlines()]
    probs = [r for r in rows if 'p' in r]
    assert len(probs) > 50 and set(probs[0]) == {'t_ms', 'p', 'state', 'turn'}
    assert probs[0]['t_ms'] >= T0
    marks = [r['mark'] for r in rows if 'mark' in r]
    assert 'speech_start' in marks and 'tts' in marks


def synth_trace():
    """1 phút trợ lý nói: có 3 đợt tiếng vọng p=0.6 dài 320 ms, và 2 lần nói chen thật p=0.95 dài 1 s (có cue)."""
    rows, cues = [], []
    t = T0
    n = 60000 // CHUNK_MS
    echo_at = {300, 900, 1500}
    barge_at = {600, 1200}
    k = 0
    while k < n:
        if k in echo_at:
            for _ in range(10):
                rows.append({'t_ms': t, 'p': 0.6, 'state': 'speaking', 'turn': 1}); t += CHUNK_MS; k += 1
        elif k in barge_at:
            cues.append(t)
            for _ in range(31):
                rows.append({'t_ms': t, 'p': 0.95, 'state': 'speaking', 'turn': 1}); t += CHUNK_MS; k += 1
        else:
            rows.append({'t_ms': t, 'p': 0.02, 'state': 'speaking', 'turn': 1}); t += CHUNK_MS; k += 1
    return rows, cues


def test_sweep_separates_echo_from_barge_in(tmp_path):
    rows, cues = synth_trace()
    p = tmp_path / 't.jsonl'
    p.write_text('\n'.join(json.dumps(r) for r in rows))
    rows = load_trace(p)
    loose = evaluate(rows, cues, VadConfig(threshold_while_speaking=0.5, min_speech_ms_while_speaking=200,
                                           end_silence_ms=700))
    strict = evaluate(rows, cues, VadConfig(threshold_while_speaking=0.7, min_speech_ms_while_speaking=300,
                                            end_silence_ms=700))
    assert loose['false_starts'] == 3 and loose['detected'] == 2
    assert strict['false_starts'] == 0 and strict['detected'] == 2
    assert 250 <= strict['latency_ms_p50'] <= 350
    grid = sweep(rows, cues)
    assert len(grid) == 20 and all('false_per_min' in g for g in grid)


def test_fixture_engine_plays_sample_files_free():
    from server.voice.config import TtsConfig
    from server.voice.tts import make_engine
    e = make_engine(TtsConfig(engine='fixture'))

    async def go():
        meta = {}
        pcm = b''.join([c async for c in e.synth('chữ bị bỏ qua', meta)])
        return pcm, meta
    pcm, meta = asyncio.run(go())
    assert len(pcm) / 2 / 24000 > 2 and meta['model'] == 'W01.mp3' and e.cost_vnd('x', 1) == 0


def test_echo_tail_after_playback_half_and_full_duplex():
    """Ngay sau khi trợ lý nói xong vẫn còn đuôi vọng: half-duplex bỏ qua VAD, full-duplex dùng ngưỡng khi-đang-nói."""
    from server.voice.tts import FakeTts

    async def go(half):
        r = Rig(half_duplex=half, echo_tail_ms=400)
        s = r.make(engine=FakeTts(ms_per_char=5))
        st = s.speak(1)
        st.feed('Xong.')
        st.end()
        await asyncio.sleep(0.02)
        await s.on_client({'type': 'tts_state', 'turn': 1, 'seg': 0, 'state': 'end', 'played_ms': 10})
        await st.done()
        await asyncio.sleep(0.01)
        await r.silence(0.1)
        in_tail = (s.vad_stale, s.vad.speaking)
        await asyncio.sleep(0.45)
        await r.silence(0.1)
        after = (s.vad_stale, s.vad.speaking)
        return in_tail, after
    half_tail, half_after = asyncio.run(go(True))
    assert half_tail[0] is True and half_after[0] is False      # half: bỏ VAD trong đuôi, dùng lại sau đó
    full_tail, full_after = asyncio.run(go(False))
    assert full_tail == (False, True)                            # full: vẫn nghe, nhưng với ngưỡng khi-đang-nói
    assert full_after == (False, False)                          # hết đuôi: về ngưỡng thường


def test_set_half_duplex_at_runtime():
    r = Rig(half_duplex=True)
    s = r.make()
    s.set_half_duplex(False)
    assert s.half_duplex is False
