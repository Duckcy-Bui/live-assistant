"""Q12 L-67: config PC3s thật + countdown/final/resume/key bằng CPU giả."""
import asyncio
import json
from pathlib import Path
import socket
import subprocess
import tomllib
from types import SimpleNamespace

import pytest

from server.voice import session as session_module
from server.voice import vad as vad_module
from server.voice.bridge import VoiceBridge
from server.voice.config import VoiceConfig
from server.voice.stt import SttResult
from server.voice.tts import FakeTts

ROOT = Path(__file__).resolve().parents[3]
T0 = 1_800_000_000_000


def test_active_config_3000_and_fallback_default_5000():
    data = tomllib.loads((ROOT / 'config/config.toml').read_text())
    assert data['voice']['end_of_turn_silence_ms'] == 3000
    assert VoiceConfig.from_toml(data).end_of_turn_silence_ms == 3000
    assert VoiceConfig().end_of_turn_silence_ms == 5000
    assert VoiceConfig.from_dict({}).end_of_turn_silence_ms == 5000


@pytest.fixture
def cfg():
    cfg = VoiceConfig.from_toml(tomllib.loads((ROOT / 'config/config.toml').read_text()))
    assert cfg.end_of_turn_silence_ms == 3000
    assert cfg.vad.early_stt_ms == 450
    assert cfg.vad.settle_ms == 700
    assert cfg.vad.stt_hint_ms == 0
    assert cfg.stt.shared_lock is False
    # Không mở trace đang cấu hình cho phiên thật; chỉ giữ sự kiện trong RAM.
    cfg.vad_trace_path = None
    return cfg


@pytest.fixture(autouse=True)
def no_real_backends(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Q12 CPU không được nạp backend hoặc mở mạng')

    class ProbabilityVad(vad_module.StreamingVad):
        def __init__(self, cfg, on_prob=None):
            super().__init__(cfg, on_prob, model=False)

        def prob(self, chunk):
            # PCM tổng hợp: 1 = tiếng, 0 = im. Giữ push/decide/timing nguồn thật.
            return 0.9 if chunk.any() else 0.02

    monkeypatch.setattr(vad_module, '_session', forbidden)
    monkeypatch.setattr(session_module, 'StreamingVad', ProbabilityVad)
    monkeypatch.setattr(session_module, 'Stt', forbidden)
    monkeypatch.setattr(session_module, 'make_engine', forbidden)
    monkeypatch.setattr(socket.socket, 'connect', forbidden)
    monkeypatch.setattr(socket.socket, 'bind', forbidden)


class Rig:
    def __init__(self, cfg):
        self.events, self.controls = [], []
        self.ms = 0
        self.engine = FakeTts()

        async def emit(ev):
            self.events.append(ev)

        async def control(ev):
            self.controls.append(ev)

        async def audio(_):
            raise AssertionError('Không có lượt tổng hợp TTS trong test Q12')

        class SttFake:
            async def transcribe(self, audio, prompt):
                return SttResult('Câu mẫu kiểm thử.', len(audio) * 1000 // 16000,
                                 0, -0.2, 0.0, 1.0)

        self.bridge = VoiceBridge(SimpleNamespace(emit=emit, send_audio=audio, send_control=control),
                                  cfg, stt=SttFake(), engine=self.engine)
        self.session = self.bridge.session

    async def feed(self, frames, voiced=False):
        for _ in range(frames):
            self.ms += 32
            await self.bridge.feed_mic((b'\x01\x00' if voiced else b'\x00\x00') * 512,
                                       T0 + self.ms)
            await asyncio.sleep(0)  # nhường task STT giả, không chờ theo giờ thật

    def ev(self, kind):
        return [e for e in self.events if e['type'] == kind]

    async def close(self):
        tasks = list(self.session._tasks)
        await self.bridge.close()
        await asyncio.gather(*tasks, return_exceptions=True)
        assert self.engine.calls == []


@pytest.mark.parametrize('endpoint,quiet_frames,final_gap', [(3000, 94, 3008), (5000, 157, 5024)])
def test_pending_and_turn_final(cfg, endpoint, quiet_frames, final_gap):
    async def go():
        cfg.end_of_turn_silence_ms = endpoint
        r = Rig(cfg)
        try:
            assert r.session.vad.cfg.end_silence_ms == endpoint
            await r.feed(10)
            await r.feed(32, True)
            voice_end = T0 + r.ms
            await r.feed(quiet_frames - 1)
            assert not r.ev('user.utterance')
            await r.feed(1)
            u, = r.ev('user.utterance')
            p, = r.ev('user.turn_pending')
            wire, = [m for m in r.controls if m['type'] == 'turn_pending']
            assert wire == dict(type='turn_pending', turn=p['turn'],
                                remaining_ms=endpoint - 450, deadline_ms=p['deadline_ms'])
            assert u['commit_by'] == 'silence'
            assert u['speech_end_ms'] == voice_end
            assert u['turn_final_ms'] - voice_end == final_gap
            # Pause 450ms quantize thành 480ms; deadline dự kiến lệch final < 1 khối.
            assert 0 <= p['deadline_ms'] - u['turn_final_ms'] < 32
            if endpoint == 3000:
                final, = [m for m in r.controls if m['type'] == 'user_text' and m['final']]
                subprocess.run(['node', str(Path(__file__).with_name('q12_countdown_probe.mjs'))],
                               input=json.dumps({'pending': wire, 'final': final}), text=True, capture_output=True,
                               check=True, timeout=15)
        finally:
            await r.close()
    asyncio.run(go())


def test_resume_cancels_old_countdown_and_restarts_3000(cfg):
    async def go():
        r = Rig(cfg)
        try:
            await r.feed(10)
            await r.feed(32, True)
            await r.feed(62)  # 1984ms < 3000ms: vẫn được nói tiếp
            await r.feed(16, True)
            resumed_end = T0 + r.ms
            assert len(r.ev('user.speech_resume')) == 1
            clear, = [m for m in r.controls if m['type'] == 'turn_pending' and m['remaining_ms'] is None]
            assert clear['deadline_ms'] is None
            await r.feed(93)
            assert not r.ev('user.utterance')
            await r.feed(1)
            u, = r.ev('user.utterance')
            assert u['speech_end_ms'] == resumed_end
            assert u['turn_final_ms'] - resumed_end == 3008
            assert len(r.ev('user.turn_pending')) == 2
        finally:
            await r.close()
    asyncio.run(go())


def test_key_still_bypasses_3000(cfg):
    async def go():
        r = Rig(cfg)
        try:
            await r.feed(10)
            await r.feed(32, True)
            await r.feed(15)  # pause 480ms, chưa đủ endpoint
            await r.session.on_client({'type': 'turn_commit', 'by': 'key'})
            u, = r.ev('user.utterance')
            assert u['commit_by'] == 'key'
            assert u['turn_final_ms'] - u['speech_end_ms'] == 480
            await r.feed(94)
            assert len(r.ev('user.utterance')) == 1
        finally:
            await r.close()
    asyncio.run(go())
