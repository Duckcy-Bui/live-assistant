"""GĐ2: chạy VoiceSession lâu (mặc định 30 phút) để bắt rò rỉ VRAM / RAM / task.

VAD Silero thật + Whisper thật trên GPU + TTS giả (FakeTts) + brain giả (trả lời cố định) + trang giả (ack tts_state).
Âm thanh vào: lần lượt các file mẫu trong tests/fixtures/tts (không phải giọng người). Cứ 20 lượt cho Piper đọc một câu.
Mỗi 30 s ghi: VRAM của process, VRAM toàn GPU, RSS, số lượt, STT p50, số task/stream còn giữ.
Không gọi API ngoài, 0đ.

Chạy: .venv/bin/python -m server.voice.spike.soak --minutes 30 --out docs/spike/voice-bench/soak-30m.json
"""
from __future__ import annotations

import argparse
import asyncio
import gc
import json
import statistics
import subprocess
import time
from pathlib import Path

import numpy as np

from server.voice.config import REPO_ROOT, TtsConfig, VoiceConfig
from server.voice.health import gpu_info, process_vram_mib, rss_mib, warmup
from server.voice.session import VoiceSession
from server.voice.tts import FakeTts

FIX = REPO_ROOT / 'tests/fixtures/tts'


def load(p: Path) -> bytes:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-f', 's16le', '-ac', '1', '-ar', '16000', '-'],
                         capture_output=True, check=True).stdout
    return raw


async def run(minutes: float, out: Path, sample_s: float = 30.0) -> dict:
    cfg = VoiceConfig(half_duplex=False, end_of_turn_silence_ms=700)
    cfg.tts = TtsConfig(engine='fake')
    wrep = warmup(VoiceConfig())     # nạp như lúc chạy thật (gồm Piper)
    clips = [load(p) for p in sorted(FIX.glob('gemini-2.5-flash-preview-tts__Kore__*.mp3'))
             + sorted((FIX / 'g2').glob('W*.mp3'))]
    silence = b'\x00\x00' * 16000
    stats = {'turns': 0, 'rejected': 0, 'stt_ms': [], 'piper': 0}
    session: VoiceSession | None = None

    async def emit(ev):
        t = ev['type']
        if t == 'user.utterance':
            stats['turns'] += 1
            stats['stt_ms'].append(ev['stt_ms'])
            st = session.speak(ev['turn'])
            st.feed('Mình đã nghe câu của bạn. Đây là câu trả lời giả để chạy lâu.')
            st.end()
        elif t == 'user.utterance_rejected':
            stats['rejected'] += 1

    async def send_control(m):
        if m['type'] == 'tts_end':   # trang giả: báo đã phát hết câu
            await session.on_client({'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'end',
                                     'played_ms': m['samples'] // 24})

    async def send_audio(a):
        pass

    turn = [0]

    def next_turn():
        turn[0] += 1
        return turn[0]

    session = VoiceSession(cfg, emit, send_audio, send_control, engine=FakeTts(ms_per_char=5), next_turn=next_turn)
    from server.voice.tts.piper import PiperTts
    piper = PiperTts(TtsConfig(engine='piper', model='vi_VN-vais1000-medium'))

    samples = []
    t0 = time.monotonic()
    next_sample = 0.0
    k = 0
    while time.monotonic() - t0 < minutes * 60:
        pcm = silence[:16000] + clips[k % len(clips)] + silence + silence[:8000]
        for i in range(0, len(pcm), 640):
            await session.feed_mic(pcm[i:i + 640])
        await asyncio.sleep(0)
        while session.early is not None and not session.early.done():
            await asyncio.sleep(0.01)
        await asyncio.sleep(0.02)
        k += 1
        if k % 20 == 0:
            await asyncio.to_thread(piper._synth_sync, 'Câu đọc thử của Piper để theo dõi bộ nhớ.')
            stats['piper'] += 1
        el = time.monotonic() - t0
        if el >= next_sample:
            gc.collect()
            g = gpu_info(force=True) or {}
            recent = stats['stt_ms'][-200:]
            samples.append({'t_s': round(el, 1), 'turns': stats['turns'], 'rejected': stats['rejected'],
                            'vram_process_mib': process_vram_mib(), 'vram_gpu_used_mib': g.get('used_mib'),
                            'rss_mib': round(rss_mib(), 1),
                            'stt_ms_p50': statistics.median(recent) if recent else None,
                            'tasks': len(session._tasks), 'streams': len(session.streams),
                            'asyncio_tasks': len(asyncio.all_tasks())})
            print(json.dumps(samples[-1]), flush=True)
            out.write_text(json.dumps({'warmup': wrep, 'samples': samples}, indent=1))
            next_sample += sample_s
    await session.close()
    first, last = samples[1] if len(samples) > 1 else samples[0], samples[-1]
    res = {'minutes': minutes, 'warmup': wrep, 'turns': stats['turns'], 'rejected': stats['rejected'],
           'piper_calls': stats['piper'],
           'stt_ms_p50': statistics.median(stats['stt_ms']), 'stt_ms_p95': float(np.percentile(stats['stt_ms'], 95)),
           'stt_ms_max': max(stats['stt_ms']),
           'growth_after_first_sample': {
               'vram_process_mib': (last['vram_process_mib'] or 0) - (first['vram_process_mib'] or 0),
               'rss_mib': round(last['rss_mib'] - first['rss_mib'], 1),
               'asyncio_tasks': last['asyncio_tasks'] - first['asyncio_tasks']},
           'samples': samples}
    out.write_text(json.dumps(res, indent=1))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutes', type=float, default=30)
    ap.add_argument('--sample-s', type=float, default=30)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args(argv)
    res = asyncio.run(run(a.minutes, a.out, a.sample_s))
    print(json.dumps({k: v for k, v in res.items() if k != 'samples'}, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
