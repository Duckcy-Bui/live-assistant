"""Hồi quy helper chờ của test, không model/GPU/API hoặc deadline hiệu năng."""
import asyncio
from types import SimpleNamespace

import pytest

from test_session import Rig
from server.voice.tests.wait_helpers import Signals, completed


def test_signal_before_wait_and_unrelated_notification():
    async def go():
        signals = Signals()
        ready = False
        signals.changed.set()  # Tín hiệu cũ không đồng nghĩa predicate đã đúng.
        task = asyncio.create_task(signals.until(lambda: ready))
        await asyncio.sleep(0)  # Đúng một lượt scheduler, không đoán thời gian hoàn tất.
        assert not task.done()
        ready = True
        signals.changed.set()
        await completed(task)
        await signals.until(lambda: ready)  # Predicate đã đúng không cần tín hiệu mới.
    asyncio.run(go())


def test_drain_done_tasks_does_not_spin_waiting_discard_callback():
    async def go():
        r = Rig()
        async def noop():
            return None
        task = asyncio.create_task(noop())
        await task
        # Cố ý giữ task done trong set, như khoảng trước callback discard chạy.
        r.s = SimpleNamespace(_tasks={task})
        await r.drain()
    asyncio.run(go())


def test_drain_tracks_tasks_spawned_by_pending_task():
    async def go():
        r = Rig()
        r.s = SimpleNamespace(_tasks=set())
        finished = []
        async def child():
            finished.append('child')
        async def parent():
            r.s._tasks.add(asyncio.create_task(child()))
        r.s._tasks.add(asyncio.create_task(parent()))
        await r.drain()
        assert finished == ['child']
    asyncio.run(go())


def test_drain_does_not_hide_task_failure():
    async def go():
        r = Rig()
        async def broken():
            raise RuntimeError('fixture failure')
        r.s = SimpleNamespace(_tasks={asyncio.create_task(broken())})
        with pytest.raises(RuntimeError, match='fixture failure'):
            await r.drain()
    asyncio.run(go())
