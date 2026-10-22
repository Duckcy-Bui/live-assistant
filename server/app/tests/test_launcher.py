"""T4.45: bin/live-assistant chạy máy chủ trong nhóm tiến trình riêng; Ctrl+C hoặc máy chủ tự thoát thì không còn
tiến trình con nào (giả lập worker mồ côi, có cả loại bỏ qua SIGTERM). Offline: --fake, cổng tạm, không GPU."""
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from .conftest import _free_port

REPO = Path(__file__).resolve().parents[3]
DAU = "la-t445-"


def _con_song(nhan: str) -> list[str]:
    r = subprocess.run(["pgrep", "-f", f"{DAU}{nhan}"], capture_output=True, text=True)
    return r.stdout.split()


def _chuan_bi(tmp: Path, nhan: str) -> tuple[list[str], dict, int]:
    port = _free_port()
    cfg = tmp / "config.toml"
    cfg.write_text(f'[app]\nhost = "127.0.0.1"\nport = {port}\ninhibit = false\n'
                   f'control_token_path = "{tmp / "token"}"\nsettings_path = "{tmp / "settings.json"}"\n')
    # Python giả: khi chạy máy chủ thì sinh hai "worker" cùng nhóm, một cái bỏ qua SIGTERM (phải bị KILL).
    py = tmp / "py"
    py.write_text(f"""#!/bin/bash
if [[ "$1" == "-m" ]]; then
  bash -c 'trap "" TERM; exec -a {DAU}{nhan}-cung sleep 600' &
  (exec -a {DAU}{nhan}-mem sleep 600) &
fi
exec {sys.executable} "$@"
""")
    py.chmod(0o755)
    env = {**os.environ, "LA_PYTHON": str(py), "LA_STOP_WAIT": "2", "CUDA_VISIBLE_DEVICES": ""}
    cmd = [str(REPO / "bin" / "live-assistant"), "--fake", "--no-browser", "--wait", "60", "--config", str(cfg)]
    return cmd, env, port


def _cho_san_sang(port: int, proc: subprocess.Popen) -> None:
    het = time.monotonic() + 60
    while time.monotonic() < het:
        assert proc.poll() is None, proc.stdout.read() if proc.stdout else "launcher đã thoát"
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/ready", timeout=1) as r:
                if r.status == 200:
                    return
        except OSError:
            pass
        time.sleep(0.2)
    raise AssertionError("máy chủ chưa sẵn sàng")


def _cho_het(nhan: str, giay: float = 10) -> list[str]:
    het = time.monotonic() + giay
    while time.monotonic() < het and _con_song(nhan):
        time.sleep(0.1)
    return _con_song(nhan)


def test_ctrl_c_khong_con_tien_trinh_con(tmp_path):
    cmd, env, port = _chuan_bi(tmp_path, "ctrlc")
    # Launcher ở nhóm riêng như nhóm tiền cảnh của terminal; Ctrl+C = SIGINT cho cả nhóm đó.
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    try:
        _cho_san_sang(port, proc)
        assert len(_con_song("ctrlc")) == 2, "phải có hai worker giả đang chạy"
        os.killpg(proc.pid, signal.SIGINT)
        assert proc.wait(20) == 0
        assert _cho_het("ctrlc") == [], "còn tiến trình con sau Ctrl+C"
        assert "buộc dừng cả nhóm" in proc.stdout.read()      # worker bỏ qua TERM bị KILL
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
        for pid in _con_song("ctrlc"):
            os.kill(int(pid), signal.SIGKILL)


def test_may_chu_tu_thoat_van_don_worker(tmp_path):
    cmd, env, port = _chuan_bi(tmp_path, "tuthoat")
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    try:
        _cho_san_sang(port, proc)
        # Chỉ tắt riêng tiến trình máy chủ (như uvicorn thoát mà worker chưa được dọn).
        may = subprocess.run(["pgrep", "-f", f"server.app --config {tmp_path}"], capture_output=True, text=True)
        pid = int(may.stdout.split()[0])
        assert os.getpgid(pid) == pid, "máy chủ phải là trưởng nhóm tiến trình riêng"
        os.kill(pid, signal.SIGTERM)
        proc.wait(20)
        assert _cho_het("tuthoat") == [], "worker mồ côi còn sau khi máy chủ tự thoát"
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
        for pid in _con_song("tuthoat"):
            os.kill(int(pid), signal.SIGKILL)
