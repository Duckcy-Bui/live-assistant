"""T4.40: đo 30 câu G2 qua ĐƯỜNG THẬT của vieneu_local: supervisor khởi động worker (venv riêng, HF_HUB_OFFLINE=1)
-> Unix socket -> SpeechStream với cuộc đua L-29 và mốc thật của config/config.toml (1,0 s / 2,8 s).

Không gọi API trả tiền: tầng openai được thay bằng engine canh cửa. Nó chỉ ghi lại lần bị gọi (tức hedge đã nổ ở mốc
1,0 s) rồi treo, không mở mạng. Tầng Piper giữ thật (trong máy, 0đ). Mỗi câu ghi: byte đầu tính từ tts_request,
tổng thời gian, thời lượng audio, engine thắng, hedge có nổ không. Kèm thời gian worker sẵn sàng, VRAM của worker
(nvidia-smi) và một lần giết worker giữa chừng để đo thời gian tự dậy. Lưu WAV 24 kHz của từng câu để nghe lại.

  .venv/bin/python -m server.voice.spike.vieneu_path_bench --out data/tts-bench/vieneu-path-<giờ>
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import signal
import statistics
import subprocess
import sys
import time
import wave
from pathlib import Path

from server.voice.config import MAIN_ROOT, REPO_ROOT, load_voice_config
from server.voice.speaker import SpeechStream
from server.voice.tts import FallbackTts, make_engine
from server.voice.tts.vieneu_local import supervisor_for

TSV = MAIN_ROOT / 'docs/spec/g2-wer-script.tsv'


class ShopGuard:
    """Đứng thay gpt-4o-mini-tts: không gọi mạng, chỉ đếm số lần hedge nổ."""
    name = 'openai'
    sample_rate = 24000
    cancel_billing = 'free'
    sends_text_out = True    # để đếm voice.notice tts_text_sent như shop thật

    def __init__(self):
        self.calls = []

    async def synth(self, text, meta=None):
        self.calls.append(text)
        if meta is not None:
            meta.update(engine=self.name, model='guard', cost_final=True)
        await asyncio.sleep(3600)
        yield b''

    def cost_vnd(self, *_a, **_k):
        return 0.0


def vram_mib(pid: int | None) -> int | None:
    r = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        p = [x.strip() for x in line.split(',')]
        if pid and p[0] == str(pid):
            return int(p[1])
    return None


async def one(eng, cfg, text: str) -> dict:
    events, controls, pcm = [], [], bytearray()
    st = None
    loop = asyncio.get_running_loop()
    head, starts = [loop.time()], {}

    async def emit(e):
        events.append(e)

    async def ctl(m):                                   # trang giả phát đúng thời gian thực, câu nối câu
        controls.append(m)
        if m['type'] == 'tts_start':
            starts[m['seg']] = s = max(loop.time(), head[0])
            loop.call_at(s, st.on_client, {'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'start'})
        elif m['type'] == 'tts_end':
            head[0] = e = starts[m['seg']] + m['samples'] / 24000
            loop.call_at(e, st.on_client, {'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'end',
                                           'played_ms': m['samples'] * 1000 // 24000})

    async def aud(a):
        pcm.extend(a.pcm)
    st = SpeechStream(1, eng, cfg, send_audio=aud, send_control=ctl, emit=emit)
    t0 = time.monotonic()
    st.feed(text)
    st.end()
    res = await st.done()
    total = time.monotonic() - t0
    tm = st.timing
    costs = [e for e in events if e['type'] == 'voice.cost']
    won = [c['engine'] for c in costs if c.get('cost_status') != 'unknown' and c.get('audio_ms')]
    return {'first_s': round((tm['tts_api_first_byte_ms'] - tm['tts_request_ms']) / 1000, 3)
            if 'tts_api_first_byte_ms' in tm else None,
            'total_s': round(total, 3), 'audio_s': round(len(pcm) / 48000, 2), 'completed': res.completed,
            'engines': won, 'vnd': round(sum(c['vnd'] for c in costs), 3),
            'notices': [f"{e.get('code')}:{e.get('engine')}" for e in events if e['type'] == 'voice.notice']}, bytes(pcm)


async def run(out: Path, only: set[str] | None, kill_test: bool, fake: bool = False) -> dict:
    vcfg = load_voice_config(REPO_ROOT / 'config/config.toml')
    cfg = vcfg.tts
    assert cfg.engine == 'vieneu_local'
    if fake:                                          # chạy thử script: worker --fake, không GPU
        cfg.worker_python, cfg.worker_args, cfg.worker_device = sys.executable, ('--fake',), 'cpu'
    eng = make_engine(cfg)
    guard = ShopGuard()
    assert isinstance(eng, FallbackTts) and isinstance(eng.fallback, FallbackTts)
    eng.fallback.primary = guard                      # không bao giờ gọi API trả tiền
    sup = supervisor_for(cfg)
    t = time.monotonic()
    sup.start()
    if not sup.wait_ready(300):
        raise SystemExit(f'worker không sẵn sàng: {sup.health()}')
    ready_s = time.monotonic() - t
    pid = sup.health()['pid']
    items = [(r['id'], r['reference']) for r in csv.DictReader(open(TSV, encoding='utf-8'), delimiter='\t')]
    if only:
        items = [x for x in items if x[0] in only]
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for sid, text in items:
        r, pcm = await one(eng, cfg, text)
        r = {'id': sid, 'chars': len(text), **r}
        with wave.open(str(out / f'{sid}.wav'), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24000)
            w.writeframes(pcm)
        rows.append(r)
        print(json.dumps(r, ensure_ascii=False), flush=True)
    peak = vram_mib(sup.health()['pid'])
    restart = None
    if kill_test:                                     # giết worker, đo tới lúc sẵn sàng lại và câu đầu sau đó
        old = sup.health()['pid']
        t = time.monotonic()
        os.kill(old, signal.SIGKILL)
        while not (sup.state == 'ready' and sup.health()['pid'] not in (None, old)):
            await asyncio.sleep(0.05)
            if time.monotonic() - t > 300:
                break
        back_s = time.monotonic() - t
        r, _ = await one(eng, cfg, items[0][1])
        restart = {'ready_again_s': round(back_s, 2), 'restarts': sup.restarts, 'first_after': r}
        print(json.dumps({'restart': restart}, ensure_ascii=False), flush=True)
    firsts = sorted(r['first_s'] for r in rows if r['first_s'] is not None)
    summary = {
        'n': len(rows), 'worker_ready_s': round(ready_s, 1), 'worker_pid': pid, 'worker_vram_mib': peak,
        'first_s_p50': statistics.median(firsts), 'first_s_p90': firsts[int(0.9 * (len(firsts) - 1))],
        'first_s_max': firsts[-1], 'hedge_fired': len(guard.calls), 'shop_calls': len(guard.calls),
        'won_by': {e: sum(1 for r in rows if r['engines'][:1] == [e]) for e in ('vieneu_local', 'openai', 'piper')},
        'all_completed': all(r['completed'] for r in rows), 'vnd': sum(r['vnd'] for r in rows),
        'play_overrun_s_max': max(round(r['total_s'] - r['audio_s'], 3) for r in rows),   # total gồm cả thời gian phát
        'restart': restart, 'hedge_marks': [list(cfg.hedge_first_s), list(cfg.hedge_rest_s)]}
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    (out / 'rows.json').write_text(json.dumps({'summary': summary, 'rows': rows}, ensure_ascii=False, indent=1))
    sup.stop()
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--only', help='mã câu, ngăn bằng dấu phẩy')
    ap.add_argument('--no-kill', action='store_true', help='bỏ bước giết worker để đo tự dậy')
    ap.add_argument('--fake', action='store_true', help='chạy thử bằng worker --fake (không GPU, không model)')
    a = ap.parse_args(argv)
    asyncio.run(run(a.out, set(a.only.split(',')) if a.only else None, not a.no_kill, a.fake))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
