"""QA T4.12: tự nói thử bản thật, lớp "live có kiểm soát" của G2-TEST-PLAN.

Chỉ dùng fixture G2 (ảnh tự tạo + câu hỏi trong cases.json). Câu hỏi được đọc bằng Piper chạy trong máy.
Máy chủ thật phải đang chạy ở 127.0.0.1:8770 (Whisper thật, brain thật qua ShopAIKey, TTS thật).
Script đóng vai trang: gửi micro liên tục 20 ms/gói, trả frame_unchanged, báo tts_state như loa phát thật
(loa/micro được mô phỏng; device_roundtrip không đo, giữ null). shop_usage chỉ đọc key ở đường dẫn quy định,
không in/ghi key. T4.34 cần snapshot shop trước đã được cấp phép và thêm1 GET sau mỗi ca/prelude.

  .venv/bin/python -I bench/live_selftest.py bench/results/<file-moi>.json C01:key,C02:silence,C03:think

Chế độ: key = bấm Enter khi có turn_pending; silence = chờ đủ 5 s; think = thêm "Nghĩ kỹ:" và bấm Enter.
Tốn tiền thật (~10–40đ/lượt). la-lead viết cho T4.6; la-qa sở hữu từ 22/10 20:32.
"""
import asyncio
import argparse
from contextlib import asynccontextmanager
import hashlib
import io
import json
import math
from statistics import median
import sqlite3
import subprocess
import sys
import time
from types import SimpleNamespace
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from websockets.asyncio.client import connect  # noqa: E402

from server.app import protocol as P  # noqa: E402
PORT = 8770
PROJECT = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
G2 = ROOT / "tests/fixtures/g2"
FIXTURES = json.loads((G2 / 'cases.json').read_text())
CASES = {c['id']: c for group in ('guidance', 'observation_limits') for c in FIXTURES[group]}
PIPER = str(PROJECT / ".venv/bin/piper")
VOICE = Path.home() / ".cache/piper/vi_VN-vais1000-medium.onnx"
LEDGER = PROJECT / "server/brain/runtime-data/ledger.sqlite3"
QUESTION_MANIFEST = ROOT / 'tests/fixtures/tts/g2-questions/manifest.json'
PREVIOUS_QUESTION = 'Màn hình này đang hiện gì?'
CHUNK = 640  # 20 ms PCM s16 16 kHz


def speak_local(text: str) -> bytes:
    sr = json.loads(Path(str(VOICE) + ".json").read_text())["audio"]["sample_rate"]
    raw = subprocess.run([PIPER, "-m", str(VOICE), "--output-raw"], input=text.encode(),
                         capture_output=True, check=True).stdout
    return subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-",
                           "-f", "s16le", "-ar", "16000", "-ac", "1", "-"],
                          input=raw, capture_output=True, check=True).stdout


def question_text(case, mode, source):
    if mode != 'think':
        return case['question']
    if source == 'coral':
        if case['id'] not in {'C04', 'N04'}:
            raise ValueError('Coral chỉ có think fixture C04/N04 đã chốt')
        return ('Nghĩ kĩ, ' if case['id'] == 'N04' else 'Nghĩ kỹ, ') + case['question']
    return 'Nghĩ kỹ: ' + case['question']


def coral_audio(case, mode, manifest=QUESTION_MANIFEST):
    """Chỉ đọc WAV fixture đã pin; tuyệt đối không fallback TTS/API khi thiếu."""
    manifest = Path(manifest)
    items = json.loads(manifest.read_text())['items']
    audio_id = {'C04': 'C04-nghi-ky', 'N04': 'N04-nghi-ki'}.get(case['id']) if mode == 'think' else case['id']
    matches = [item for item in items if item['id'] == audio_id]
    if len(matches) != 1:
        raise ValueError(f'Thiếu/trùng audio fixture {audio_id}')
    item = matches[0]
    if (item['source'] != case['id'] or item['text'] != question_text(case, mode, 'coral') or
            item['model'] != 'gpt-4o-mini-tts' or item['voice'] != 'coral'):
        raise ValueError(f'Audio fixture không khớp câu/nguồn/giọng {audio_id}')
    candidate = manifest.parent/item['file']
    file = candidate.resolve()
    if file.parent != manifest.parent.resolve() or candidate.is_symlink():
        raise ValueError('Audio phải nằm trực tiếp trong thư mục fixture')
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != item['sha256']:
        raise ValueError(f'Audio hash không khớp {audio_id}')
    with wave.open(io.BytesIO(raw), 'rb') as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype()) != (1, 2, 16000, 'NONE'):
            raise ValueError('Audio cần WAV PCM s16 mono 16000Hz')
        pcm = wav.readframes(wav.getnframes())
        if not pcm or len(pcm) != wav.getnframes()*2:
            raise ValueError('Audio fixture rỗng/bị cắt')
    return pcm, {'id': audio_id, 'file': item['file'], 'sha256': item['sha256']}


def previous_case(case):
    return {**case, 'id': 'previous-image', 'image': case['previous_image'],
            'question': PREVIOUS_QUESTION, 'expected': 'Mô tả đúng ảnh A, không tự thao tác.',
            'must_include': [], 'previous_image': None}


def limits_prelude(case):
    image = 'general-01.png' if case['id'] == 'L02' else case['image']
    return previous_case({**case, 'previous_image': image})


def preload_audio(plan, source):
    if source == 'piper':
        return {}
    if source != 'coral':
        raise ValueError('audio-source cần piper hoặc coral')
    cached = {}
    for cid, mode in plan:
        case = CASES[cid]
        cached[(cid, mode)] = coral_audio(case, mode)
        if case.get('previous_image') or cid in ('L02','L03'):
            before = limits_prelude(case) if cid in ('L02','L03') else previous_case(case)
            cached[('previous-image', 'key')] = coral_audio(before, 'key')
    return cached


def check_jpeg_quality(quality):
    if type(quality) is not int or not 1 <= quality <= 100:
        raise ValueError('jpeg-quality cần số nguyên 1..100')
    return quality


def jpeg_of(png: Path, quality=80) -> tuple[bytes, int, int]:
    check_jpeg_quality(quality)
    im = Image.open(png).convert("RGB")
    b = io.BytesIO()
    im.save(b, "JPEG", quality=quality)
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


def case_pause_s(elapsed_s, interval_s):
    return max(1.5, interval_s - elapsed_s)


class ShopUsageError(RuntimeError):
    pass


def checked_shop_snapshot(value):
    if (not isinstance(value, dict) or type(value.get('vnd')) not in (int, float) or
            not math.isfinite(value['vnd']) or value['vnd'] < 0 or not isinstance(value.get('at'), str)):
        raise ShopUsageError('shop_usage_invalid')
    return value


class ShopGuard:
    """Một GET sau mỗi lượt trả tiền, kể cả prelude; lỗi thì dừng, không retry."""
    def __init__(self, before, cap_vnd, snapshotter):
        self.before = self.current = checked_shop_snapshot(before)
        self.cap = cap_vnd
        self.snapshotter = snapshotter
        self.calls = 0
        self.delta_vnd = 0

    async def after_case(self, rec):
        self.calls += 1
        try:
            snap = checked_shop_snapshot(await asyncio.to_thread(self.snapshotter))
        except Exception:
            # Không đưa exception/body/header của HTTP client vào report.
            rec['error'] = 'shop_usage_unavailable'
            return False
        if snap['vnd'] < self.current['vnd']:
            rec['error'] = 'shop_counter_regressed'
            return False
        delta_case = round(snap['vnd'] - self.current['vnd'], 4)
        self.delta_vnd = round(snap['vnd'] - self.before['vnd'], 4)
        rec.update(shop_usage_before=self.current, shop_usage_after=snap,
                   shop_delta_case_vnd=delta_case, shop_delta_run_vnd=self.delta_vnd)
        self.current = snap
        if self.delta_vnd >= self.cap:
            rec['error'] = 'shop_run_cap'
            return False
        return True


def delivery_counts(row):
    states = row.get('seg_status')
    allowed = {'played', 'partial', 'unacked', 'failed', 'cancelled', 'pending'}
    if (not isinstance(states, list) or len(states) != row.get('sentences_total') or
            any(not isinstance(s, str) or s not in allowed for s in states)):
        return None
    return {s: states.count(s) for s in allowed}


def apply_cost_evidence(report):
    """last là upsert theo phiên/lượt, có thể đến sau assistant_done; rows chỉ là lịch sử."""
    by_turn = {}
    for index, event in enumerate(report.get('cost_events', [])):
        sid = event.get('session_id')
        message = event.get('message') or {}
        last = message.get('last')
        if (not isinstance(sid, str) or not sid or not isinstance(last, dict) or
                type(last.get('turn')) is not int or last['turn'] <= 0):
            continue
        evidence = by_turn.setdefault((sid, last['turn']), {'indices': [], 'sent': None})
        evidence['indices'].append(index)
        flag = last.get('tts_text_sent')
        if type(flag) is bool and evidence['sent'] is not True:
            evidence['sent'] = flag
    for row in report['results'] + report['prelude_results']:
        evidence = by_turn.get((row.get('session_id'), row.get('turn')))
        row['cost_event_indices'] = evidence['indices'][:] if evidence else []
        row['tts_text_sent'] = evidence['sent'] if evidence else None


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
        delivery = [delivery_counts(r) for r in rows]
        delivery_known = all(d is not None for d in delivery)
        groups[mode] = {'n_turns': len(rows), 'n_timing': len(values),
                        'n_missing_or_invalid_timing': len(rows) - len(values),
                        'p50_final_to_tts_first_byte_ms': median(values) if values else None,
                        'p90_final_to_tts_first_byte_ms': values[math.ceil(.9 * len(values)) - 1] if values else None,
                        'missing_turns': sum(bool(r.get('error') or r.get('dropped') or not r.get('answer')) for r in rows),
                        'lost_sentences': sum(d['failed'] + d['cancelled'] + d['pending'] for d in delivery)
                            if delivery_known else None,
                        'tts_failed_sentences': sum(len(set(f)) for f in failed) if known else None,
                        'sentence_loss_unknown_turns': sum(d is None for d in delivery),
                        'unplayed_sentences': sum(sum(n for s, n in d.items() if s != 'played') for d in delivery)
                            if delivery_known else None,
                        'unacked_sentences': sum(d['unacked'] for d in delivery) if delivery_known else None,
                        'partial_sentences': sum(d['partial'] for d in delivery) if delivery_known else None,
                        'interrupted_turns': sum(r.get('interrupted') is True for r in rows),
                        'think_route_confirmed': sum('sonnet' in str(r.get('model', '')).lower() for r in rows)
                            if mode == 'think' else None,
                        'fallback_count': sum(sum(n.get('code') in ('tts_fallback', 'tts_fallback_local')
                                                  for n in r.get('notices', [])) for r in rows),
                        'tts_text_sent_turns': sum(r.get('tts_text_sent') is True for r in rows),
                        'tts_text_sent_unknown_turns': sum(type(r.get('tts_text_sent')) is not bool
                                                           for r in rows),
                        'tts_text_sent_source': 'cost.last.tts_text_sent',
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
        self.received_samples = {}
        self.acks = {}
        self.callback_errors = []
        self.controls = {'vision': 'on', 'listen': 'on'}
        self.sharing = {'active': True, 'surface': 'window'}
        self.frame_available = False
        self.last_frame_image = None
        self.local_image = None
        self.setup_events = []
        self.session_id = None

    def snapshot_setup(self):
        return json.loads(json.dumps({'controls': self.controls, 'sharing': self.sharing,
            'frame_seq': self.frame_seq, 'frame_available': self.frame_available,
            'last_frame_image': self.last_frame_image, 'local_image': self.local_image}))

    def receive_state(self, m):
        if m.get('type') == 'welcome':
            self.session_id = m.get('session_id')
        if m.get('type') == 'controls':
            self.controls.update({k:m[k] for k in ('vision','listen') if k in m})
            if self.controls['vision'] != 'on': self.frame_available = False

    async def send(self, m: dict):
        await self.ws.send(json.dumps(m))
        if m.get('type') in ('hello','session_start'):
            self.controls = dict(m.get('controls', self.controls))
            self.sharing = dict(m.get('sharing', self.sharing))
        self.receive_state(m)
        if m.get('type') in ('hello','controls','session_start','session_stop','frame_unchanged','frame_unavailable'):
            self.setup_events.append({'direction':'sent','at_ms':P.now_ms(),'message':json.loads(json.dumps(m))})

    async def mic(self):
        t0 = P.now_ms()
        i = 0
        while True:
            # L-30: đủ20ms audio mới có gói; timestamp là lúc gửi/nhận gói,
            # không phải mốc bắt đầu20ms nằm trước đó.
            t = t0 + 20 * (i + 1)
            await asyncio.sleep(max(0.0, (t - P.now_ms()) / 1000))
            chunk = bytes(self.queue[:CHUNK])
            del self.queue[:CHUNK]
            chunk = chunk.ljust(CHUNK, b"\x00")
            await self.ws.send(P.encode_audio_in(self.audio_seq, chunk, P.now_ms()))
            self.audio_seq += 1
            i += 1

    async def frame(self, jpeg: bytes, w: int, h: int, reason: int = 2, req_id: int = 0, image=None):
        self.frame_seq += 1
        await self.ws.send(P.encode_frame_in(self.frame_seq, jpeg, w, h, reason, req_id))
        self.frame_available = True
        self.last_frame_image = image
        self.setup_events.append({'direction':'sent','at_ms':P.now_ms(),'type':'FRAME_IN',
            'seq':self.frame_seq,'width':w,'height':h,'reason':reason,'image':image,
            'jpeg_sha256':hashlib.sha256(jpeg).hexdigest()})

    def later(self, at_ms: float, msg: dict):
        async def go():
            await asyncio.sleep(max(0.0, (at_ms - P.now_ms()) / 1000))
            msg["t_ms"] = P.now_ms()
            await self.send(msg)
            self.acks.setdefault((msg['turn'], msg['seg']), {})[msg['state']] = msg['t_ms']
        t = asyncio.create_task(go())
        self.tasks.add(t)
        def finished(task):
            self.tasks.discard(task)
            if not task.cancelled() and task.exception() is not None:
                self.callback_errors.append(type(task.exception()).__name__)
        t.add_done_callback(finished)

    def on_tts(self, m: P.TtsOut):
        key = (m.turn, m.seg)
        self.rates[key] = m.rate
        self.received_samples[key] = self.received_samples.get(key, 0) + len(m.pcm) // 2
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


async def run_case(p: Page, case: dict, mode: str, profile_now: list, inbox: asyncio.Queue,
                   *, audio_source='piper', audio_cache=None, jpeg_quality=80, send_frame=True) -> dict:
    case_started_ms = P.now_ms()
    setup_event_start = len(p.setup_events)
    if profile_now[0] != case["profile"]:
        await p.send({"type": "profile_set", "id": case["profile"]})
        while True:
            m = await asyncio.wait_for(inbox.get(), 10)
            if isinstance(m, dict) and m.get("type") == "profile":
                profile_now[0] = m["id"]
                break
    p.local_image = case.get('image')
    if send_frame:
        jpeg, w, h = jpeg_of(G2 / case["image"], jpeg_quality)
        await p.frame(jpeg, w, h, image=case['image'])
    q = question_text(case, mode, audio_source)
    audio_pin = None
    if audio_source == 'coral':
        pcm, audio_pin = audio_cache[(case['id'], mode)]
    else:
        pcm = await asyncio.to_thread(speak_local, q)  # giữ cadence mic/reader khi Piper tổng hợp.
    await asyncio.sleep(0.5)
    rec = {"id": case["id"], "profile": case["profile"], "mode": mode, "question": q,
           "audio_ms": round(len(pcm) / 32), "expected": case["expected"], "must_include": case["must_include"],
           "stt": None, "answer": None, "notices": [], "frame_requests": 0, "t_send_ms": P.now_ms(),
           'case_started_ms': case_started_ms, 'audio_source': audio_source, 'audio_fixture': audio_pin,
           'image': case['image'], 'frame_seq': p.frame_seq, 'jpeg_quality': jpeg_quality,
           'fixture_setup':case.get('setup'), 'actual_setup':p.snapshot_setup()}
    p.queue += pcm
    committed = False
    turn = None
    deadline = time.monotonic() + 120
    while True:
        m = await asyncio.wait_for(inbox.get(), max(.001, deadline - time.monotonic()))
        if isinstance(m, P.TtsOut):
            continue
        t = m.get("type")
        if t == 'benchmark_connection_closed':
            raise ConnectionError('WebSocket kết thúc trước khi xong lượt')
        elif t == "frame_request":
            rec["frame_requests"] += 1
            if p.frame_available and p.controls['vision'] == 'on' and p.sharing.get('active'):
                await p.send({"type": "frame_unchanged", "id": m["id"], "frame_seq": p.frame_seq, "t_ms": P.now_ms()})
            else:
                await p.send({'type':'frame_unavailable','id':m['id'], 'why':
                    'paused' if p.controls['vision']=='paused' else 'not_sharing'})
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
            rec["notices"].append({k: m.get(k) for k in ("level", "code", "message", "engine", "seg")})
        elif t == "assistant_done" and (turn is None or m.get("turn") == turn):
            rec.update(answer=m.get("text"), model=m.get("model"), with_frame=m.get("with_frame"),
                       interrupted=m.get("interrupted"), timing=m.get("timing") or {},
                       turn=m.get('turn'), sentences_total=m.get('sentences_total'),
                       sentences_played=m.get('sentences_played'), deferred=m.get('deferred'),
                       failed_segs=m.get('failed_segs'), seg_status=m.get('seg_status'),
                       unplayed_segs=m.get('unplayed_segs'), reason=m.get('reason'))
            break
    await asyncio.sleep(0.2)
    if p.tasks:
        await asyncio.wait_for(asyncio.gather(*p.tasks), 120)
    rec['case_finished_ms'] = P.now_ms()
    rec['actual_setup_after'] = p.snapshot_setup()
    rec['setup_events'] = p.setup_events[setup_event_start:]
    rec['received_audio_samples'] = sum(n for (tid, _), n in p.received_samples.items() if tid == turn)
    rec['playback_segments'] = [{'seg': sid, 'samples': n, 'rate': p.rates[(tid, sid)],
                                  'acks': p.acks.get((tid, sid), {})}
                                 for (tid, sid), n in sorted(p.received_samples.items()) if tid == turn]
    tm = rec["timing"]

    def d(a, b):
        return None if tm.get(a) is None or tm.get(b) is None else round(tm[a] - tm[b])
    rec["ms"] = {"speech_end_to_final": d("turn_final_ms", "speech_end_ms"),
                 "final_to_llm_first_text": d("llm_first_text_ms", "turn_final_ms"),
                 "final_to_tts_first_byte": d("tts_first_byte_ms", "turn_final_ms"),
                 "final_to_playback_start": d("playback_start_ms", "turn_final_ms"),
                 "speech_end_to_playback_start": d("playback_start_ms", "speech_end_ms")}
    return rec


@asynccontextmanager
async def page_connection(report, *, controls=None, sharing=None, resume=None):
    """Không gửi resume: mỗi context là phiên mới, chia sẻ một Whisper phía server."""
    async with connect(f"ws://127.0.0.1:{PORT}/ws", origin=f"http://127.0.0.1:{PORT}",
                       max_size=8 * 1024 * 1024) as ws:
        p = Page(ws)
        inbox = asyncio.Queue()
        closing = False
        connection_lost = False
        async def reader():
            nonlocal connection_lost
            try:
                async for raw in ws:
                    m = json.loads(raw) if isinstance(raw, str) else P.decode_tts(raw)
                    if isinstance(m,dict): p.receive_state(m)
                    if isinstance(m, dict) and m.get('type') == 'cost':
                        report.setdefault('cost_events', []).append({'received_at_ms': P.now_ms(),
                            'session_id': p.session_id, 'message': m})
                    if isinstance(m, P.TtsOut):
                        p.on_tts(m)
                    elif m.get('type') == 'tts_end':
                        p.on_tts_end(m)
                    elif m.get('type') == 'tts_stop':
                        for task in list(p.tasks): task.cancel()
                        p.cursor = P.now_ms()
                    elif m.get('type') == 'health' and m.get('ready') is False:
                        report['health_not_ready'].append({'at_ms': P.now_ms(), 'status': m.get('status')})
                    await inbox.put(m)
                if not closing:
                    connection_lost = True
                    report['connection_closed_early'] = True
                    await inbox.put({'type': 'benchmark_connection_closed'})
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                connection_lost = True
                report['connection_closed_early'] = True
                report['reader_error'] = type(exc).__name__
                await inbox.put({'type': 'benchmark_connection_closed'})
        rt = asyncio.create_task(reader())
        mic = None
        connection = None
        try:
            hello={'type': 'hello', 'proto': 1, 'client': 'la-qa-selftest',
                   'controls': controls or {'vision': 'on', 'listen': 'on'},
                   'sharing': sharing if sharing is not None else
                       {'active': True, 'width': 1280, 'height': 720, 'surface': 'window'}}
            if resume is not None: hello['resume']=resume
            await p.send(hello)
            while True:
                m = await asyncio.wait_for(inbox.get(), 10)
                if m.get('type') == 'benchmark_connection_closed':
                    raise ConnectionError('WS đóng trước welcome')
                if m.get('type') == 'welcome':
                    welcome = m
                    break
            if welcome.get('resumed') and resume is None:
                raise RuntimeError('Máy chủ đã resume dù runner yêu cầu phiên mới')
            session_id = welcome.get('session_id')
            if not isinstance(session_id, str) or not session_id:
                raise RuntimeError('Welcome thiếu session_id')
            if resume is not None and (not welcome.get('resumed') or session_id != resume['session_id']):
                raise RuntimeError('L03 phải nối lại đúng phiên còn lịch sử A')
            if session_id in report['session_ids'] and resume is None:
                raise RuntimeError('Máy chủ tái dùng session_id giữa các phiên')
            if session_id not in report['session_ids']: report['session_ids'].append(session_id)
            report.setdefault('connections',[]).append({'session_id':session_id,'resumed':welcome.get('resumed'),
                'controls':welcome.get('controls'), 'sharing_sent':hello['sharing']})
            report['welcome_keys'] = sorted(welcome)
            if welcome.get('session') != 'active':
                await p.send({'type': 'session_start', 'by': 'button',
                              'controls': hello['controls'], 'sharing': hello['sharing']})
            mic = asyncio.create_task(p.mic())
            connection=SimpleNamespace(page=p, inbox=inbox, session_id=session_id,
                profile=[welcome.get('profile', {}).get('id')], stop_on_exit=True, welcome=welcome)
            yield connection
        finally:
            closing = True
            if mic: mic.cancel()
            # VC12: dừng nguồn và chờ hiệu lực trước khi mở session tiếp, không gọi TTS xác nhận.
            if mic and not connection_lost and (connection is None or connection.stop_on_exit):
                try:
                    await p.send({'type': 'session_stop', 'by': 'button'})
                    async with asyncio.timeout(3):
                        while True:
                            m = await inbox.get()
                            if isinstance(m, dict) and m.get('type') == 'session_stop': break
                            if isinstance(m, dict) and m.get('type') == 'benchmark_connection_closed':
                                raise ConnectionError('WS đóng khi đang dừng phiên')
                except Exception as exc:
                    report['cleanup_error'] = type(exc).__name__
            rt.cancel()
            for task in list(p.tasks): task.cancel()
            await asyncio.gather(*([mic] if mic else []), rt, *p.tasks, return_exceptions=True)
            report['microphone_packets_sent'] += p.audio_seq
            report['ack_callback_errors'].extend(p.callback_errors)


async def run_guidance_case(connection, case, mode, report, *, audio_source, audio_cache, admitted,
                            after_prelude=None, jpeg_quality=80):
    """L33: A có một lượt đọc riêng; chỉ B được đưa vào danh sách chấm."""
    prelude = None
    if case.get('previous_image'):
        try:
            prelude = await run_case(connection.page, previous_case(case), 'key', connection.profile,
                                     connection.inbox, audio_source=audio_source, audio_cache=audio_cache,
                                     jpeg_quality=jpeg_quality)
        except (asyncio.TimeoutError, ConnectionError) as exc:
            prelude = {'id': 'previous-image', 'mode': 'key', 'error':
                       'timeout' if isinstance(exc, TimeoutError) else 'connection_closed',
                       'case_finished_ms': P.now_ms()}
        prelude.update(phase='previous_image', scored=False, parent_case=case['id'],
                       session_id=connection.session_id)
        report['prelude_results'].append(prelude)
        if after_prelude is not None and not await after_prelude(prelude):
            return {'id':case['id'], 'mode':mode, 'error':prelude.get('error','shop_run_cap'),
                    'no_target_turn':True}
        if prelude.get('interrupted') or prelude.get('error') or not prelude.get('answer'):
            return {'id': case['id'], 'mode': mode, 'error': 'prelude_failed', 'status': 'UNRUN',
                    'no_target_turn': True, 'scored': False, 'session_id': connection.session_id,
                    'prelude_error': prelude.get('error') or prelude.get('reason') or 'missing_answer'}
        if not admitted():
            return {'id': case['id'], 'mode': mode, 'error': 'budget_after_prelude', 'no_target_turn':True}
    result = await run_case(connection.page, case, mode, connection.profile, connection.inbox,
                            audio_source=audio_source, audio_cache=audio_cache, jpeg_quality=jpeg_quality)
    result.update(session_id=connection.session_id, scored=True,
                  context_prelude_turn=prelude.get('turn') if prelude else None)
    return result


async def main(out: Path, plan: list[tuple[str, str]], *, ledger=LEDGER, max_run_vnd=2000,
               server_revision=None, turn_interval_s=0, min_duration_s=0,
               audio_source='piper', fresh_session_per_case=False, shop_before=None, shop_snapshotter=None,
               jpeg_quality=80, suite='guidance', clock=None, sleeper=None):
    check_jpeg_quality(jpeg_quality)
    if suite not in ('guidance','limits','continuous'):
        raise ValueError('suite cần guidance, limits hoặc continuous')
    allowed = {c['id'] for c in FIXTURES['observation_limits' if suite=='limits' else 'guidance']}
    if not plan or any(cid not in allowed for cid,_ in plan):
        raise ValueError('Ca không thuộc suite đã chọn')
    if suite == 'continuous' and (len(plan)<30 or min_duration_s<600 or turn_interval_s<20
                                  or fresh_session_per_case or audio_source!='coral'):
        raise ValueError('continuous cần ≥30 ca/coral/≥600s/interval≥20s và một phiên')
    monotonic = clock or time.monotonic
    sleep = sleeper or asyncio.sleep
    out = out.resolve()
    if not out.is_relative_to(PROJECT):
        raise ValueError('Report phải nằm trong project')
    out.parent.mkdir(parents=True, exist_ok=True)
    before = spent(ledger)
    if before['total_vnd'] >= 20000:
        raise RuntimeError('Đã chạm trần ngày; không mở lượt trả tiền')
    # Pin hết audio trước khi mở WS, không fallback sang giọng khác khi thiếu fixture.
    audio_cache = preload_audio(plan, audio_source)
    if out.exists():
        raise FileExistsError(out)
    if shop_before is None:
        raise ValueError('Cần shop_usage before đã được cấp phép, không dùng ledger thay tiền thật')
    baseline = json.loads(Path(shop_before).read_text()) if isinstance(shop_before, (str, Path)) else shop_before
    if shop_snapshotter is None:
        from server.voice.spike.shop_usage import snapshot
        shop_snapshotter = lambda: snapshot(ledger_path=ledger)
    guard = ShopGuard(baseline, max_run_vnd, shop_snapshotter)
    with out.open('x') as f:
        f.write('{}\n')
    results = []
    session_start = monotonic()
    connected_start = None
    connected_duration = 0.0
    report = {'schema_version': 6, 'mode': 'controlled_live_fixture', 'acceptance': 'UNASSESSED',
              'device_roundtrip_ms': None, 'playback_simulated': True,
              'server_revision_declared': server_revision,
              'suite':suite,
              'ledger_path': str(ledger), 'ledger_before': before, 'planned_turns': len(plan),
              'max_run_vnd_between_turns': max_run_vnd, 'results': results, 'prelude_results': [],
              'turn_interval_s': turn_interval_s, 'min_duration_s': min_duration_s,
              'audio_source': audio_source, 'fresh_session_per_case': fresh_session_per_case or suite=='limits',
              'jpeg_quality': jpeg_quality,
              'session_ids': [], 'microphone_packets_sent': 0, 'ack_callback_errors': [],
              'cost_events': [],
              'session_started_ms': P.now_ms(),
              'shop_usage_before': guard.before, 'shop_usage_after': guard.current,
              'shop_usage_after_scope': 'after_last_case_or_prelude_before_shutdown',
              'financial_finalization': 'PENDING_POST_SHUTDOWN_SNAPSHOT_AND_DIFF',
              'shop_delta_run_vnd': 0, 'shop_gets_after_cases': 0,
              'health_not_ready': [], 'connection_closed_early': False}

    def checkpoint():
        after = spent(ledger)
        apply_cost_evidence(report)
        report.update(checked_at=subprocess.check_output(['date', '-Is'], text=True).strip(),
                      ledger_after=after, summary=summarize(results, before, after),
                      shop_usage_after=guard.current, shop_delta_run_vnd=guard.delta_vnd,
                      shop_gets_after_cases=guard.calls,
                      connected_s=monotonic()-connected_start if connected_start is not None else connected_duration,
                      session_elapsed_s=monotonic()-session_start)
        if suite == 'continuous':
            executed=sum(not r.get('no_target_turn',False) for r in results)
            successful=sum(not r.get('error') and r.get('status') != 'UNRUN' and
                not r.get('interrupted') and not r.get('dropped') and bool(r.get('answer')) and
                type(r.get('sentences_total')) is int and r['sentences_total'] > 0 and
                r.get('sentences_played') == r['sentences_total'] and
                r.get('seg_status') == ['played'] * r['sentences_total'] for r in results)
            all_ok=(successful == len(plan) and not report.get('stopped') and
                not any(report.get(k) for k in ('connection_closed_early','cleanup_error',
                                                'ack_callback_errors','health_not_ready','reader_error')))
            report['continuity']={'session_count':len(report['session_ids']),
                'connection_count':len(report.get('connections',[])), 'executed_cases':executed,
                'successful_cases':successful, 'all_ok':all_ok,
                'unrun_cases':sum(r.get('status')=='UNRUN' for r in results),
                'elapsed_s':report['connected_s'], 'minimum_cases':30,'minimum_s':600,
                'connection_closed_early':report['connection_closed_early'],
                'one_connection':len(report.get('connections',[]))==1,
                'time_and_count_met':executed>=30 and report['connected_s']>=600}
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    def admitted():
        balance = spent(ledger)
        return (balance['day'] == before['day'] and balance['total_vnd'] < 20000 and
                balance['total_vnd'] - before['total_vnd'] < max_run_vnd and guard.delta_vnd < max_run_vnd)

    async def shop_after(rec):
        ok = await guard.after_case(rec)
        checkpoint()
        return ok

    async def execute(connection, cid, mode):
        if not admitted():
            report['stopped'] = 'budget_or_day_changed'
            return False
        case_before, case_start = spent(ledger), monotonic()
        try:
            if suite == 'limits':
                from bench.limits_selftest import run_limit_case
                rec = await run_limit_case(sys.modules[__name__], CASES[cid], mode, report,
                    audio_source=audio_source,audio_cache=audio_cache,jpeg_quality=jpeg_quality,
                    after_prelude=shop_after,admitted=admitted)
            else:
                rec = await run_guidance_case(connection, CASES[cid], mode, report,
                    audio_source=audio_source, audio_cache=audio_cache, admitted=admitted, after_prelude=shop_after,
                    jpeg_quality=jpeg_quality)
        except (asyncio.TimeoutError, ConnectionError) as exc:
            rec = {'id': cid, 'mode': mode, 'error': 'timeout' if isinstance(exc, TimeoutError)
                   else 'connection_closed', 'case_finished_ms': P.now_ms()}
        if not rec.get('no_target_turn'):
            await shop_after(rec)
        prelude_unrun = (rec.get('status') == 'UNRUN' and rec.get('error') == 'prelude_failed'
                         and rec.get('no_target_turn') is True)
        if rec.get('error') and not prelude_unrun:
            report['stopped'] = rec['error']
            if not report['connection_closed_early']:
                if connection is not None: await connection.page.send({'type': 'interrupt', 'reason': 'button'})
        rec.update(ledger_before=case_before, ledger_after=spent(ledger))
        results.append(rec)
        checkpoint()
        print(json.dumps({k: rec.get(k) for k in ('id','mode','status','ms','failed_segs','deferred','error')},
                         ensure_ascii=False), flush=True)
        if rec.get('error') and not prelude_unrun: return False
        return case_pause_s(monotonic()-case_start, turn_interval_s)

    checkpoint()
    try:
        if suite == 'limits':
            for cid, mode in plan:
                pause=await execute(None,cid,mode)
                if pause is False or report.get('cleanup_error'): break
                await sleep(pause)
        elif fresh_session_per_case:
            for cid, mode in plan:
                if not admitted():
                    report['stopped'] = 'budget_or_day_changed'
                    break
                async with page_connection(report) as connection:
                    pause = await execute(connection, cid, mode)
                checkpoint()
                if pause is False or report.get('cleanup_error'): break
                await sleep(pause)
        else:
            async with page_connection(report) as connection:
                connected_start = monotonic()
                try:
                    for cid, mode in plan:
                        pause = await execute(connection, cid, mode)
                        if pause is False: break
                        await sleep(pause)
                    if len(results) == len(plan) and not report.get('stopped'):
                        await sleep(max(0, min_duration_s-(monotonic()-connected_start)))
                finally:
                    connected_duration = monotonic()-connected_start
                    connected_start = None
        if ((suite == 'limits' or fresh_session_per_case) and
                len(results) == len(plan) and not report.get('stopped')):
            await sleep(max(0, min_duration_s-(monotonic()-session_start)))
    finally:
        # Ledger tại thời điểm này; KHÔNG đợi drain hoặc GET usage sau session_stop.
        # Chốt tiền bằng shop_usage --out after.json SAU shutdown, rồi --diff before after.
        # Drain có thể tiếp tục tới 90 s (L-36); ảnh sau ca cuối chưa phải tiền cuối.
        checkpoint()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('plan', type=parse_plan)
    parser.add_argument('--audio-source', choices=('piper', 'coral'), default='piper')
    parser.add_argument('--fresh-session-per-case', action='store_true')
    parser.add_argument('--jpeg-quality', type=int, default=80, help='Chất lượng JPEG 1..100; A=80, B=90')
    parser.add_argument('--suite', choices=('guidance','limits','continuous'), default='guidance')
    parser.add_argument('--shop-usage-before', type=Path, required=True,
                        help='Snapshot shop trước phiên đã được cấp phép; một GET sau mỗi ca/prelude')
    parser.add_argument('--ledger', type=Path, default=LEDGER)
    parser.add_argument('--max-run-vnd', type=float, default=2000)
    parser.add_argument('--server-revision', help='Hash lead xác nhận cho tiến trình server đang chạy')
    parser.add_argument('--turn-interval-s', type=float, default=0, help='Khoảng tối thiểu từ đầu case tới case kế')
    parser.add_argument('--min-duration-s', type=float, default=0, help='Thời lượng phiên tối thiểu nếu không dừng vì lỗi')
    args = parser.parse_args()
    try:
        check_jpeg_quality(args.jpeg_quality)
    except ValueError as exc:
        parser.error(str(exc))
    if not math.isfinite(args.max_run_vnd) or args.max_run_vnd <= 0:
        parser.error('max-run-vnd phải dương hữu hạn')
    if any(not math.isfinite(v) or v < 0 for v in (args.turn_interval_s, args.min_duration_s)):
        parser.error('Thời gian phải hữu hạn, không âm')
    asyncio.run(main(args.output, args.plan, ledger=args.ledger, max_run_vnd=args.max_run_vnd,
                     server_revision=args.server_revision, turn_interval_s=args.turn_interval_s,
                     min_duration_s=args.min_duration_s,
                     audio_source=args.audio_source, fresh_session_per_case=args.fresh_session_per_case,
                     shop_before=args.shop_usage_before, jpeg_quality=args.jpeg_quality, suite=args.suite))
