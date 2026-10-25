"""Probe explicit trên main ghim: không collect mặc định, không sửa peer."""
import asyncio
import os
from pathlib import Path
import time
import unittest

import pytest
from server.brain import test_frame_hint as frames

ROOT=Path(os.environ['QA_L63_PEER_ROOT'])
assert Path(frames.__file__).resolve()==ROOT/'server/brain/test_frame_hint.py'
NAMES=('test_no_ack_or_paused_vision_drops_hint_and_previous_baseline',
       'test_other_profile_and_disconnect_do_not_reuse_baseline')
RESULTS=[]


@pytest.mark.parametrize('repeat',range(20))
@pytest.mark.parametrize('name',NAMES)
def test_original_frame_hint(repeat,name):
    case=frames.FrameHintTests(name)
    started=time.monotonic()
    result=unittest.TestResult()
    case.run(result)
    row=dict(repeat=repeat,name=name,seconds=time.monotonic()-started,
             errors=len(result.errors),failures=len(result.failures))
    RESULTS.append(row)
    assert result.wasSuccessful(), '\n'.join(t for c,t in result.errors+result.failures)


class CompletionFixture(frames.FrameHintTests):
    """Đề xuất: clock nghiệp vụ ManualTimers đã có, không delay provider giả 1ms.

    10s ngoài cùng chỉ báo test treo, không là deadline nghiệp vụ/độ trễ đạt.
    """
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.provider.release.set()

    async def final(self,partial):
        event={**partial,'type':'user.utterance','from_partial_revision':partial['revision'],
               'turn_final_ms':time.time()*1000}
        await self.brain.on_voice_event(event)
        draft=self.brain.draft
        async with asyncio.timeout(10):
            await asyncio.shield(draft.task)
            pending=[s.tts for s in self.voice.streams if s.turn==event['turn'] and s.tts]
            if pending:await asyncio.gather(*pending)
        return event


# unittest class phải không được pytest tự collect; chỉ chạy các case gốc explicit.
CompletionFixture.__test__=False


@pytest.mark.parametrize('repeat',range(5))
@pytest.mark.parametrize('name',[n for n in dir(frames.FrameHintTests) if n.startswith('test_')])
def test_completion_proposal(repeat,name):
    case=CompletionFixture(name)
    result=unittest.TestResult()
    case.run(result)
    assert result.wasSuccessful(), '\n'.join(t for c,t in result.errors+result.failures)


def teardown_module():
    import json
    destination=os.environ.get('QA_FRAME_RESULTS')
    if destination:Path(destination).write_text(json.dumps(RESULTS,indent=2)+'\n')
