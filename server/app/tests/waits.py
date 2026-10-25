"""T5.84b: watchdog cho test offline dưới tải, không phải mốc hiệu năng sản phẩm.

Ưu tiên Task/Event/message thật. Khi trạng thái thuộc loop server khác, chỉ poll
điều kiện với deadline30s; không coi đã ngủ một khoảng là công việc đã xong.
"""
import asyncio

WAIT_S = 30.0


async def wait_until(predicate, *, timeout=WAIT_S, why="trạng thái chưa sẵn sàng"):
    async def poll():
        while not predicate():
            await asyncio.sleep(0.01)
    try:
        await asyncio.wait_for(poll(), timeout)
    except TimeoutError as exc:
        raise AssertionError(why) from exc


class Messages(list):
    """Thông báo append trong cùng event loop; waiter mới cho mỗi asyncio.run."""
    def __init__(self):
        super().__init__()
        self._waiters = set()

    def append(self, value):
        super().append(value)
        for event in tuple(self._waiters):
            event.set()

    async def until(self, predicate):
        event = asyncio.Event()
        self._waiters.add(event)
        async def ready():
            while not predicate():
                await event.wait()
                event.clear()
        try:
            await asyncio.wait_for(ready(), WAIT_S)
        finally:
            self._waiters.remove(event)
