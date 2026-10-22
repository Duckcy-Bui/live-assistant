"""Clock timer thủ công cho test offline: tải CPU không làm deadline tự hết."""
import asyncio


class ManualTimers:
    def __init__(self):
        self.now = 0
        self.waiters = []

    def monotonic(self): return self.now

    async def sleep(self, seconds):
        await self._sleep_until(self.now + seconds)

    async def _sleep_until(self, deadline):
        future = asyncio.get_running_loop().create_future()
        self.waiters.append((deadline, future))
        if deadline <= self.now: future.set_result(None)
        try: await future
        finally: self.waiters = [(at, f) for at, f in self.waiters if f is not future]

    def advance(self, seconds):
        self.now += seconds
        for at, future in self.waiters:
            if at <= self.now and not future.done(): future.set_result(None)

    def timeout(self, seconds):
        return _ManualTimeout(self, self.now + seconds)


class _ManualTimeout:
    """Cùng giao diện timeout/reschedule(absolute) với asyncio.Timeout."""
    def __init__(self, timers, deadline):
        self.timers, self.deadline = timers, deadline
        self.expired = False
        self.alarms = []

    async def __aenter__(self):
        self.current = asyncio.current_task()
        self.cancelling = self.current.cancelling()
        self.reschedule(self.deadline)
        return self

    def reschedule(self, deadline):
        if self.expired: raise RuntimeError('Cannot reschedule expired timeout')
        for task in self.alarms: task.cancel()
        self.deadline = deadline
        async def alarm():
            await self.timers._sleep_until(deadline)
            self.expired = True
            self.current.cancel()
        self.alarms.append(asyncio.create_task(alarm()))

    async def __aexit__(self, kind, value, traceback):
        for task in self.alarms: task.cancel()
        await asyncio.gather(*self.alarms, return_exceptions=True)
        if self.expired:
            remaining = self.current.uncancel()
            if kind is asyncio.CancelledError and remaining <= self.cancelling:
                raise TimeoutError from None
