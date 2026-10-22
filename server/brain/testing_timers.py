"""Clock timer thủ công cho test offline: tải CPU không làm deadline tự hết."""
import asyncio
from contextlib import asynccontextmanager


class ManualTimers:
    def __init__(self):
        self.now = 0
        self.waiters = []

    async def sleep(self, seconds):
        future = asyncio.get_running_loop().create_future()
        self.waiters.append((self.now + seconds, future))
        try: await future
        finally: self.waiters = [(at, f) for at, f in self.waiters if f is not future]

    def advance(self, seconds):
        self.now += seconds
        for at, future in self.waiters:
            if at <= self.now and not future.done(): future.set_result(None)

    @asynccontextmanager
    async def timeout(self, seconds):
        current = asyncio.current_task()
        expired = False
        async def alarm():
            nonlocal expired
            await self.sleep(seconds)
            expired = True
            current.cancel()
        task = asyncio.create_task(alarm())
        try:
            yield
        except asyncio.CancelledError:
            if expired:
                current.uncancel()
                raise TimeoutError from None
            raise
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
