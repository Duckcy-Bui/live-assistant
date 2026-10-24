"""Q6 fixes cf3e793d: repeated cancel must wait for real thread; CPU only."""
import asyncio
import contextlib
import json
import threading
from unittest.mock import patch
from server.voice import cap_audio as C, usb_stt as U
from server.voice.config import CableRecordingConfig, VoiceConfig


async def double_cancel_save():
    began, release, finished = threading.Event(), threading.Event(), threading.Event()
    events = []
    class Store:
        closed = False
        def save(self, *args):
            began.set()
            try:
                assert release.wait(5)
                events.append(['thread_resumed_closed', self.closed])
            finally: finished.set()
        def close(self):
            self.closed = True
            events.append(['close_before_thread_finished', not finished.is_set()])
    rc = C.CableRecorder(CableRecordingConfig(enabled=True, owner_q6_approved=True, directory='/fixture-not-opened'))
    rc.store, rc.lock = Store(), asyncio.Lock()
    task = asyncio.create_task(rc.save(None, {}))
    try:
        assert await asyncio.to_thread(began.wait, 2)
        for _ in range(3):
            task.cancel(); await asyncio.sleep(0)
        assert not task.done(), 'save must wait for real thread'
        closing = asyncio.create_task(rc.close())
        await asyncio.sleep(0)
        for _ in range(2):
            closing.cancel(); await asyncio.sleep(0)
        assert not closing.done(), 'close must retain lock until real thread ends'
        release.set()
        with contextlib.suppress(asyncio.CancelledError): await task
        with contextlib.suppress(asyncio.CancelledError): await closing
    finally:
        release.set()
        assert await asyncio.to_thread(finished.wait, 2)
    return events


async def double_cancel_start():
    began, release, finished = threading.Event(), threading.Event(), threading.Event()
    opened, closed = [], []
    class Store:
        def __init__(self, *args, **kw):
            began.set()
            assert release.wait(5)
            opened.append(self); finished.set()
        def close(self): closed.append(self)
    rc = C.CableRecorder(CableRecordingConfig(directory='/fixture-not-opened'))
    with patch.object(C, 'AudioStore', Store):
        task = asyncio.create_task(rc.start())
        try:
            assert await asyncio.to_thread(began.wait, 2)
            for _ in range(3):
                task.cancel(); await asyncio.sleep(0)
            assert not task.done(), 'start must receive late store before returning cancel'
            release.set()
            with contextlib.suppress(asyncio.CancelledError): await task
        finally:
            release.set()
            assert await asyncio.to_thread(finished.wait, 2)
            await asyncio.sleep(0)
    result = {'opened': len(opened), 'closed': len(closed), 'recorder_store': rc.store is not None}
    for store in opened:
        if store not in closed: store.close()  # fixture cleanup after evidence capture
    return result


async def cancelled_usb_start():
    import uvicorn
    entered, release = asyncio.Event(), asyncio.Event()
    calls, running = [], []
    class Recorder:
        async def start(self): calls.append('recorder_start')
        async def close(self): calls.append('recorder_close')
    class Server:
        def __init__(self, config): self.started = False; self.should_exit = False
        async def serve(self):
            running.append(asyncio.current_task()); entered.set(); await release.wait()
    with patch.object(U, 'ensure_token', return_value='fixture'), \
         patch.object(U, 'load_prompts', return_value=({}, 'chung')), \
         patch.object(U, 'CableRecorder', return_value=Recorder()), \
         patch.object(uvicorn, 'Server', Server):
        task = asyncio.create_task(U.start_usb_stt(VoiceConfig()))
        try:
            await asyncio.wait_for(entered.wait(), 2)
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError): await task
            result = {'calls': list(calls), 'server_task_pending': not running[0].done()}
        finally:
            release.set()
            await asyncio.gather(*running, return_exceptions=True)
    return result


async def run():
    result = {'save_double_cancel': await double_cancel_save(),
              'start_double_cancel': await double_cancel_start(),
              'usb_start_cancel': await cancelled_usb_start()}
    assert result['save_double_cancel'] == [['thread_resumed_closed', False], ['close_before_thread_finished', False]]
    assert result['start_double_cancel'] == {'opened': 1, 'closed': 1, 'recorder_store': False}
    assert result['usb_start_cancel'] == {'calls': ['recorder_start', 'recorder_close'], 'server_task_pending': False}
    return result

if __name__ == '__main__':
    print(json.dumps(asyncio.run(run()), indent=2))
