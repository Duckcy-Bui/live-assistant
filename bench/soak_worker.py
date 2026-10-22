"""Bọc worker VieNeu bằng chốt mạng loopback; chỉ được dùng bởi soak đã cấp GPU."""
from pathlib import Path
import runpy
import sys

from soak_server import loopback_only


def main():
    expected = Path(__file__).resolve().parents[1] / 'server/voice/vieneu_worker.py'
    if len(sys.argv) < 2 or Path(sys.argv[1]).resolve() != expected:
        raise SystemExit('Soak wrapper chỉ được mở worker VieNeu của cây hiện tại')
    sys.addaudithook(loopback_only)
    sys.argv = sys.argv[1:]
    runpy.run_path(str(expected), run_name='__main__')


if __name__ == '__main__':
    main()
