"""Tích hợp: voice THẬT qua server/voice/bridge.py (VAD Silero thật trên fixture giọng TTS, STT theo kịch bản,
TTS giả) ↔ /ws ↔ brain giả. Chốt lượt bằng turn_commit (L-17), không chờ 5 s.
Không GPU, không gọi API. Bỏ qua nếu thiếu faster-whisper/onnxruntime hoặc ffmpeg."""
import asyncio
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("faster_whisper")
pytest.importorskip("onnxruntime")
if not shutil.which("ffmpeg"):
    pytest.skip("cần ffmpeg", allow_module_level=True)

from server.app import protocol as P
from server.app.protocol import TtsOut
from server.voice.config import SttConfig, TtsConfig, VoiceConfig
from server.voice.session import VoiceSession
from server.voice.stt import Stt
from server.voice.tts import FakeTts

from .conftest import IDLE_THAT, page, run_server

FIX = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "tts"
CAU = "Bạn mở file README rồi chạy lệnh npm install nhé."


class ScriptedModel:
    def transcribe(self, audio, **kw):
        seg = SimpleNamespace(text=CAU, start=0.0, end=len(audio) / 16000, avg_logprob=-0.2,
                              no_speech_prob=0.0, compression_ratio=1.0)
        return iter([seg]), None


def voice_that():
    from server.voice.bridge import make_voice_factory
    cfg = VoiceConfig()
    cfg.tts = TtsConfig(engine="fake", timeout_s=1.0)
    return make_voice_factory(cfg, load_models=False, stt=lambda: Stt(SttConfig(), model=ScriptedModel()),
                              engine=lambda: FakeTts(ms_per_char=30))


def load_pcm16(name: str) -> bytes:
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(FIX / name), "-f", "s16le", "-ac", "1",
                           "-ar", "16000", "-"], check=True, capture_output=True).stdout


def test_voice_session_that_qua_ws():
    giong = load_pcm16("gemini-2.5-flash-preview-tts__Kore__s0.mp3")

    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.frame(reason=1)                          # trang gửi khung đầu khi bắt đầu chia sẻ
            await p.pcm16(giong, realtime=True)
            await p.pcm16(b"\x00\x00" * 16000, realtime=True)   # 1 s im lặng: lượt đang chờ (cửa sổ 5 s)
            fr = await p.until_type("frame_request", timeout=10)   # lúc bắt đầu nói (L-03)
            await p.frame(reason=5, req_id=fr["id"])
            pend = await p.until(lambda m: isinstance(m, dict) and m.get("type") == "turn_pending" and m["remaining_ms"])
            assert pend["deadline_ms"] > P.now_ms()
            await p.send({"type": "turn_commit", "by": "key", "t_ms": P.now_ms()})   # bấm Enter: gửi ngay
            final = await p.until_type("user_text", final=True, timeout=10)
            assert final["text"] == CAU
            turn = final["turn"]
            # trang ack phát tiếng như thật
            done, da_bao = None, set()
            while done is None:
                m = await p.recv(10)
                if isinstance(m, TtsOut) and (m.turn, m.seg) not in da_bao:   # như trang: báo start khi đã có âm thanh
                    da_bao.add((m.turn, m.seg))
                    await p.send({"type": "tts_state", "turn": m.turn, "seg": m.seg, "state": "start",
                                  "t_ms": P.now_ms(), "output_latency_ms": 40.0})
                elif isinstance(m, dict) and m.get("type") == "tts_end":
                    await p.send({"type": "tts_state", "turn": m["turn"], "seg": m["seg"], "state": "end",
                                  "played_ms": 100, "t_ms": P.now_ms()})
                elif isinstance(m, dict) and m.get("type") == "assistant_done":
                    done = m
            assert done["turn"] == turn and done["with_frame"] is True and done["interrupted"] is False
            tm = done["timing"]
            assert all(tm[k] is not None for k in ("speech_end_ms", "turn_final_ms", "llm_first_text_ms",
                                                   "tts_first_byte_ms", "playback_start_ms", "output_latency_ms"))
            # turn_final_ms theo đồng hồ âm thanh của gói AUDIO_IN, có thể đi trước giờ máy chủ < 1 gói (20 ms)
            assert tm["speech_end_ms"] < tm["turn_final_ms"] <= tm["tts_first_byte_ms"] + 20
            assert tm["tts_first_byte_ms"] <= tm["playback_start_ms"]
            assert tm["turn_final_ms"] - tm["speech_end_ms"] < 2500   # chốt bằng phím, không chờ 5 s
            assert any(isinstance(m, TtsOut) and m.turn == turn and m.rate == 24000 for m in p.got)
            print(f"\n[đo] turn_final − speech_end = {tm['turn_final_ms'] - tm['speech_end_ms']:.0f} ms; "
                  f"playback_start − turn_final = {tm['playback_start_ms'] - tm['turn_final_ms']:.0f} ms (brain/TTS giả)")
    # T4.87: client test không ping; khi máy bận, STT/brain/TTS thật có thể im quá 3 s → dùng ngưỡng idle như bản chạy thật
    with run_server(speed=1.0, think_s=0.05, voice_factory=voice_that(), idle_timeout_s=IDLE_THAT) as (port, _):
        asyncio.run(asyncio.wait_for(t(port), 40))
