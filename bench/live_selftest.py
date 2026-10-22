"""QA T4.12: tự nói thử bản thật, lớp "live có kiểm soát" của G2-TEST-PLAN.

Chỉ dùng fixture G2 (ảnh tự tạo + câu hỏi trong cases.json). Câu hỏi được đọc bằng Piper chạy trong máy.
Máy chủ thật phải đang chạy ở 127.0.0.1:8770 (Whisper thật, brain thật qua ShopAIKey, TTS thật).
Script đóng vai trang: gửi micro liên tục 20 ms/gói, trả frame_unchanged, báo tts_state như loa phát thật
(loa/micro được mô phỏng; device_roundtrip không đo, giữ null). Script không đọc key.

  .venv/bin/python -I bench/live_selftest.py bench/results/<file-moi>.json C01:key,C02:silence,C03:think

Chế độ: key = bấm Enter khi có turn_pending; silence = chờ đủ 5 s; think = thêm "Nghĩ kỹ:" và bấm Enter.
Tốn tiền thật (~10–40đ/lượt). la-lead viết cho T4.6; la-qa sở hữu từ 22/10 20:32.
"""
import asyncio
import argparse
import io
import json
import math
from statistics import median
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from websockets.asyncio.client import connect  # noqa: E402

from server.app import protocol as P  # noqa: E402
PORT = 8770
PROJECT = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
G2 = ROOT / "tests/fixtures/g2"
CASES = {c["id"]: c for c in json.loads((G2 / "cases.json").read_text())["guidance"]}
PIPER = str(PROJECT / ".venv/bin/piper")
VOICE = Path.home() / ".cache/piper/vi_VN-vais1000-medium.onnx"
LEDGER = PROJECT / "server/brain/runtime-data/ledger.sqlite3"
CHUNK = 640  # 20 ms PCM s16 16 kHz


def speak_local(text: str) -> bytes:
    sr = json.loads(Path(str(VOICE) + ".json").read_text())["audio"]["sample_rate"]
    raw = subprocess.run([PIPER, "-m", str(VOICE), "--output-raw"], input=text.encode(),
                         capture_output=True, check=True).stdout
    return subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-",
                           "-f", "s16le", "-ar", "16000", "-ac", "1", "-"],
                          input=raw, capture_output=True, check=True).stdout


def jpeg_of(png: Path) -> tuple[bytes, int, int]:
    im = Image.open(png).convert("RGB")
    b = io.BytesIO()
    im.save(b, "JPEG", quality=80)
    return b.getvalue(), im.width, im.height


def spent(path=LEDGER) -> dict:
    """Snapshot read-only; không tạo ledger mới ở nhầm worktree."""
    import datetime
    day = datetime.date.today().isoformat()
    conn = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    try:
        rows = conn.execute('SELECT amount,status FROM requests WHERE day=?', (day,)).fetchall()
    finally:
        conn.close()
    return {'day': day, 'total_vnd': math.fsum(float(r[0]) for r in rows),
            'unknown_vnd': math.fsum(float(r[0]) for r in rows if r[1] in ('unknown', 'reserved')),
            'requests': len(rows)}


def parse_plan(value):
    plan = []
    for part in value.split(','):
        fields = part.split(':')
        if len(fields) != 2 or fields[0] not in CASES or fields[1] not in {'key', 'silence', 'think'}:
            raise ValueError('Plan cần fixture-id:key|silence|think')
        plan.append(tuple(fields))
    return plan


def summarize(results, before, after):
    groups = {}
    for mode in ('key', 'silence', 'think'):
        rows = [r for r in results if r['mode'] == mode]
        if not rows:
            continue
        samples = [r.get('ms', {}).get('final_to_tts_first_byte') for r in rows]
        values = sorted(v for v in samples if isinstance(v, (float, int)) and math.isfinite(v) and v >= 0)
        failed = [r.get('failed_segs') for r in rows]
        known = all(isinstance(f, list) and all(type(i) is int for i in f) for f in failed)
        groups[mode] = {'n_turns': len(rows), 'n_timing': len(values),
                        'n_missing_or_invalid_timing': len(rows) - len(values),
                        'p50_final_to_tts_first_byte_ms': median(values) if values else None,
                        'p90_final_to_tts_first_byte_ms': values[math.ceil(.9 * len(values)) - 1] if values else None,
                        'missing_turns': sum(bool(r.get('error') or r.get('dropped') or not r.get('answer')) for r in rows),
                        'lost_sentences': sum(len(set(f)) for f in failed) if known else None,
                        'sentence_loss_unknown_turns': sum(not isinstance(f, list) for f in failed),
                        'fallback_count': sum(sum(n.get('code') in ('tts_fallback', 'tts_fallback_local')
                                                  for n in r.get('notices', [])) for r in rows),
                        'deferred_sentences': sum(r['deferred'] for r in rows) if
                            all(type(r.get('deferred')) is int for r in rows) else None}
    return {'by_mode': groups, 'ledger_delta_vnd': after['total_vnd'] - before['total_vnd']
            if after['day'] == before['day'] else None,
            'unknown_delta_vnd': after['unknown_vnd'] - before['unknown_vnd']
            if after['day'] == before['day'] else None,
            'quantile_method': 'p50 median; p90 nearest-rank; missing timings excluded and counted'}


class Page:
    def __init__(self, ws):
        self.ws = ws
        self.queue = bytearray()
        self.audio_seq = 0
        self.frame_seq = -1
        self.cursor = 0.0  # giờ (ms) loa giả phát xong câu đang xếp hàng
        self.seg_start: dict = {}
        self.tasks: set = set()
        self.rates = {}

    async def send(self, m: dict):
        await self.ws.send(json.dumps(m))

    async def mic(self):
        t0 = P.now_ms()
        i = 0
        while True:
            t = t0 + 20 * i
            await asyncio.sleep(max(0.0, (t - P.now_ms()) / 1000))
            chunk = bytes(self.queue[:CHUNK])
            del self.queue[:CHUNK]
            chunk = chunk.ljust(CHUNK, b"\x00")
            await self.ws.send(P.encode_audio_in(self.audio_seq, chunk, t))
            self.audio_seq += 1
            i += 1

    async def frame(self, jpeg: bytes, w: int, h: int, reason: int = 2, req_id: int = 0):
        self.frame_seq += 1
        await self.ws.send(P.encode_frame_in(self.frame_seq, jpeg, w, h, reason, req_id))

    def later(self, at_ms: float, msg: dict):
        async def go():
            await asyncio.sleep(max(0.0, (at_ms - P.now_ms()) / 1000))
            msg["t_ms"] = P.now_ms()
            await self.send(msg)
        t = asyncio.create_task(go())
        self.tasks.add(t)
        t.add_done_callback(self.tasks.discard)

    def on_tts(self, m: P.TtsOut):
        key = (m.turn, m.seg)
        self.rates[key] = m.rate
        if key not in self.seg_start:
            start = max(P.now_ms(), self.cursor)
            self.seg_start[key] = start
            self.cursor = start + 10 ** 9  # chưa biết độ dài: câu sau chờ tts_end
            self.later(start, {"type": "tts_state", "turn": m.turn, "seg": m.seg, "state": "start",
                               "output_latency_ms": 0.0, "base_latency_ms": 0.0})

    def on_tts_end(self, m: dict):
        key = (m["turn"], m["seg"])
        start = self.seg_start.get(key, P.now_ms())
        played = m["samples"] * 1000 / self.rates.get(key, 24000)
        self.cursor = start + played
        self.later(start + played, {"type": "tts_state", "turn": m["turn"], "seg": m["seg"], "state": "end",
                                    "played_ms": round(played)})


async def run_case(p: Page, case: dict, mode: str, profile_now: list, inbox: asyncio.Queue) -> dict:
    if profile_now[0] != case["profile"]:
        await p.send({"type": "profile_set", "id": case["profile"]})
        while True:
            m = await asyncio.wait_for(inbox.get(), 10)
            if isinstance(m, dict) and m.get("type") == "profile":
                profile_now[0] = m["id"]
                break
    jpeg, w, h = jpeg_of(G2 / case["image"])
    await p.frame(jpeg, w, h)
    q = case["question"]
    if mode == "think":
        q = "Nghĩ kỹ: " + q
    pcm = await asyncio.to_thread(speak_local, q)  # giữ cadence mic/reader khi Piper tổng hợp.
    await asyncio.sleep(0.5)
    rec = {"id": case["id"], "profile": case["profile"], "mode": mode, "question": q,
           "audio_ms": round(len(pcm) / 32), "expected": case["expected"], "must_include": case["must_include"],
           "stt": None, "answer": None, "notices": [], "frame_requests": 0, "t_send_ms": P.now_ms()}
    p.queue += pcm
    committed = False
    turn = None
    deadline = time.monotonic() + 120
    while True:
        m = await asyncio.wait_for(inbox.get(), max(.001, deadline - time.monotonic()))
        if isinstance(m, P.TtsOut):
            continue
        t = m.get("type")
        if t == "frame_request":
            rec["frame_requests"] += 1
            await p.send({"type": "frame_unchanged", "id": m["id"], "frame_seq": p.frame_seq, "t_ms": P.now_ms()})
        elif t == "turn_pending" and m.get("remaining_ms") and mode in ("key", "think") and not committed:
            committed = True
            await p.send({"type": "turn_commit", "by": "key", "t_ms": P.now_ms()})
        elif t == "user_text" and m.get("final"):
            rec["stt"] = m.get("text")
            turn = m.get("turn")
            if m.get("dropped"):
                rec["dropped"] = True
                return rec
        elif t == "notice":
            rec["notices"].append({k: m.get(k) for k in ("level", "code", "message")})
        elif t == "assistant_done" and (turn is None or m.get("turn") == turn):
            rec.update(answer=m.get("text"), model=m.get("model"), with_frame=m.get("with_frame"),
                       interrupted=m.get("interrupted"), timing=m.get("timing") or {},
                       turn=m.get('turn'), sentences_total=m.get('sentences_total'),
                       sentences_played=m.get('sentences_played'), deferred=m.get('deferred'),
                       failed_segs=m.get('failed_segs'))
            break
    await asyncio.sleep(0.2)
    if p.tasks:
        await asyncio.wait_for(asyncio.gather(*p.tasks), 120)
    tm = rec["timing"]

    def d(a, b):
        return None if tm.get(a) is None or tm.get(b) is None else round(tm[a] - tm[b])
    rec["ms"] = {"speech_end_to_final": d("turn_final_ms", "speech_end_ms"),
                 "final_to_llm_first_text": d("llm_first_text_ms", "turn_final_ms"),
                 "final_to_tts_first_byte": d("tts_first_byte_ms", "turn_final_ms"),
                 "final_to_playback_start": d("playback_start_ms", "turn_final_ms"),
                 "speech_end_to_playback_start": d("playback_start_ms", "speech_end_ms")}
    return rec


async def main(out: Path, plan: list[tuple[str, str]], *, ledger=LEDGER, max_run_vnd=2000,
               server_revision=None):
    out = out.resolve()
    if not out.is_relative_to(PROJECT):
        raise ValueError('Report phải nằm trong project')
    out.parent.mkdir(parents=True, exist_ok=True)
    before = spent(ledger)
    if before['total_vnd'] >= 20000:
        raise RuntimeError('Đã chạm trần ngày; không mở lượt trả tiền')
    # File mới riêng cho lần chạy, checkpoint sau mỗi lượt để không mất số liệu.
    with out.open('x') as f:
        f.write('{}\n')
    results = []
    report = {'schema_version': 2, 'mode': 'controlled_live_fixture', 'acceptance': 'UNASSESSED',
              'device_roundtrip_ms': None, 'playback_simulated': True,
              'server_revision_declared': server_revision,
              'ledger_path': str(ledger), 'ledger_before': before, 'planned_turns': len(plan),
              'max_run_vnd_between_turns': max_run_vnd, 'results': results}

    def checkpoint():
        after = spent(ledger)
        report.update(checked_at=subprocess.check_output(['date', '-Is'], text=True).strip(),
                      ledger_after=after, summary=summarize(results, before, after))
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    checkpoint()
    async with connect(f"ws://127.0.0.1:{PORT}/ws", origin=f"http://127.0.0.1:{PORT}",
                       max_size=8 * 1024 * 1024) as ws:
        p = Page(ws)
        await p.send({"type": "hello", "proto": 1, "client": "la-qa-selftest",
                      "controls": {"vision": "on", "listen": "on"},
                      "sharing": {"active": True, "width": 1280, "height": 720, "surface": "window"}})
        inbox: asyncio.Queue = asyncio.Queue()
        welcome = None

        async def reader():
            async for raw in ws:
                m = json.loads(raw) if isinstance(raw, str) else P.decode_tts(raw)
                if isinstance(m, P.TtsOut):
                    p.on_tts(m)
                elif m.get("type") == "tts_end":
                    p.on_tts_end(m)
                elif m.get('type') == 'tts_stop':
                    for task in list(p.tasks): task.cancel()
                    p.cursor = P.now_ms()
                await inbox.put(m)
        rt = asyncio.create_task(reader())
        while welcome is None:
            m = await asyncio.wait_for(inbox.get(), 10)
            if isinstance(m, dict) and m.get("type") == "welcome":
                welcome = m
        if welcome.get("session") != "active":
            await p.send({"type": "session_start", "by": "button",
                          "controls": {"vision": "on", "listen": "on"},
                          "sharing": {"active": True, "width": 1280, "height": 720, "surface": "window"}})
        mic = asyncio.create_task(p.mic())
        profile_now = [welcome.get("profile", {}).get("id")]
        report['welcome_keys'] = sorted(welcome)
        try:
            for cid, mode in plan:
                balance = spent(ledger)
                if (balance['day'] != before['day'] or balance['total_vnd'] >= 20000 or
                        balance['total_vnd'] - before['total_vnd'] >= max_run_vnd):
                    report['stopped'] = 'budget_or_day_changed'
                    break
                case_before = balance
                try:
                    rec = await run_case(p, CASES[cid], mode, profile_now, inbox)
                except asyncio.TimeoutError:
                    rec = {'id': cid, 'mode': mode, 'error': 'timeout'}
                    # Không bắt đầu câu sau khi lượt cũ vẫn còn chạy.
                    await p.send({'type': 'interrupt', 'reason': 'button'})
                    report['stopped'] = 'case_timeout'
                rec.update(ledger_before=case_before, ledger_after=spent(ledger))
                results.append(rec)
                checkpoint()
                print(json.dumps({k: rec.get(k) for k in ('id', 'mode', 'ms', 'failed_segs', 'deferred', 'error')},
                                 ensure_ascii=False), flush=True)
                if rec.get('error'): break
                await asyncio.sleep(1.5)
        finally:
            mic.cancel(); rt.cancel()
            for task in list(p.tasks): task.cancel()
            await asyncio.gather(mic, rt, *p.tasks, return_exceptions=True)
            checkpoint()
    # Chờ WS đóng để snapshot gồm cả các reserve được mark_unknown khi detach.
    checkpoint()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('plan', type=parse_plan)
    parser.add_argument('--ledger', type=Path, default=LEDGER)
    parser.add_argument('--max-run-vnd', type=float, default=2000)
    parser.add_argument('--server-revision', help='Hash lead xác nhận cho tiến trình server đang chạy')
    args = parser.parse_args()
    if not math.isfinite(args.max_run_vnd) or args.max_run_vnd <= 0:
        parser.error('max-run-vnd phải dương hữu hạn')
    asyncio.run(main(args.output, args.plan, ledger=args.ledger, max_run_vnd=args.max_run_vnd,
                     server_revision=args.server_revision))
