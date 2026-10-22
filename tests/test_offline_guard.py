import subprocess
import sys

from bench.run_g2_checks import OFFLINE_GUARD


def test_guard_rejects_external_connect_before_network_attempt():
    script = OFFLINE_GUARD + '''
import socket
sock=socket.socket()
try:
    sock.connect(("192.0.2.1",443))
except RuntimeError as error:
    assert str(error)=="offline_check_requires_loopback"
    print("blocked")
finally:
    sock.close()
'''
    process = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=5)
    assert process.returncode == 0 and process.stdout.strip() == "blocked"


def test_guard_allows_ephemeral_localhost_listener_and_closes_it():
    script = OFFLINE_GUARD + '''
import socket
with socket.socket() as sock:
    sock.bind(("127.0.0.1",0))
    print("local-only")
'''
    process = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=5)
    assert process.returncode == 0 and process.stdout.strip() == "local-only"
