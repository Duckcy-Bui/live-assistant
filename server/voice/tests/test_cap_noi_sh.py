"""Test CPU android/tools/cap-noi.sh với adb GIẢ và curl GIẢ (QA review 31ed61d, lead 11:22/11:30): chỉ reverse tcp:8771,
LA_STT_PORT khác 8771 thì thoát lỗi trước mọi lệnh adb, token qua stdin không lộ ra đối số hay output. Không bind cổng
thật nào (không đụng máy chủ/smoke đang chạy), không dùng máy thật, token giả. Mỗi ca có timeout 2 s."""
import os
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / 'android/tools/cap-noi.sh'
TOKEN = 'token-gia-' + 'x' * 30

CURL_GIA = r'''#!/bin/bash
# curl giả: ghi URL, in mã HTTP theo CURL_MA (000 = máy chủ chưa mở)
echo "CURL ${@: -1}" >> "$ADB_LOG"
printf '%s' "${CURL_MA:-404}"
'''

ADB_GIA = r'''#!/bin/bash
# adb giả: ghi đối số (và stdin của 'shell') vào log
echo "ARGS $*" >> "$ADB_LOG"
case "$1" in
  devices) printf 'List of devices attached\n'; [ "${ADB_SO_MAY:-1}" -ge 1 ] && printf 'R7AY70F3DPT\tdevice\n'; exit 0;;
  shell) if [ ! -t 0 ]; then echo "STDIN $(cat)" >> "$ADB_LOG"; fi; exit 0;;
  *) exit 0;;
esac
'''


@pytest.fixture
def moi(tmp_path):
    sdk = tmp_path / 'sdk' / 'platform-tools'
    sdk.mkdir(parents=True)
    adb = sdk / 'adb'
    adb.write_text(ADB_GIA)
    adb.chmod(0o755)
    bin_gia = tmp_path / 'bin'
    bin_gia.mkdir()
    (bin_gia / 'curl').write_text(CURL_GIA)
    (bin_gia / 'curl').chmod(0o755)
    tok = tmp_path / 'tok'
    tok.write_text(TOKEN + '\n')
    tok.chmod(0o600)
    log = tmp_path / 'adb.log'

    def chay(*args, so_may=1, port=None, tok_path=tok, curl_ma='404'):
        env = {'PATH': f"{bin_gia}:{os.environ['PATH']}", 'CURL_MA': curl_ma, 'HOME': str(tmp_path), 'ANDROID_HOME': str(tmp_path / 'sdk'),
               'ADB_LOG': str(log), 'ADB_SO_MAY': str(so_may), 'LA_STT_TOKEN': str(tok_path)}
        if port is not None:
            env['LA_STT_PORT'] = port
        r = subprocess.run(['bash', str(SCRIPT), *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=2)
        return r, (log.read_text() if log.exists() else '')
    chay.tok = tok
    return chay


@pytest.mark.parametrize('port', ['8770', '9999', '0', 'abc'])
def test_cong_khac_8771_bi_tu_choi_truoc_moi_lenh_adb(moi, port):
    for args in ((), ('go',)):
        r, log = moi(*args, port=port)
        assert r.returncode != 0 and 'chỉ dùng cổng 8771' in r.stderr
        assert log == '', 'không được gọi adb'


def test_noi_chi_reverse_8771_token_qua_stdin(moi):
    for port in (None, '8771', ''):
        r, log = moi(port=port)
        assert r.returncode == 0, r.stdout + r.stderr
        args = [l for l in log.splitlines() if l.startswith('ARGS ')]
        assert 'ARGS reverse tcp:8771 tcp:8771' in args
        assert 'CURL http://127.0.0.1:8771/stt' in log
        assert not any('8770' in a for a in args)
        assert f'STDIN {TOKEN}' in log, 'token đi qua stdin'
        assert all(TOKEN not in a for a in args), 'token không nằm trong đối số'
        assert TOKEN not in r.stdout + r.stderr
        (moi.tok.parent / 'adb.log').unlink()


def test_go_go_chi_8771(moi):
    r, log = moi('go')
    assert r.returncode == 0
    assert 'ARGS reverse --remove tcp:8771' in log and 'rm -f files/stt-usb.token' in log
    assert '8770' not in log


def test_dieu_kien_truoc_khi_reverse(moi, tmp_path):
    r, log = moi(so_may=0)
    assert r.returncode == 1 and 'reverse' not in log
    moi.tok.chmod(0o644)
    r, log = moi()
    assert r.returncode == 1 and 'quyền 600' in r.stdout and 'reverse' not in log
    moi.tok.chmod(0o600)
    r, _ = moi('la')
    assert r.returncode == 2


def test_may_chu_chua_mo_stt_thi_khong_reverse(moi):
    r, log = moi(curl_ma='000')
    assert r.returncode == 1 and 'chưa mở /stt' in r.stdout and 'reverse' not in log
