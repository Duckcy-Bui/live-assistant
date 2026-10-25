"""Chờ fixture CPU theo tín hiệu; 15s chỉ là hạn chống treo, không phải ngưỡng sản phẩm."""
import asyncio

TEST_WAIT_S = 15.0  # Có thread/worker giả và fsync; 1–5s dễ hết hạn khi máy bận.


class Signals:
    def __init__(self):
        self.changed = asyncio.Event()

    async def until(self, predicate):
        # Một deadline cho cả vòng, không gia hạn mỗi khi có sự kiện không liên quan.
        async with asyncio.timeout(TEST_WAIT_S):
            while not predicate():
                self.changed.clear()
                if not predicate():
                    await self.changed.wait()


async def completed(awaitable):
    """Chờ kết quả task thật; shield để deadline test không tự hủy đối tượng đang quan sát."""
    return await asyncio.wait_for(asyncio.shield(awaitable), TEST_WAIT_S)
