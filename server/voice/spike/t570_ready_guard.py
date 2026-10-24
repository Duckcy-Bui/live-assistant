"""Audit cho helper readiness 0đ và worker con; không dùng cho full T5.70."""
import os
from pathlib import Path
import socket
import sys


def forbidden(event, args, runtime):
    if event in {'socket.getaddrinfo', 'socket.gethostbyname', 'socket.gethostbyaddr',
                 'socket.sendto', 'socket.sendmsg', 'sqlite3.connect'}:
        return True
    if event == 'socket.__new__':
        return args[1] not in (socket.AF_UNIX,)
    if event in {'socket.connect', 'socket.bind'}:
        sock, address = args
        return (sock.family != socket.AF_UNIX or not isinstance(address, str) or
                not Path(address).resolve().is_relative_to(runtime))
    if event == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)):
        p = Path(os.fsdecode(args[0])).resolve()
        private = Path.home()/'.config/shopaikey'
        main_data = Path('/home/duckcy/work/live-assistant/data')
        return p == private or private in p.parents or p == main_data or main_data in p.parents
    return False


def install(runtime):
    runtime = Path(runtime).resolve()
    def hook(event, args):
        if forbidden(event, args, runtime):
            # Chỉ mã sự kiện, không path/key/chữ hoặc exception message.
            fd = os.open(runtime/f'denied-{os.getpid()}.log', os.O_CREAT|os.O_WRONLY|os.O_APPEND, 0o600)
            try:
                os.write(fd, (event+'\n').encode())
            finally:
                os.close(fd)
            raise PermissionError('readiness_offline_io_forbidden')
    sys.addaudithook(hook)
