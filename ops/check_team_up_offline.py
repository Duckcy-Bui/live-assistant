"""Chạy test phục hồi với chốt cấm Herdr/subprocess/mạng thật."""
from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch


def main():
    ops = Path(__file__).resolve().parent
    sys.path.insert(0, str(ops))
    suite = unittest.defaultTestLoader.discover(str(ops), pattern='test_team_up*.py')
    from test_team_up import t
    def denied(*args, **kwargs):
        raise AssertionError('T4.90b: test không được gọi Herdr/process/mạng thật')
    # Những test parser lsof/notify tự inject subprocess giả trong phạm vi test.
    with patch.object(t.Herdr, 'call', denied), patch.object(t.Herdr, 'read', denied), \
         patch.object(t.Herdr, 'visible', denied), patch.object(t.Herdr, 'server_ready', denied), \
         patch.object(t.subprocess, 'run', denied), patch.object(t.subprocess, 'check_output', denied), \
         patch.object(socket.socket, 'connect', denied):
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
