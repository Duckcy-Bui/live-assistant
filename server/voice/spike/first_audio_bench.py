"""T5.58 (GĐ3, câu đầu ≤3,5 s): đo từ lúc có câu đầu tới gói TTS_OUT đầu (VieNeu), trên GPU, 0đ.

Đường đo là SpeechStream thật với chuỗi TTS chỉ có VieNeu (`fallback=None`: không tầng shop, không thể tốn tiền),
worker VieNeu thật do VieneuSupervisor khởi động. Trang giả báo phát xong ngay khi nhận tts_end (không chờ thời gian
thực), nên "nghỉ" giữa hai câu là thời gian GPU rảnh thật.

Mốc (giờ máy, ms, đều có sẵn trong SpeechStream.timing):
  ready  = first_sentence_ready_ms   câu đầu đã cắt xong, vừa qua for_tts
  req    = tts_request_ms            đã gửi yêu cầu cho worker
  api    = tts_api_first_byte_ms     byte PCM đầu từ worker về
  out    = tts_first_byte_ms         gói TTS_OUT đầu xuống trang
Số chính: ready → out. Ca "luồng chữ" còn có chữ đầu → out (chữ nhỏ giọt như brain stream).

Các phần (mỗi phần kiểm lại trước MỖI ca: thấy wer_session / live-assistant / server.app là dừng, nhường GPU):
  cold   worker mới (đã tự làm nóng "Xin chào." trước khi báo sẵn sàng): câu đầu tiên sau khi sẵn sàng
  warm   nghỉ 0,3 s giữa hai câu
  idle   nghỉ 3 s và 10 s (GPU hạ xung khi rảnh)
  ping   nghỉ 10 s, rồi tổng hợp bỏ đi một câu mồi rất ngắn, nghỉ 0,5 s, rồi mới đo (đề xuất: mồi GPU khi chốt lượt)
  leadin worker mới với LA_VIENEU_LEADIN_FRAMES=1 (gói mặc định 2): ấm, so với warm
  stream chữ nhỏ giọt ở --cps ký tự/giây, cấu hình cắt câu mặc định so với cắt sớm ở dấu phẩy (first_clause_min_chars)

  .venv/bin/python -m server.voice.spike.first_audio_bench --out data/tts-bench/t5.58-<giờ>.json
  CUDA_VISIBLE_DEVICES= .venv/bin/python -m server.voice.spike.first_audio_bench --fake --n 1 --out /tmp/x.json
"""
from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

from server.voice.config import REPO_ROOT, load_voice_config
from server.voice.speaker import SpeechStream
from server.voice.spike.bargein_bench import other_gpu_users, pct
from server.voice.tts import make_engine
from server.voice.tts import vieneu_local
from server.voice.textnorm import SentenceSplitter, for_tts

# Câu đầu theo độ dài (chữ tự viết, không lấy từ màn hình hay giọng của ai). Mỗi câu không có dấu phẩy sau ký tự 25
# và ngắn hơn 2 × first_segment_max_chars, nên SentenceSplitter giữ nguyên cả câu (kiểm ở đầu run()).
FIRST = {
    'short': 'Được, mình xem ngay.',
    'medium': 'Lỗi này do thiếu thư viện requests trong môi trường Python.',
    'long': ('Mình thấy terminal đang báo lỗi kết nối tới máy chủ cơ sở dữ liệu vì cổng mặc định '
             'chưa được mở trên máy.'),
}
PING = 'Ừ.'
PARTS = ('cold', 'warm', 'idle', 'ping', 'stream', 'leadin1', 'chunks')
# Ca luồng chữ: dấu phẩy đầu ở ký tự 12 (< 25 nên mặc định KHÔNG cắt ở đó), dấu phẩy sau ở ký tự 47.
STREAM_TEXT = ('Mình xem rồi, lỗi nằm ở dòng cấu hình cổng mạng, cụ thể là giá trị port của máy chủ cơ sở dữ liệu '
               'đang trùng. Bạn mở file cấu hình ra nhé.')


def now_ms() -> float:
    return time.time() * 1000


def gpu_clock() -> str | None:
    r = subprocess.run(['nvidia-smi', '--query-gpu=pstate,clocks.sm', '--format=csv,noheader'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


async def raw_synth(sock: str, text: str) -> None:
    """Tổng hợp rồi bỏ audio (câu mồi)."""
    r, w = await asyncio.open_unix_connection(sock)
    w.write((json.dumps({'op': 'synth', 'text': text}, ensure_ascii=False) + '\n').encode())
    await w.drain()
    try:
        while True:
            head = await r.readexactly(5)
            n = struct.unpack('<I', head[1:])[0]
            if n:
                await r.readexactly(n)
            if head[:1] in (b'E', b'X'):
                return
    finally:
        w.close()


async def speak(eng, cfg, text: str, cps: float | None = None) -> dict:
    loop = asyncio.get_running_loop()
    st = None

    async def ctl(m):                         # trang giả: báo bắt đầu/phát xong ngay, không chờ thời gian thực
        if m['type'] == 'tts_start':
            loop.call_soon(st.on_client, {'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'start'})
        elif m['type'] == 'tts_end':
            loop.call_soon(st.on_client, {'type': 'tts_state', 'turn': m['turn'], 'seg': m['seg'], 'state': 'end',
                                          'played_ms': m['samples'] * 1000 // 24000})

    pkt: list[float] = []

    async def aud(_a):                        # gói TTS_OUT thật (SpeechStream gom đủ ~100 ms audio mới gửi)
        if not pkt:
            pkt.append(now_ms())

    async def emit(_e):
        pass
    st = SpeechStream(1, eng, cfg, send_audio=aud, send_control=ctl, emit=emit)
    t_text = now_ms()
    if cps:
        t0, step = time.monotonic(), 3        # ~3 ký tự một lần, như delta của LLM
        for i in range(0, len(text), step):
            await asyncio.sleep(max(0.0, t0 + i / cps - time.monotonic()))
            st.feed(text[i:i + step])
    else:
        st.feed(text)
    st.end()
    res = await asyncio.wait_for(st.done(), 60)
    tm = st.timing

    def d(a, b):
        return round(tm[b] - tm[a]) if a in tm and b in tm else None
    return {'completed': res.completed, 'seg0_chars': len(st.segs[0].say) if st.segs else None,
            'ready_to_out_ms': d('first_sentence_ready_ms', 'tts_first_byte_ms'),
            'ready_to_req_ms': d('first_sentence_ready_ms', 'tts_request_ms'),
            'req_to_api_ms': d('tts_request_ms', 'tts_api_first_byte_ms'),
            'api_to_out_ms': d('tts_api_first_byte_ms', 'tts_first_byte_ms'),
            'ready_to_pkt_ms': round(pkt[0] - tm['first_sentence_ready_ms']) if pkt else None,
            'text_to_out_ms': round(tm['tts_first_byte_ms'] - t_text) if 'tts_first_byte_ms' in tm else None}


async def chunk_probe(sock: str, text: str, prebuffer_ms: float = 20.0) -> dict:
    """Đọc thẳng socket worker: thời gian tới chunk đầu, độ dài audio chunk đầu, và lead thấp nhất = (lúc chunk i
    cần phát nếu trang bắt đầu phát ở chunk đầu + prebuffer, như web/player.js) - lúc chunk i tới. Âm là hụt tiếng."""
    t0 = now_ms()
    r, w = await asyncio.open_unix_connection(sock)
    w.write((json.dumps({'op': 'synth', 'text': text}, ensure_ascii=False) + '\n').encode())
    await w.drain()
    arr: list[tuple[float, float]] = []                  # (giờ tới, ms audio của chunk)
    try:
        while True:
            head = await r.readexactly(5)
            n = struct.unpack('<I', head[1:])[0]
            body = await r.readexactly(n) if n else b''
            if head[:1] == b'A':
                arr.append((now_ms(), len(body) / 2 / 24))
            elif head[:1] in (b'E', b'X'):
                break
    finally:
        w.close()
    start, have, lead = arr[0][0] + prebuffer_ms, 0.0, None
    for i, (t, ms) in enumerate(arr):
        if i:
            x = start + have - t
            lead = x if lead is None else min(lead, x)
        have += ms
    return {'first_chunk_ms': round(arr[0][0] - t0), 'first_chunk_audio_ms': round(arr[0][1]),
            'second_chunk_after_ms': round(arr[1][0] - arr[0][0]) if len(arr) > 1 else None,
            'min_lead_ms': round(lead) if lead is not None else None, 'n_chunks': len(arr),
            'audio_ms': round(have)}


class Stop(Exception):
    pass


class Bench:
    def __init__(self, vcfg, fake: bool, max_minutes: float, run_tag: str):
        self.vcfg, self.fake, self.max_s = vcfg, fake, max_minutes * 60
        self.t0 = time.monotonic()
        self.rows: list[dict] = []
        self.workers: list[dict] = []
        self.tag = run_tag
        self.k = 0
        self.sup = None

    def guard(self) -> None:
        others = [] if self.fake else other_gpu_users()   # --fake chỉ dùng CPU: không cần nhường GPU
        if others:                                       # T5.42/T5.58: nhường GPU ngay
            raise Stop(f'nhường GPU: {len(others)} tiến trình wer_session/live-assistant: '
                       + ' | '.join(ln[:120] for ln in others))
        if time.monotonic() - self.t0 > self.max_s:
            raise Stop(f'hết thời gian {self.max_s / 60:.0f} phút')

    def new_worker(self, env: dict | None = None):
        """Worker mới trên socket riêng; dừng worker cũ trước để không bao giờ có 2 model trên GPU."""
        if self.sup:
            self.sup.stop()
        self.k += 1
        sock = os.path.join(os.environ.get('XDG_RUNTIME_DIR') or '/tmp', f'la-fa-{os.getpid()}-{self.k}.sock')
        tts = dataclasses.replace(self.vcfg.tts, fallback=None, worker_socket=sock)
        if self.fake:
            tts = dataclasses.replace(tts, worker_python=sys.executable, worker_args=('--fake',), worker_device='cpu')
        sup = vieneu_local.VieneuSupervisor(tts.worker_python, sock, tts.worker_device, tts.voice or 'Ngọc Huyền',
                                            tuple(tts.worker_args), env=env)
        vieneu_local._SUPERVISORS[sock] = sup       # VieneuLocalTts tìm supervisor theo socket
        t = time.monotonic()
        sup.start()
        if not sup.wait_ready(240):
            raise SystemExit(f'worker VieNeu không sẵn sàng: {sup.health()}')
        self.workers.append({'env': env or {}, 'ready_s': round(time.monotonic() - t, 2)})
        self.sup, self.tts = sup, tts
        self.eng = make_engine(tts)
        return sup

    async def case(self, part: str, length: str, text: str, *, gap_s: float = 0.0, ping: bool = False,
                   cps: float | None = None, cfg=None, extra: dict | None = None) -> dict:
        self.guard()
        if gap_s:
            await asyncio.sleep(gap_s)
        if ping:
            await raw_synth(self.sup.socket, PING)
            await asyncio.sleep(0.5)
        self.guard()
        r = await (chunk_probe(self.sup.socket, text) if part.startswith('chunks') else
                   speak(self.eng, cfg or self.tts, text, cps))
        row = {'part': part, 'length': length, 'gap_s': gap_s, 'ping': ping, 'cps': cps, **(extra or {}), **r}
        self.rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
        return row


async def run(a) -> dict:
    vcfg = load_voice_config(REPO_ROOT / 'config/config.toml')
    tcfg = vcfg.tts
    for name, s in FIRST.items():                     # câu đầu phải đi nguyên khối qua splitter
        sp = SentenceSplitter(tcfg.first_clause_min_chars, first_max_chars=tcfg.first_segment_max_chars)
        segs = sp.feed(s) + sp.flush()
        assert segs == [s], (name, segs)
    if a.fake:
        os.environ.setdefault('LA_FAKE_RTF', '0.6')
    b = Bench(vcfg, a.fake, a.max_minutes, a.out.stem)
    clocks = {}
    stopped = None
    try:
        parts = set(a.parts)
        if 'cold' in parts:                           # mỗi độ dài một worker mới
            for length in FIRST:
                b.new_worker()
                await b.case('cold', length, FIRST[length])
        if parts & {'warm', 'idle', 'ping', 'stream'}:
            b.new_worker()
        if 'warm' in parts:
            for _ in range(a.n):
                for length, text in FIRST.items():
                    await b.case('warm', length, text, gap_s=0.3)
        if 'idle' in parts and not a.fake:           # xung GPU khi rảnh (không đo câu nào trong lúc này)
            last = 0.0
            for g in sorted({0.5, 3.0, 10.0, *a.idle}):
                await asyncio.sleep(g - last)
                last = g
                clocks[f'idle_{g:g}s'] = gpu_clock()
        if 'idle' in parts:
            for gap in a.idle:
                for _ in range(a.n_idle):
                    for length, text in FIRST.items():
                        await b.case('idle', length, text, gap_s=gap)
        if 'ping' in parts:
            for _ in range(a.n_idle):
                for length, text in FIRST.items():
                    await b.case('ping', length, text, gap_s=max(a.idle), ping=True)
        if 'stream' in parts:
            for cps in a.cps:
                for _ in range(a.n_stream):
                    for label, first_min in (('default', tcfg.first_clause_min_chars), ('comma10', 10)):
                        cfg = dataclasses.replace(b.tts, first_clause_min_chars=first_min)
                        await b.case('stream', label, STREAM_TEXT, gap_s=0.3, cps=cps, cfg=cfg,
                                     extra={'first_clause_min_chars': first_min})
        for lead in ([None, '1'] if 'chunks' in parts else []):
            b.new_worker({'LA_VIENEU_LEADIN_FRAMES': lead} if lead else None)
            for _ in range(a.n_idle):
                for length, text in FIRST.items():
                    await b.case(f"chunks{'_leadin' + lead if lead else ''}", length, text, gap_s=0.3)
        if 'leadin1' in parts:
            b.new_worker({'LA_VIENEU_LEADIN_FRAMES': '1'})
            for _ in range(a.n):
                for length, text in FIRST.items():
                    await b.case('leadin1', length, text, gap_s=0.3)
    except Stop as e:
        stopped = str(e)
        print(stopped, flush=True)
    finally:
        if b.sup:
            b.sup.stop()
    summary: dict = {'n_rows': len(b.rows), 'stopped_early': stopped, 'workers': b.workers, 'gpu_clock': clocks,
                     'first_chars': {k: len(for_tts(v)) for k, v in FIRST.items()}, 'fake': a.fake}
    groups: dict[str, list[dict]] = {}
    for r in b.rows:
        key = f"{r['part']}/{r['length']}" + (f"/{r['gap_s']:g}s" if r['part'] == 'idle' else '') + \
              (f"/{r['cps']:g}cps" if r['cps'] else '')
        groups.setdefault(key, []).append(r)
    stats = {}
    for key, rs in groups.items():
        stats[key] = {'n': len(rs), 'seg0_chars': rs[0].get('seg0_chars')}
        for m in ('ready_to_out_ms', 'ready_to_pkt_ms', 'req_to_api_ms', 'text_to_out_ms', 'first_chunk_ms',
                  'first_chunk_audio_ms', 'min_lead_ms'):
            xs = [r[m] for r in rs if r.get(m) is not None]
            if xs:
                stats[key][m] = {'p50': pct(xs, .5), 'p90': pct(xs, .9), 'max': max(xs)}
    summary['groups'] = stats
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({'summary': summary, 'rows': b.rows}, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--n', type=int, default=5, help='số lần mỗi độ dài cho warm và leadin1')
    ap.add_argument('--n-idle', type=int, default=3, help='số lần mỗi độ dài cho idle và ping')
    ap.add_argument('--n-stream', type=int, default=3)
    ap.add_argument('--idle', type=float, nargs='+', default=[3.0, 10.0])
    ap.add_argument('--cps', type=float, nargs='+', default=[80.0, 250.0], help='tốc độ chữ của ca luồng chữ')
    ap.add_argument('--parts', nargs='+', default=list(PARTS), choices=PARTS)
    ap.add_argument('--fake', action='store_true', help='worker giả, chạy CPU (thử logic)')
    ap.add_argument('--max-minutes', type=float, default=10.0)
    a = ap.parse_args(argv)
    others = [] if a.fake else other_gpu_users()
    if others:
        raise SystemExit(f'Không chạy: đang có {len(others)} tiến trình wer_session/live-assistant')
    asyncio.run(run(a))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
