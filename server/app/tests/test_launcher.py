"""T4.45: bin/live-assistant chạy máy chủ trong nhóm tiến trình riêng; Ctrl+C hoặc máy chủ tự thoát thì không còn
tiến trình con nào (giả lập worker mồ côi, có cả loại bỏ qua SIGTERM). Offline: --fake, cổng tạm, không GPU."""
import os
import signal
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from .conftest import _free_port

REPO = Path(__file__).resolve().parents[3]
DAU = "la-t445-"


def _con_song(nhan: str) -> list[str]:
    r = subprocess.run(["pgrep", "-f", f"{DAU}{nhan}"], capture_output=True, text=True)
    return r.stdout.split()


def _chuan_bi(tmp: Path, nhan: str) -> tuple[list[str], dict, int, str]:
    """Trả thêm nhãn worker DUY NHẤT cho lần chạy này (T4.91): nhiều bộ test chạy cùng lúc trên máy (các agent ở
    worktree khác nhau) không được thấy hay giết worker của nhau qua pgrep/finally."""
    nhan = f"{nhan}-{uuid.uuid4().hex[:10]}"
    port = _free_port()
    cfg = tmp / "config.toml"
    cfg.write_text(f'[app]\nhost = "127.0.0.1"\nport = {port}\ninhibit = false\n'
                   f'control_token_path = "{tmp / "token"}"\nsettings_path = "{tmp / "settings.json"}"\n'
                   # T5.50/T5.56: không ghi lẫn turns/health vào data/logs thật của cây đang chạy test
                   'turn_log_dir = ""\nhealth_log_dir = ""\ntrial_log_dir = ""\n')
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
    return cmd, env, port, nhan


def _mo_launcher(cmd: list[str], env: dict) -> subprocess.Popen:
    """Launcher ở nhóm riêng như nhóm tiền cảnh của terminal. SIGINT đặt về mặc định (T4.91): nếu pytest bị chạy ở
    nền (`&`, nohup) thì SIGINT đang bị bỏ qua và kế thừa xuống; bash không trap được tín hiệu đã bị bỏ qua từ đầu,
    khi đó 'Ctrl+C' của test không tới launcher."""
    return subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True, preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))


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
    cmd, env, port, nhan = _chuan_bi(tmp_path, "ctrlc")
    # Ctrl+C = SIGINT cho cả nhóm tiền cảnh của launcher.
    proc = _mo_launcher(cmd, env)
    try:
        _cho_san_sang(port, proc)
        assert len(_con_song(nhan)) == 2, "phải có hai worker giả đang chạy"
        os.killpg(proc.pid, signal.SIGINT)
        assert proc.wait(20) == 0
        assert _cho_het(nhan) == [], "còn tiến trình con sau Ctrl+C"
        assert "buộc dừng cả nhóm" in proc.stdout.read()      # worker bỏ qua TERM bị KILL
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
        for pid in _con_song(nhan):
            os.kill(int(pid), signal.SIGKILL)


def test_may_chu_tu_thoat_van_don_worker(tmp_path):
    cmd, env, port, nhan = _chuan_bi(tmp_path, "tuthoat")
    proc = _mo_launcher(cmd, env)
    try:
        _cho_san_sang(port, proc)
        # Chỉ tắt riêng tiến trình máy chủ (như uvicorn thoát mà worker chưa được dọn).
        may = subprocess.run(["pgrep", "-f", f"server.app --config {tmp_path}"], capture_output=True, text=True)
        pid = int(may.stdout.split()[0])
        assert os.getpgid(pid) == pid, "máy chủ phải là trưởng nhóm tiến trình riêng"
        os.kill(pid, signal.SIGTERM)
        proc.wait(20)
        assert _cho_het(nhan) == [], "worker mồ côi còn sau khi máy chủ tự thoát"
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
        for pid in _con_song(nhan):
            os.kill(int(pid), signal.SIGKILL)
