"""T4.10 (2): vì sao gpt-4o-mini-tts hay không trả header trong 6 s ở request thứ 3 trở đi của một lượt.

Gọi API THẬT (câu rất ngắn, ~1–2đ/request). Dùng chính OpenAiTts. Mỗi request ghi:
mở kết nối mới hay dùng lại (trace của httpcore), lúc gửi xong header, lúc nhận header, byte đầu, kết quả.
Không in key, không ghi chữ.

Kịch bản (--scenario):
  seq      10 request nối tiếp, client chung, nghỉ 0,5 s
  turn     giống bản thật: mỗi "lượt" 2 request song song + 1 request khi request đầu xong; 4 lượt, nghỉ --idle s
  burst    3 lần × 3 request song song, client chung
  turn_nokeep  như turn nhưng client không giữ kết nối (max_keepalive_connections=0)

Chạy: .venv/bin/python -m server.voice.spike.tts_conn_probe --scenario turn --idle 8 --out x.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

import httpx

from server.voice.config import TtsConfig
from server.voice.tts.base import TtsError
from server.voice.tts.openai import OpenAiTts

TIMEOUT_S = 15.0   # chờ lâu hơn 6 s của bản thật để biết request treo hẳn hay chỉ chậm


def make_client(keepalive: bool) -> httpx.AsyncClient:
    limits = httpx.Limits() if keepalive else httpx.Limits(max_keepalive_connections=0)
    return httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0), limits=limits)


class _Traced:
    """Proxy của client chung (cùng pool kết nối), gắn trace riêng cho từng request."""

    def __init__(self, client, trace):
        self._c, self._trace = client, trace

    def stream(self, method, url, **kw):
        kw.setdefault('extensions', {})['trace'] = self._trace
        return self._c.stream(method, url, **kw)


async def one(client: httpx.AsyncClient, label: str, t0: float) -> dict:
    ev: dict = {'label': label, 'start_s': round(time.monotonic() - t0, 3), 'new_conn': False}
    marks = {}

    async def trace(name, info):
        if name.endswith('.started') or name.endswith('.complete') or name.endswith('.failed'):
            marks.setdefault(name, round(time.monotonic() - t_req, 3))
        if name == 'connection.connect_tcp.started':
            ev['new_conn'] = True

    t_req = time.monotonic()
    eng = OpenAiTts(TtsConfig(timeout_s=TIMEOUT_S), client=_Traced(client, trace))
    first = None
    n = 0
    try:
        async for c in eng.synth(f'Câu thử {label}.'):
            if first is None:
                first = round(time.monotonic() - t_req, 3)
            n += len(c)
        ev['result'] = 'ok'
    except TtsError as e:
        ev['result'] = f'{e.kind}:{e.status}'
    ev.update(first_byte_s=first, total_s=round(time.monotonic() - t_req, 3), bytes=n,
              sent_headers_s=marks.get('http11.send_request_headers.complete'),
              got_headers_s=marks.get('http11.receive_response_headers.complete'),
              connect_s=marks.get('connection.connect_tcp.complete'))
    return ev


async def scenario(name: str, idle: float) -> list[dict]:
    keep = name != 'turn_nokeep'
    client = make_client(keep)
    eng = client
    t0 = time.monotonic()
    out = []
    if name == 'seq':
        for i in range(10):
            out.append(await one(eng, f's{i}', t0))
            await asyncio.sleep(0.5)
    elif name in ('turn', 'turn_nokeep'):
        for turn in range(4):
            a = asyncio.create_task(one(eng, f't{turn}a', t0))
            b = asyncio.create_task(one(eng, f't{turn}b', t0))
            ra = await a
            c = asyncio.create_task(one(eng, f't{turn}c', t0))   # câu 3 bắt đầu khi câu 1 xong (max_inflight=2)
            out += [ra, await b, await c]
            await asyncio.sleep(idle)
    elif name == 'burst':
        for k in range(3):
            out += await asyncio.gather(*[one(eng, f'b{k}{j}', t0) for j in range(3)])
            await asyncio.sleep(1.0)
    await client.aclose()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--scenario', required=True, choices=['seq', 'turn', 'burst', 'turn_nokeep'])
    ap.add_argument('--idle', type=float, default=8.0)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args(argv)
    rows = asyncio.run(scenario(a.scenario, a.idle))
    for r in rows:
        print(f"{r['label']:5} start={r['start_s']:7.2f} new_conn={r['new_conn']!s:5} sent_hdr={r['sent_headers_s']} "
              f"got_hdr={r['got_headers_s']} first={r['first_byte_s']} total={r['total_s']} {r['result']}")
    if a.out:
        a.out.write_text(json.dumps({'scenario': a.scenario, 'idle_s': a.idle, 'rows': rows}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
