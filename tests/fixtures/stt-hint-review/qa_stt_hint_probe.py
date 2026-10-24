"""Hai ca CPU thuần: replay VAD và coroutine STT giả; không model/âm/network/key."""
import asyncio
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT=Path(os.environ['QA_STT_HINT_ROOT']).resolve();sys.path.insert(0,str(ROOT))
from server.voice.config import VadConfig
from server.voice.vad import StreamingVad
from server.voice.session import VoiceSession


class QaSttHintReview(unittest.IsolatedAsyncioTestCase):
    async def test_parent_cancel_does_not_restart_stt_or_emit_preview(self):
        calls=[];events=[]
        async def transcribe(*args):calls.append(True);return SimpleNamespace(rejected=None,text='Câu fixture.')
        async def emit(event):events.append(event)
        session=SimpleNamespace(_stt=transcribe,prompt='fixture',utt_id=1,resumed_after=0,utt_turn=1,
                                _strip_commit_word=lambda _:None,vad=SimpleNamespace(in_speech=True),emit=emit)
        hint=asyncio.create_task(asyncio.Event().wait())
        early=asyncio.create_task(VoiceSession._early_stt(session,1,1,None,0,hint))
        await asyncio.sleep(0)
        early.cancel()
        try:await early
        except asyncio.CancelledError:pass
        self.assertFalse(calls,'Hủy task cha không được chạy STT dự phòng mới')
        self.assertFalse(events,'Hủy không được phát preview mới')
        self.assertTrue(early.cancelled())
    async def test_negative_hint_is_rejected_or_does_not_fire_during_continuous_voice(self):
        try:v=StreamingVad(VadConfig(stt_hint_ms=-1,end_silence_ms=5000),model=False)
        except (ValueError,TypeError):return
        events=[e for _ in range(40) if (e:=v.replay(.9)) is not None]
        hints=[e for e in events if e.kind=='speech_hint']
        self.assertEqual(len(hints),0,'Không có khối im nào nhưng hint âm phát liên tục')

if __name__=='__main__':unittest.main()
