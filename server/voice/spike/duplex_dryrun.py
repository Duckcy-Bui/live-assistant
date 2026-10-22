"""T5.27: chạy thử bài đo nói chen GĐ3 (M1, M2/M3, M4) KHÔNG cần người, KHÔNG GPU, KHÔNG API.

Dựng VoiceSession thật (VAD Silero ONNX trên CPU, full-duplex, có vad_trace_path) với:
- TTS `fixture` phát bộ VieNeu Ngọc Huyền `tests/fixtures/tts/g2-vieneu` (chuỗi L-37);
- "trang + loa + micro" giả: phát audio TTS theo thời gian thực, gửi tts_state start/end/stopped như trang thật,
  đưa tiếng vọng (đổi 24→16 kHz, trễ --echo-delay-ms, nhỏ đi --echo-db) trộn vào micro;
- "người nói chen" giả (M2): ở mỗi cue, trộn giọng mẫu coral của đúng câu cue (tests/fixtures/tts/g2/<mã>.mp3),
  ghi file cue như cue_prompter;
- "video tab khác" giả (M4): trợ lý im, micro nghe các file coral nối nhau;
- STT theo kịch bản: trả câu chuẩn của cue gần nhất (đủ để chạy đường chấm M3; không đo được WER thật).
Kết quả là trace + cue đúng định dạng buổi đo thật, rồi chấm bằng duplex_score. Số ở đây chỉ để kiểm đường ống,
KHÔNG phải số đo AEC.

  CUDA_VISIBLE_DEVICES= .venv/bin/python -m server.voice.spike.duplex_dryrun --out data/traces/dryrun-l37
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from server.voice.config import MAIN_ROOT, REPO_ROOT, SttConfig, TtsConfig, VoiceConfig
from server.voice.session import VoiceSession
from server.voice.stt import Stt
from server.voice.wer import load_tsv

RATE = 16000
CHUNK = 512                     # 32 ms, đúng khối VAD
VIENEU_DIR = 'tests/fixtures/tts/g2-vieneu'
CORAL_DIR = REPO_ROOT / 'tests/fixtures/tts/g2'


def decode16(path: Path) -> np.ndarray:
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 's16le', '-ac', '1', '-ar', str(RATE), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, '<i2').astype(np.float32) / 32768


def to16k(pcm24: bytes) -> np.ndarray:
    x = np.frombuffer(pcm24, '<i2').astype(np.float32) / 32768
    n = len(x) * 2 // 3
    return np.interp(np.arange(n) * 1.5, np.arange(len(x)), x).astype(np.float32) if n else np.zeros(0, np.float32)


class ScriptStt:
    """Giả WhisperModel: trả câu chuẩn của cue gần nhất (hoặc câu trống nếu chưa có cue)."""

    def __init__(self):
        self.text = ''

    def transcribe(self, audio, **kw):
        seg = SimpleNamespace(text=self.text or 'ừ', start=0.0, end=len(audio) / RATE, avg_logprob=-0.2,
                              no_speech_prob=0.0, compression_ratio=1.0)
        return iter([seg]), None


class FakePage:
    """Trang + loa giả: hàng đợi phát theo thời gian thực, báo tts_state như web/player.js."""

    def __init__(self, echo_gain: float, delay_ms: float):
        self.echo_gain = echo_gain
        self.delay = np.zeros(int(RATE * delay_ms / 1000), np.float32)
        self.queue: list[list] = []      # [turn, seg, np.ndarray, đã_phát, đã_báo_start]
        self.ended: set = set()          # (turn, seg) đã nhận tts_end
        self.stopped_turns: set = set()
        self.session: VoiceSession | None = None
        self.notes: list[dict] = []

    async def send_audio(self, a) -> None:
        if a.turn in self.stopped_turns:
            return
        x = to16k(a.pcm)
        for q in self.queue:
            if q[0] == a.turn and q[1] == a.seg:
                q[2] = np.concatenate([q[2], x])
                return
        self.queue.append([a.turn, a.seg, x, 0, False])

    async def send_control(self, m: dict) -> None:
        if m['type'] == 'tts_end':
            self.ended.add((m['turn'], m['seg']))
        elif m['type'] == 'tts_stop':
            self.stopped_turns.add(m['turn'])
            cur = next((q for q in self.queue if q[0] == m['turn'] and q[4]), None)
            self.queue = [q for q in self.queue if q[0] != m['turn']]
            if cur is not None:
                await self._state(cur, 'stopped')

    async def _state(self, q, state: str) -> None:
        await self.session.on_client({'type': 'tts_state', 'turn': q[0], 'seg': q[1], 'state': state,
                                      'played_ms': q[3] * 1000 // RATE, 't_ms': time.time() * 1000})

    async def pull(self, n: int) -> np.ndarray:
        """n mẫu tiếng loa vừa phát (trước khi qua micro)."""
        out = np.zeros(n, np.float32)
        k = 0
        while k < n and self.queue:
            q = self.queue[0]
            if not q[4]:
                q[4] = True
                await self._state(q, 'start')
            take = min(n - k, len(q[2]) - q[3])
            out[k:k + take] = q[2][q[3]:q[3] + take]
            q[3] += take
            k += take
            if q[3] >= len(q[2]):
                if (q[0], q[1]) in self.ended:
                    self.queue.pop(0)
                    await self._state(q, 'end')
                else:
                    break                # chờ thêm audio của câu này (hụt tiếng)
        return out

    def echo(self, played: np.ndarray) -> np.ndarray:
        buf = np.concatenate([self.delay, played * self.echo_gain])
        self.delay = buf[len(played):]
        return buf[:len(played)]


async def run_phase(name: str, out: Path, *, seconds: float, echo_db: float, speak: bool, cues: int = 0,
                    media_db: float | None = None, echo_delay_ms: float = 40.0, user_db: float = 0.0,
                    noise_dbfs: float = -60.0, log_text: bool = False, seed: int = 0) -> dict:
    rnd = random.Random(seed)
    noise = np.random.default_rng(seed)
    noise_amp = 10 ** (noise_dbfs / 20)
    trace = out / f'{name}.jsonl'
    cue_file = out / f'{name}-cues.txt'
    for p in (trace, cue_file):
        p.unlink(missing_ok=True)
    cfg = VoiceConfig(half_duplex=False, vad_trace_path=str(trace), log_text=log_text, end_of_turn_silence_ms=700)
    cfg.tts = TtsConfig(engine='fixture', timeout_s=5.0, fixture_dir=VIENEU_DIR)
    page = FakePage(10 ** (echo_db / 20), echo_delay_ms)
    stt_model = ScriptStt()
    events = []

    async def emit(e):
        events.append(e)
    sess = VoiceSession(cfg, emit, page.send_audio, page.send_control, stt=Stt(SttConfig(), model=stt_model))
    page.session = sess
    items = load_tsv(MAIN_ROOT / 'docs/spec/g2-wer-script.tsv')
    user = np.zeros(0, np.float32)
    media = np.zeros(0, np.float32)
    media_files = sorted(CORAL_DIR.glob('W*.mp3'))
    cue_at, t = [], 3.0 + rnd.uniform(0, 2)       # cue cách nhau ≥8 s: câu mẫu dài ~4–5 s, không đè nhau
    while len(cue_at) < cues and t < seconds - 6.0:
        cue_at.append(t)
        t += 8.0 + rnd.uniform(0, 3)
    turn, stream, gap_until = 1000, None, 0.0
    t0 = time.monotonic()
    k = n_chunks = 0
    try:
        while (now := time.monotonic() - t0) < seconds:
            if speak and (stream is None or stream._result.done()) and now >= gap_until:
                if stream is not None:
                    gap_until = now + 0.3            # nghỉ ngắn giữa hai lượt đọc
                    stream = None
                else:
                    turn += 1
                    stream = sess.speak(turn)
                    stream.feed('Câu một của trợ lý. Câu hai của trợ lý. Câu ba của trợ lý.')
                    stream.end()
            if cue_at and now >= cue_at[0]:
                cue_at.pop(0)
                it = items[k % len(items)]
                k += 1
                with open(cue_file, 'a', encoding='utf-8') as f:
                    f.write(f'{time.time() * 1000:.1f}\t{it.id}\n')
                stt_model.text = it.reference
                lead = np.zeros(int(RATE * 0.4), np.float32)      # người phản ứng ~0,4 s
                user = np.concatenate([lead, decode16(CORAL_DIR / f'{it.id}.mp3') * 10 ** (user_db / 20)])
            if media_db is not None and len(media) < CHUNK:
                media = np.concatenate([media, decode16(media_files[rnd.randrange(len(media_files))])
                                        * 10 ** (media_db / 20)])
            mic = page.echo(await page.pull(CHUNK)) + noise.normal(0, noise_amp, CHUNK).astype(np.float32)
            if len(user):
                take = user[:CHUNK]
                mic[:len(take)] += take
                user = user[CHUNK:]
            if media_db is not None:
                mic += media[:CHUNK]
                media = media[CHUNK:]
            pcm = (np.clip(mic, -1, 1) * 32767).astype('<i2').tobytes()
            await sess.feed_mic(pcm, time.time() * 1000)
            n_chunks += 1                            # giữ nhịp thời gian thực: khối thứ n gửi lúc n × 32 ms
            await asyncio.sleep(max(0.0, t0 + n_chunks * CHUNK / RATE - time.monotonic()))
    finally:
        await sess.close()
    starts = [e for e in events if e.get('type') == 'user.speech_start']
    return {'phase': name, 'trace': str(trace), 'cues': str(cue_file) if cues else None,
            'speech_starts': len(starts), 'barge_ins': sum(1 for e in starts if e.get('barge_in')),
            'utterances': sum(1 for e in events if e.get('type') == 'user.utterance')}


async def main_async(a) -> dict:
    a.out.mkdir(parents=True, exist_ok=True)
    res = {}
    kw = dict(echo_db=a.echo_db, echo_delay_ms=a.echo_delay_ms, noise_dbfs=a.noise_dbfs)
    res['m1'] = await run_phase('m1', a.out, seconds=a.m1_s, speak=True, **kw)
    print(json.dumps(res['m1'], ensure_ascii=False), flush=True)
    res['m2'] = await run_phase('m2', a.out, seconds=a.m2_s, speak=True, cues=a.cues, log_text=True, seed=1, **kw)
    print(json.dumps(res['m2'], ensure_ascii=False), flush=True)
    res['m4'] = await run_phase('m4', a.out, seconds=a.m4_s, speak=False, media_db=a.media_db, seed=2, **kw)
    print(json.dumps(res['m4'], ensure_ascii=False), flush=True)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Chạy thử M1/M2/M4 với nguồn giả (0đ, không GPU)')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--echo-db', type=float, default=-60.0,
                    help='mức tiếng vọng lọt vào micro (dB so với loa). -60: coi như AEC tốt; -30: gần điều kiện B')
    ap.add_argument('--noise-dbfs', type=float, default=-60.0, help='nhiễu nền phòng')
    ap.add_argument('--echo-delay-ms', type=float, default=40.0)
    ap.add_argument('--media-db', type=float, default=-12.0, help='M4: mức tiếng video tab khác')
    ap.add_argument('--m1-s', type=float, default=40.0)
    ap.add_argument('--m2-s', type=float, default=50.0)
    ap.add_argument('--m4-s', type=float, default=20.0)
    ap.add_argument('--cues', type=int, default=4)
    a = ap.parse_args(argv)
    res = asyncio.run(main_async(a))
    (a.out / 'dryrun.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
