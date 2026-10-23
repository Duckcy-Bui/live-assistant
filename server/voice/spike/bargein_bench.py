"""T5.42 (GĐ3): đo độ trễ nói chen trên GPU, 0đ: Whisper + VieNeu thật, brain giả, audio fixture, không API.

Dựng VoiceSession thật (full-duplex, VAD Silero, Whisper theo [voice.stt], TTS chỉ VieNeu, không tầng shop) với một
"trang" giả phát audio đúng thời gian thực và báo tts_state như web/player.js. Mỗi vòng:
  1. trợ lý đọc một câu trả lời dài (VieNeu thật);
  2. sau 0,8–2,5 s phát, trộn giọng mẫu (coral, tests/fixtures/tts/g2/Wxx.mp3) vào micro = người nói chen;
  3. ghi các mốc (giờ máy, ms): onset (mẫu đầu có tiếng của câu nói chen), speech_start (VAD báo, gồm
     min_speech_ms_while_speaking), tts_stop tới trang, worker VieNeu dừng sinh (bộ đếm cancelled tăng).
Micro không có tiếng vọng (giống dùng tai nghe) cộng nhiễu nền -60 dBFS: đo đường xử lý, không đo AEC.

  .venv/bin/python -m server.voice.spike.bargein_bench --n 24 --out data/tts-bench/t5.42-<giờ>.json
  CUDA_VISIBLE_DEVICES= .venv/bin/python -m server.voice.spike.bargein_bench --fake --n 3 --out /tmp/x.json  # thử logic, CPU
"""
from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import random
import struct
import sys
import time
from pathlib import Path

import numpy as np

from server.voice.config import REPO_ROOT, load_voice_config
from server.voice.session import VoiceSession
from server.voice.spike.duplex_dryrun import CHUNK, RATE, FakePage, decode16
from server.voice.spike.duplex_dryrun import ScriptStt
from server.voice.stt import Stt
from server.voice.tts.vieneu_local import supervisor_for

CORAL = REPO_ROOT / 'tests/fixtures/tts/g2'
ANSWER = ('Mình đang đọc một câu trả lời khá dài để bạn có thể nói chen vào giữa chừng. '
          'Câu thứ hai tiếp tục giải thích thêm vài chi tiết về lỗi trong terminal. '
          'Câu thứ ba nhắc lại bước kiểm tra môi trường Python và thư viện còn thiếu. '
          'Câu cuối cùng tóm tắt việc cần làm tiếp theo cho bạn.')


async def worker_health(path: str) -> dict:
    r, w = await asyncio.open_unix_connection(path)
    w.write(b'{"op": "health"}\n')
    await w.drain()
    head = await r.readexactly(5)
    body = await r.readexactly(struct.unpack('<I', head[1:])[0])
    w.close()
    return json.loads(body)


def other_gpu_users() -> list[str]:
    """Tiến trình của người khác cần GPU/Whisper (buổi đo WER của chủ dự án, máy chủ app). Thấy thì phải nhường."""
    import subprocess
    r = subprocess.run(['pgrep', '-af', 'wer_session|bin/live-assistant|server[.]app'], capture_output=True, text=True)
    me = str(os.getpid())
    # `server.app --fake` (smoke của la-frontend/la-qa, CUDA_VISIBLE_DEVICES=) không dùng GPU: không cần nhường
    return [ln for ln in r.stdout.splitlines() if ln.split()[0] != me and 'pgrep' not in ln
            and not ('server.app' in ln and ' --fake' in ln and 'wer_session' not in ln)]


def now_ms() -> float:
    return time.time() * 1000


def onset_offset_s(x: np.ndarray, thr: float = 0.02) -> float:
    idx = np.flatnonzero(np.abs(x) > thr)
    return float(idx[0]) / RATE if len(idx) else 0.0


class TimedPage(FakePage):
    def __init__(self):
        super().__init__(echo_gain=0.0, delay_ms=0.0)
        self.stop_at: dict[int, float] = {}
        self.play_started: dict[int, float] = {}

    async def send_control(self, m: dict) -> None:
        if m['type'] == 'tts_stop':
            rx = now_ms()
            self.stop_at.setdefault(m['turn'], rx)
            await super().send_control(m)
            # T5.48: trang giả im ngay (không có bộ đệm loa); trang thật gửi mốc onended + outputLatency
            t = now_ms()
            await self.session.on_client({'type': 'tts_stop_timing', 'turn': m['turn'], 'seg': None,
                                          'reason': m.get('reason'), 'rx_ms': rx, 'stopped_sent_ms': t,
                                          'silent_ms': t, 'audible_silent_ms': t, 'silent_method': 'onended'})
            return
        await super().send_control(m)

    async def _state(self, q, state: str) -> None:
        if state == 'start':
            self.play_started.setdefault(q[0], now_ms())
        await super()._state(q, state)


def pct(xs, q):
    xs = sorted(x for x in xs if x is not None)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


async def run(n: int, out: Path, seed: int, fake: bool = False, max_minutes: float = 9.0) -> dict:
    rnd = random.Random(seed)
    vcfg = load_voice_config(REPO_ROOT / 'config/config.toml')
    vcfg.half_duplex = False
    vcfg.end_of_turn_silence_ms = 1500           # chỉ để vòng sau đến nhanh; không ảnh hưởng mốc dừng
    vcfg.tts = dataclasses.replace(vcfg.tts, fallback=None)   # chỉ VieNeu: không tầng shop, 0đ
    if fake:                                     # thử logic không GPU: worker --fake (RTF 0,6) + Whisper giả
        os.environ.setdefault('LA_FAKE_RTF', '0.6')
        vcfg.tts = dataclasses.replace(vcfg.tts, worker_python=sys.executable, worker_args=('--fake',),
                                       worker_device='cpu', worker_socket=os.path.join(
                                           os.environ.get('XDG_RUNTIME_DIR') or '/tmp', f'la-bb-{os.getpid()}.sock'))
    sup = supervisor_for(vcfg.tts)
    sup.start()
    if not sup.wait_ready(180):
        raise SystemExit(f'worker VieNeu không sẵn sàng: {sup.health()}')
    page = TimedPage()
    events: list[tuple[float, dict]] = []

    async def emit(e):
        events.append((now_ms(), e))
    stt = Stt(vcfg.stt, model=ScriptStt()) if fake else Stt(vcfg.stt)
    sess = VoiceSession(vcfg, emit, page.send_audio, page.send_control, stt=stt)
    page.session = sess
    noise = np.random.default_rng(seed)
    user = np.zeros(0, np.float32)
    inject: dict = {}
    files = sorted(CORAL.glob('W*.mp3'))
    stop_feed = asyncio.Event()

    async def feeder():
        nonlocal user
        t0, k = time.monotonic(), 0
        while not stop_feed.is_set():
            mic = await page.pull(CHUNK) * 0.0 + noise.normal(0, 10 ** (-60 / 20), CHUNK).astype(np.float32)
            if len(user):
                if 'first_chunk_ms' not in inject:
                    inject['first_chunk_ms'] = now_ms()
                take = user[:CHUNK]
                mic[:len(take)] += take
                user = user[CHUNK:]
            await sess.feed_mic((np.clip(mic, -1, 1) * 32767).astype('<i2').tobytes(), now_ms())
            k += 1
            await asyncio.sleep(max(0.0, t0 + k * CHUNK / RATE - time.monotonic()))
    feed_task = asyncio.create_task(feeder())
    rows = []
    stopped = None
    t_start = time.monotonic()
    try:
        await asyncio.sleep(1.0)
        for i in range(n):
            others = other_gpu_users()
            if others:                               # T5.42: nhường GPU ngay cho buổi của chủ dự án
                stopped = f'nhường GPU: {len(others)} tiến trình wer_session/live-assistant'
                print(stopped, flush=True)
                break
            if time.monotonic() - t_start > max_minutes * 60:
                stopped = f'hết thời gian {max_minutes} phút'
                print(stopped, flush=True)
                break
            turn = 1000 + i
            before = (await worker_health(sup.socket))['cancelled']
            st = sess.speak(turn)
            st.feed(ANSWER)
            st.end()
            for _ in range(400):                     # chờ trang bắt đầu phát
                if turn in page.play_started:
                    break
                await asyncio.sleep(0.02)
            await asyncio.sleep(rnd.uniform(0.8, 2.5))
            speech = decode16(files[i % len(files)])
            inject.clear()
            mark = len(events)
            user = speech
            while 'first_chunk_ms' not in inject:
                await asyncio.sleep(0.005)
            onset = inject['first_chunk_ms'] + onset_offset_s(speech) * 1000
            worker_stop = None
            t_wait = time.monotonic()
            while time.monotonic() - t_wait < 10:
                if turn in page.stop_at and worker_stop is None:
                    if (await worker_health(sup.socket))['cancelled'] > before:
                        worker_stop = now_ms()
                if worker_stop is not None:
                    break
                await asyncio.sleep(0.01)
            ss = next((t for t, e in events[mark:] if e.get('type') == 'user.speech_start'), None)
            stop = page.stop_at.get(turn)
            silent = st.timing.get('client_audible_silent_ms')
            row = {'i': i, 'turn': turn, 'file': files[i % len(files)].name,
                   'onset_to_speech_start_ms': round(ss - onset) if ss else None,
                   'speech_start_to_tts_stop_ms': round(stop - ss) if ss and stop else None,
                   'onset_to_tts_stop_ms': round(stop - onset) if stop else None,
                   'onset_to_audible_silent_ms': round(silent - onset) if silent else None,
                   'tts_stop_to_worker_stopped_ms': round(worker_stop - stop) if worker_stop and stop else None,
                   'barge_in': any(e.get('type') == 'user.speech_start' and e.get('barge_in') for _, e in events[mark:])}
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
            await asyncio.wait_for(st.done(), 15)
            while len(user):                         # để câu nói chen chạy hết rồi mới sang vòng sau
                await asyncio.sleep(0.05)
            await asyncio.sleep(2.0)
    finally:
        stop_feed.set()
        await feed_task
        await sess.close()
        sup.stop()
    keys = ['onset_to_speech_start_ms', 'speech_start_to_tts_stop_ms', 'onset_to_tts_stop_ms',
            'onset_to_audible_silent_ms', 'tts_stop_to_worker_stopped_ms']
    summary = {'n': len(rows), 'stopped_early': stopped, 'barge_in_detected': sum(r['barge_in'] for r in rows),
               'vad': {'threshold_while_speaking': vcfg.vad.threshold_while_speaking,
                       'min_speech_ms_while_speaking': vcfg.vad.min_speech_ms_while_speaking},
               **{k: {'p50': pct([r[k] for r in rows], .5), 'p90': pct([r[k] for r in rows], .9),
                      'max': max((r[k] for r in rows if r[k] is not None), default=None),
                      'missing': sum(r[k] is None for r in rows)} for k in keys}}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'summary': summary, 'rows': rows}, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=24)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--fake', action='store_true', help='worker giả + Whisper giả, chạy CPU (thử logic)')
    ap.add_argument('--max-minutes', type=float, default=9.0)
    a = ap.parse_args(argv)
    others = other_gpu_users()
    if others:
        raise SystemExit(f'Không chạy: đang có {len(others)} tiến trình wer_session/live-assistant')
    asyncio.run(run(a.n, a.out, a.seed, a.fake, a.max_minutes))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
