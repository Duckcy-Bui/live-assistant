"""Pipe một chiều: cha đóng/ghi là ngừng admission; không cancel HTTP đang sống."""
import asyncio
import os
import stat


class ParentStop:
    def __init__(self, fd):
        if type(fd) is not int or fd<3 or not stat.S_ISFIFO(os.fstat(fd).st_mode):
            raise ValueError('parent_stop_pipe_required')
        self.fd=fd
        self.stopped=False
        os.set_blocking(fd,False)

    def require(self):
        if not self.stopped:
            try:
                os.read(self.fd,1)  # byte HOẶC EOF: không còn quyền mở request.
            except BlockingIOError:
                return
            except OSError:
                pass  # descriptor mất cũng fail-closed.
            self.stopped=True
        raise ValueError('parent_stop_requested')

    async def watch(self, stop):
        loop=asyncio.get_running_loop()
        ready=asyncio.Event()
        loop.add_reader(self.fd,ready.set)
        try:
            await ready.wait()
            try:self.require()
            except ValueError:await stop()
        finally:
            loop.remove_reader(self.fd)

    def close(self):
        os.close(self.fd)
