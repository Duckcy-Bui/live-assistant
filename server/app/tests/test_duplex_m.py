"""T5.2 (3): sẵn sàng cho bài đo M1–M4 (docs/spike/full-duplex-plan.md) mà không tốn tiền:
voice THẬT qua bridge (VAD Silero thật), TTS `fixture` (đọc file g2 có sẵn), FakeBrain, full-duplex, có vad_trace_path.
Nói chen bằng giọng mẫu trong lúc fixture đang phát. Không GPU (STT theo kịch bản), không API."""
import asyncio
import json
import shutil
import tempfile
from pathlib import Path

import pytest

pytest.importorskip("faster_whisper")
pytest.importorskip("onnxruntime")
if not shutil.which("ffmpeg"):
    pytest.skip("cần ffmpeg", allow_module_level=True)

from server.app import protocol as P
from server.app.protocol import TtsOut
from server.voice.config import SttConfig, TtsConfig, VoiceConfig
from server.voice.stt import Stt

from .conftest import IDLE_THAT, page, run_server
from .test_voice_that import ScriptedModel, load_pcm16


def test_m1_m4_fixture_full_duplex_noi_chen():
    from server.voice.bridge import make_voice_factory
    giong = load_pcm16("gemini-2.5-flash-preview-tts__Kore__s0.mp3")
    with tempfile.TemporaryDirectory() as tmp:
        trace = Path(tmp) / "duplex.jsonl"
        cfg = VoiceConfig()
        cfg.half_duplex = False
        cfg.vad_trace_path = str(trace)
        cfg.tts = TtsConfig(engine="fixture", timeout_s=5.0)
        vf = make_voice_factory(cfg, load_models=False, stt=lambda: Stt(SttConfig(), model=ScriptedModel()))

        async def t(port):
            async with page(port) as p:
                w = await p.hello(audio_device={"headphones": False})
                assert w["features"]["barge_in"] is True          # cấu hình đo: full-duplex cả khi dùng loa
                await p.send({"type": "text_in", "text": "đọc thử"})
                turn = (await p.until(lambda m: isinstance(m, dict) and m.get("type") == "user_text"))["turn"]
                first = await p.until(lambda m: isinstance(m, TtsOut) and m.turn == turn, timeout=15)
                assert first.rate == 24000
                await p.send({"type": "tts_state", "turn": turn, "seg": first.seg, "state": "start", "t_ms": P.now_ms()})
                await asyncio.sleep(1.0)                          # loa đang đọc file fixture
                t_noi = P.now_ms()
                await p.pcm16(giong[: 16000 * 2 * 2], realtime=True)   # 2 s giọng nói chen
                stop = await p.until_type("tts_stop", turn=turn, timeout=10)
                assert stop["reason"] == "barge_in"
                print(f"\n[đo] bắt đầu nói chen → tts_stop: {stop['t_ms'] - t_noi:.0f} ms (gồm min_speech_ms_while_speaking)")
                await p.send({"type": "tts_state", "turn": turn, "seg": first.seg, "state": "stopped",
                              "played_ms": 1000, "t_ms": P.now_ms()})

        with run_server(speed=1.0, think_s=0.05, voice_factory=vf, features={"barge_in": True}, idle_timeout_s=IDLE_THAT) as (port, _):
            asyncio.run(asyncio.wait_for(t(port), 60))
        rows = [json.loads(x) for x in trace.read_text().splitlines()]
        assert rows, "vad_trace_path không có dòng nào"
        assert not any(k in r for r in rows for k in ("text", "audio", "pcm")), "trace chỉ được có số"
