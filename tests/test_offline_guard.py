from server.app.tests.waits import WAIT_S
import subprocess
import sys
import os

import pytest

from bench.run_g2_checks import OFFLINE_GUARD


@pytest.mark.parametrize('name', ['key', 'live-assistant.key'])
@pytest.mark.parametrize('operation', ['builtin', 'bytes', 'pathlib', 'os_open', 'symlink'])
def test_guard_blocks_both_keys_before_read(tmp_path, name, operation):
    # HOME giả trong thư mục test: tuyệt đối không mở key thật để kiểm guard.
    directory = tmp_path / '.config/shopaikey'
    directory.mkdir(parents=True)
    target = directory / name
    target.write_text('fixture-not-a-key')
    alias = tmp_path / 'alias'
    alias.symlink_to(target)
    expressions = {
        'builtin': f'open({str(target)!r})',
        'bytes': f'open({os.fsencode(target)!r})',
        'pathlib': f'Path({str(target)!r}).read_text()',
        'os_open': f'os.open({str(target)!r}, os.O_RDONLY)',
        'symlink': f'open({str(alias)!r})',
    }
    script = OFFLINE_GUARD + f'''
from pathlib import Path
try:
    {expressions[operation]}
except RuntimeError as error:
    assert str(error) == "offline_check_forbids_real_key"
    print("blocked-before-read")
else:
    raise SystemExit("guard_failed")
'''
    process = subprocess.run([sys.executable, '-c', script], env=dict(os.environ, HOME=str(tmp_path)),
                             capture_output=True, text=True, timeout=WAIT_S)
    assert process.returncode == 0 and process.stdout.strip() == 'blocked-before-read'


def test_guard_still_allows_fixture_file(tmp_path):
    fixture = tmp_path / 'fixture.txt'
    fixture.write_text('fixture-only')
    script = OFFLINE_GUARD + f'\nassert open({str(fixture)!r}).read() == "fixture-only"\n'
    process = subprocess.run([sys.executable, '-c', script], env=dict(os.environ, HOME=str(tmp_path)),
                             capture_output=True, text=True, timeout=WAIT_S)
    assert process.returncode == 0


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
    process = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=WAIT_S)
    assert process.returncode == 0 and process.stdout.strip() == "blocked"


def test_guard_allows_ephemeral_localhost_listener_and_closes_it():
    script = OFFLINE_GUARD + '''
import socket
with socket.socket() as sock:
    sock.bind(("127.0.0.1",0))
    print("local-only")
'''
    process = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=WAIT_S)
    assert process.returncode == 0 and process.stdout.strip() == "local-only"
