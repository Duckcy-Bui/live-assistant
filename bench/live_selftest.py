"""la-lead T4.6: tự nói thử bản thật, lớp "live có kiểm soát" của tests/G2-TEST-PLAN.md.

Chỉ dùng fixture G2 (ảnh tự tạo + câu hỏi trong cases.json). Câu hỏi được đọc bằng Piper chạy trong máy.
Máy chủ thật phải đang chạy ở 127.0.0.1:8770 (Whisper thật, brain thật qua ShopAIKey, TTS thật).
Script đóng vai trang: gửi micro liên tục 20 ms/gói, trả frame_unchanged, báo tts_state như loa phát thật
(không có loa thật nên device_roundtrip = 0). Script không đọc key.

  .venv/bin/python -I bench/live_selftest.py bench/results/<file-moi>.json C01:key,C02:silence,C03:think

Chế độ: key = bấm Enter khi có turn_pending; silence = chờ đủ 5 s; think = thêm "Nghĩ kỹ:" và bấm Enter.
Tốn tiền thật (~10–40đ/lượt). la-lead viết cho T4.6; la-qa sở hữu từ 22/10 20:32.
"""
import asyncio
import io
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from websockets.asyncio.client import connect  # noqa: E402

from server.app import protocol as P  # noqa: E402
from server.brain.ledger import BudgetLedger  # noqa: E402

PORT = 8770
G2 = ROOT / "tests/fixtures/g2"
CASES = {c["id"]: c for c in json.loads((G2 / "cases.json").read_text())["guidance"]}
PIPER = str(ROOT / ".venv/bin/piper")
VOICE = Path.home() / ".cache/piper/vi_VN-vais1000-medium.onnx"
LEDGER = ROOT / "server/brain/runtime-data/ledger.sqlite3"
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


def spent() -> dict:
    s = BudgetLedger(LEDGER, cap_vnd=20000).snapshot()
    return {"total_vnd": s["total_vnd"], "unknown_vnd": s["unknown_vnd"]}


class Page:
    def __init__(self, ws):
        self.ws = ws
        self.queue = bytearray()
        self.audio_seq = 0
        self.frame_seq = -1
        self.cursor = 0.0  # giờ (ms) loa giả phát xong câu đang xếp hàng
        self.seg_start: dict = {}
        self.tasks: set = set()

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
        if key not in self.seg_start:
            start = max(P.now_ms(), self.cursor)
            self.seg_start[key] = start
            self.cursor = start + 10 ** 9  # chưa biết độ dài: câu sau chờ tts_end
            self.later(start, {"type": "tts_state", "turn": m.turn, "seg": m.seg, "state": "start",
                               "output_latency_ms": 0.0, "base_latency_ms": 0.0})

    def on_tts_end(self, m: dict):
        key = (m["turn"], m["seg"])
        start = self.seg_start.get(key, P.now_ms())
        played = m["samples"] * 1000 / 24000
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
    pcm = speak_local(q)
    await asyncio.sleep(0.5)
    rec = {"id": case["id"], "profile": case["profile"], "mode": mode, "question": q,
           "audio_ms": round(len(pcm) / 32), "expected": case["expected"], "must_include": case["must_include"],
           "stt": None, "answer": None, "notices": [], "frame_requests": 0, "t_send_ms": P.now_ms()}
    p.queue += pcm
    committed = False
    turn = None
    while True:
        m = await asyncio.wait_for(inbox.get(), 60)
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
                       interrupted=m.get("interrupted"), timing=m.get("timing") or {})
            break
    await asyncio.sleep(0.2)
    while p.tasks:
        await asyncio.sleep(0.1)
    tm = rec["timing"]

    def d(a, b):
        return None if tm.get(a) is None or tm.get(b) is None else round(tm[a] - tm[b])
    rec["ms"] = {"speech_end_to_final": d("turn_final_ms", "speech_end_ms"),
                 "final_to_llm_first_text": d("llm_first_text_ms", "turn_final_ms"),
                 "final_to_tts_first_byte": d("tts_first_byte_ms", "turn_final_ms"),
                 "final_to_playback_start": d("playback_start_ms", "turn_final_ms"),
                 "speech_end_to_playback_start": d("playback_start_ms", "speech_end_ms")}
    return rec


async def main(out: Path, plan: list[tuple[str, str]]):
    before = spent()
    results = []
    async with connect(f"ws://127.0.0.1:{PORT}/ws", origin=f"http://127.0.0.1:{PORT}",
                       max_size=8 * 1024 * 1024) as ws:
        p = Page(ws)
        await p.send({"type": "hello", "proto": 1, "client": "la-lead-selftest",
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
        for cid, mode in plan:
            try:
                rec = await run_case(p, CASES[cid], mode, profile_now, inbox)
            except asyncio.TimeoutError:
                rec = {"id": cid, "mode": mode, "error": "timeout"}
            results.append(rec)
            print(json.dumps({k: rec.get(k) for k in ("id", "mode", "stt", "model", "with_frame", "ms")},
                             ensure_ascii=False), flush=True)
            await asyncio.sleep(1.5)
        mic.cancel()
        rt.cancel()
    after = spent()
    out.write_text(json.dumps({"checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                               "welcome_keys": sorted(welcome), "ledger_before": before, "ledger_after": after,
                               "results": results}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    plan = [tuple(x.split(":")) for x in sys.argv[2].split(",")]
    asyncio.run(main(Path(sys.argv[1]), plan))
