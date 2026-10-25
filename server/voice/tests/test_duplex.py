"""GĐ3 full-duplex: trace xác suất VAD, phát lại, quét ngưỡng. Không gọi API, không cần GPU."""
import asyncio
import json

from pathlib import Path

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
        await r.drain()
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
        await r.wait_state('speaking')
        await s.on_client({'type': 'tts_state', 'turn': 1, 'seg': 0, 'state': 'end', 'played_ms': 10})
        await st.done()
        await r.wait_state('idle')
        await r.silence(0.1)
        in_tail = (s.vad_stale, s.vad.speaking)
        await asyncio.sleep(max(0, s.echo_until - asyncio.get_running_loop().time()))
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


# ---------- T5.27: bài đo nói chen cho chuỗi L-37 ----------

def test_trace_utterance_text_only_with_log_text(tmp_path):
    async def go(log_text):
        path = tmp_path / f'vad-{log_text}.jsonl'
        r = Rig(texts=['Câu mẫu M3.'], vad_trace_path=str(path), log_text=log_text)
        s = r.make()
        await r.silence(0.3)
        await r.feed(load16k(SENT))
        await r.silence(1.0)
        await r.drain()
        await s.close()
        return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if '"mark"' in l]
    off, on = asyncio.run(go(False)), asyncio.run(go(True))
    u_off = [m for m in off if m['mark'] == 'utterance']
    u_on = [m for m in on if m['mark'] == 'utterance']
    assert u_off and 'text' not in u_off[0] and u_off[0]['speech_start_ms'] >= T0
    assert u_on and u_on[0]['text'] == 'Câu mẫu M3.'


def test_fixture_dir_from_voice_set_reaches_every_tier():
    import dataclasses
    from server.voice.config import REPO_ROOT, VoiceConfig, load_voice_config, tts_chain
    from server.voice.tts.fixture import FixtureTts
    import tomllib
    conf = tomllib.loads((REPO_ROOT / 'config/config.toml').read_text())
    conf.setdefault('voice', {})['tts_fixture_dir'] = 'tests/fixtures/tts/g2-vieneu'   # như --voice-set
    cfg = VoiceConfig.from_toml(conf)
    assert {c.fixture_dir for c in tts_chain(cfg.tts)} == {'tests/fixtures/tts/g2-vieneu'}
    t = dataclasses.replace(cfg.tts, engine='fixture', fallback=None)                # như --tts fixture (wiring)
    eng = FixtureTts(t)
    assert len(eng.files) == 30 and eng.files[0].name == 'W01.mp3' and eng.dir.name == 'g2-vieneu'
    plain = load_voice_config(REPO_ROOT / 'config/config.toml')
    assert FixtureTts(dataclasses.replace(plain.tts, engine='fixture', fallback=None)).dir.name == 'g2'


def test_vieneu_fixture_set_integrity():
    import hashlib
    from server.voice.config import REPO_ROOT
    d = REPO_ROOT / 'tests/fixtures/tts/g2-vieneu'
    sums = dict(reversed(l.split()) for l in (d / 'SHA256SUMS').read_text().splitlines())
    assert len(sums) == 30
    for name, h in sums.items():
        assert hashlib.sha256((d / name).read_bytes()).hexdigest() == h, name


def test_load_cues_old_and_new_format(tmp_path):
    from server.voice.spike.duplex_sweep import load_cues
    p = tmp_path / 'cues.txt'
    p.write_text('1000.5\n2000.0\tW07\n')
    assert load_cues(p) == [(1000.5, None), (2000.0, 'W07')]


def test_cue_prompter_writes_id(tmp_path):
    from server.voice.spike import cue_prompter
    p = tmp_path / 'c.txt'
    cue_prompter.main(['--out', str(p), '--n', '2', '--min-s', '0', '--max-s', '0'])
    lines = [l.split('\t') for l in p.read_text().splitlines()]
    import time
    assert [x[1] for x in lines] == ['W01', 'W02'] and all(abs(float(x[0]) - time.time() * 1000) < 60000 for x in lines)


def test_duplex_score_end_to_end(tmp_path):
    """Trace tổng hợp: M1 sạch 3,2 phút; M2 2 lần nói chen bắt được, trang dừng sau 0,4 s; M3 có chữ."""
    from server.voice.spike import duplex_score
    m1 = tmp_path / 'm1.jsonl'
    n = int(3.2 * 60000 / CHUNK_MS)
    m1.write_text('\n'.join(json.dumps({'t_ms': T0 + k * CHUNK_MS, 'p': 0.02, 'state': 'speaking', 'turn': 1})
                            for k in range(n)))
    rows, cues = synth_trace()
    lines = [json.dumps(r) for r in rows]
    for i, c in enumerate(cues):
        st = c + 10 * CHUNK_MS
        lines += [json.dumps({'t_ms': st, 'mark': 'speech_start', 'barge_in': True, 'turn': i + 1}),
                  json.dumps({'t_ms': st + 100, 'mark': 'tts', 'state': 'stopped', 'turn': 1, 'seg': 0}),
                  json.dumps({'t_ms': st + 3000, 'mark': 'utterance', 'utt_id': i + 1, 'turn': i + 1,
                              'speech_start_ms': c + 200, 'rejected': None,
                              'text': ['Mở terminal và đọc giúp tôi dòng lỗi Python đang được chọn.',
                                       'Trong traceback này, tên hàm nào xuất hiện ở dòng sai?'][i]})]
    m2 = tmp_path / 'm2.jsonl'
    m2.write_text('\n'.join(lines))
    cf = tmp_path / 'cues.txt'
    cf.write_text(''.join(f'{c}\t{w}\n' for c, w in zip(cues, ('W01', 'W02'))))
    out = tmp_path / 'score'
    duplex_score.main(['--cond', 'A', '--m1', str(m1), '--m2', str(m2), '--cues', str(cf),
                       '--baseline-wer', '0.05', '--out', str(out)])
    rep = json.loads(Path(f'{out}.json').read_text())
    assert rep['m1']['enough_audio'] and rep['verdict']['m1_pass'] is True
    assert rep['m2']['stop_ms'] == [400.0, 400.0] and rep['m2']['stop_ok']
    c = rep['chosen']
    assert c['m1']['false_starts'] == 0 and c['m2']['detected'] == 2
    assert rep['verdict']['m2_pass'] is True and rep['verdict']['full_duplex_on_speaker'] is True
    assert rep['m3']['wer'] == round(2 / 24, 4) and rep['m3']['pass'] is True     # 2 lỗi / 24 từ ≤ 5% + 5 điểm
    assert Path(f'{out}.md').read_text().startswith('# Nói chen GĐ3, điều kiện A')


# ---------- T5.48 (phần voice): mốc trang thật sự im sau tts_stop ----------

def test_tts_stop_timing_recorded_on_stream_and_trace(tmp_path):
    path = tmp_path / 'vad.jsonl'

    async def go():
        r = Rig(texts=['x'], vad_trace_path=str(path))
        s = r.make()
        st = s.speak(7)
        st.feed('Một câu dài để còn đang phát.')
        st.end()
        await r.wait_state('speaking')
        msg = {'type': 'tts_stop_timing', 'turn': 7, 'seg': 0, 'reason': 'barge_in', 'rx_ms': T0 + 10.0,
               'stopped_sent_ms': T0 + 11.0, 'silent_ms': T0 + 25.5, 'audible_silent_ms': T0 + 60.0,
               'silent_method': 'onended', 'output_latency_ms': 34.5}
        await s.on_client(msg)
        await s.on_client({**msg, 'silent_ms': T0 + 999.0})                     # lần sau không ghi đè
        await s.on_client({'type': 'tts_stop_timing', 'turn': 99, 'silent_ms': 1.0})   # lượt lạ: bỏ qua
        await s.on_client({'type': 'tts_stop_timing', 'turn': 7, 'rx_ms': float('nan'), 'silent_method': 'x'})
        st2 = s.speak(8)
        await s.on_client({'type': 'tts_stop_timing', 'turn': 8, 'rx_ms': T0, 'silent_ms': None,
                           'audible_silent_ms': None, 'silent_method': 'timeout', 'playing_nodes_at_stop': 2,
                           'clock_rtt_ms': 3.5})                                # timeout: trang gửi null
        timing2 = dict(st2.timing)
        await st2.cancel('test')
        timing = dict(st.timing)
        await st.cancel('test')
        await s.close()
        return timing, timing2
    timing, timing2 = asyncio.run(go())
    assert 'client_silent_ms' not in timing2 and 'client_audible_silent_ms' not in timing2
    assert timing2['client_silent_method'] == 'timeout' and timing2['client_playing_nodes_at_stop'] == 2
    assert timing['client_output_latency_ms'] == 34.5
    assert timing['client_stop_rx_ms'] == T0 + 10.0 and timing['client_silent_ms'] == T0 + 25.5
    assert timing['client_audible_silent_ms'] == T0 + 60.0 and timing['client_silent_method'] == 'onended'
    assert timing['client_stopped_sent_ms'] == T0 + 11.0
    marks = [json.loads(l) for l in path.read_text().splitlines() if '"tts_stop_timing"' in l]
    assert len(marks) == 4 and marks[0]['silent_ms'] == T0 + 25.5 and marks[0]['method'] == 'onended'
    assert not any('text' in m for m in marks)
