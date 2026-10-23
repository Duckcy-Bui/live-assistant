"""Review T5.93: fake synth/VAD, không worker/socket/API/GPU."""
import asyncio
import json
import time
from types import SimpleNamespace
from unittest.mock import patch
from server.voice import session as session_mod
from server.voice.bridge import VoiceBridge
from server.voice.config import VoiceConfig, TtsConfig
from server.voice.vad import StreamingVad, VadEvent
from server.voice.tts import vieneu_local as vl
class Hooks:
    def __init__(self):
        self.controls, self.audio, self.events = [], [], []
        self.turn = 100
    async def send_control(self, m): self.controls.append(m)
    async def emit(self, e): self.events.append(e)
    def next_turn(self):
        self.turn += 1
        return self.turn

class BombBudget:
    def __init__(self): self.calls = []
    async def reserve(self, *args):
        self.calls.append('reserve')
        raise AssertionError('preview touched budget.reserve')
    def settle(self, *args):
        self.calls.append('settle')
        raise AssertionError('preview touched budget.settle')
    def mark_unknown(self, *args):
        self.calls.append('mark_unknown')
        raise AssertionError('preview touched budget.mark_unknown')

async def case(resume):
    started, release, closed, audio = [asyncio.Event() for _ in range(4)]
    async def synth(self, text, meta=None):
        started.set()
        try:
            await release.wait()
            yield bytes(4800)
        finally:
            closed.set()
    h = Hooks()
    async def send_audio(chunk):
        h.audio.append(chunk)
        audio.set()
    h.send_audio = send_audio
    with patch.object(vl, 'supervisor_for', return_value=SimpleNamespace(state='ready')), \
         patch.object(vl.VieneuLocalTts, 'synth', synth), \
         patch.object(session_mod, 'StreamingVad', side_effect=lambda cfg, on_prob=None: StreamingVad(cfg, on_prob, model=False)):
        local = vl.VieneuLocalTts(TtsConfig(voice='Mai Anh'))
        budget = BombBudget()
        b = VoiceBridge(h, VoiceConfig(), stt=SimpleNamespace(), engine=local, budget=budget)
        accepted = await b.preview_voice(None, 'Đây là câu nghe thử.')
        assert accepted['voice'] == 'Mai Anh'
        st = b.session.stream
        await asyncio.wait_for(started.wait(), 1)
        initial_state = b.state
        assert (await b.preview_voice(None, 'Một câu khác.'))['code'] == 'busy'
        if resume:
            await b.session._on_vad(VadEvent('speech_start', 0, time.monotonic_ns()))
            before_release = b.state
            release.set()
            await asyncio.wait_for(audio.wait(), 1)
            result = {'case':'speech_start_before_first_byte', 'initial_state':initial_state,
                      'state_before_audio':before_release,'state_after_audio':b.state,
                      'audio_chunks':len(h.audio),
                      'barge_in':[e['barge_in'] for e in h.events if e.get('type')=='user.speech_start']}
        else:
            result = {'case':'interrupt_before_first_byte','initial_state':initial_state}
        await b.on_client({'type':'interrupt'})
        speech = await st.done()
        result.update(cancel_reason=speech.reason, completed=speech.completed, synth_closed=closed.is_set(),
                      cost_events=sum(e.get('type')=='voice.cost' for e in h.events))
        assert speech.reason == 'user_stop' and not speech.completed and closed.is_set()
        assert result['cost_events'] == 0
        assert budget.calls == []
        result['budget_calls'] = budget.calls
        if not resume:
            assert not h.audio
            await asyncio.sleep(0)
            assert (await b.preview_voice(None, 'Lần tiếp.'))['code'] == 'rate_limited'
        await b.close()
        await asyncio.sleep(0)
        return result

async def main():
    print(json.dumps([await case(False), await case(True)], ensure_ascii=False, indent=2))
asyncio.run(main())
