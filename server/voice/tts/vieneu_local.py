"""Engine TTS `vieneu_local` (L-37, T4.40): VieNeu-TTS v3 Turbo chạy trong tiến trình worker riêng.

- Supervisor (một cái cho mỗi socket trong tiến trình): khởi động worker bằng python của venv riêng, chờ dòng ready,
  kiểm health, worker chết thì tự khởi động lại (backoff 1 s, 5 s, rồi 30 s). Không chặn event loop.
- Tắt (T4.43): SIGTERM, chờ ≤3 s, rồi SIGKILL. Chạy cả khi máy chủ nhận SIGTERM/SIGHUP: uvicorn ≥0.29 phát lại tín
  hiệu sau khi tắt êm, tiến trình chết theo SIG_DFL và bỏ qua atexit, nên supervisor cài handler riêng (gọi
  stop_all rồi chuyển tiếp tín hiệu). Máy chủ bị SIGKILL thì worker tự thoát (PR_SET_PDEATHSIG + theo dõi PID cha).
- PID file `<socket>.pid` (0600). Trước khi mở worker: dọn worker cũ của cùng socket, và worker mồ côi của máy chủ đã
  chết trong thư mục socket mặc định; chỉ giết tiến trình đúng chủ, đúng lệnh vieneu_worker.py. Socket cũ chỉ xoá
  khi đúng là socket của mình.
- Engine: mở Unix socket, gửi 1 yêu cầu, nhận PCM 24 kHz theo dòng chảy. Worker chưa sẵn sàng thì ném TtsError
  ngay (kind='unavailable') để cuộc đua L-29 chuyển sang tầng sau, không phải chờ mốc hedge.
- Chạy trong máy nên tiền = 0đ; huỷ lúc nào cũng 0đ.
"""
from __future__ import annotations

import asyncio
import atexit
import glob
import json
import logging
import os
import signal
import stat
import struct
import subprocess
import threading
import time
from collections.abc import AsyncIterator
from pathlib import Path

from ..config import TtsConfig
from .base import SAMPLE_RATE, TtsError

log = logging.getLogger('server.voice.tts')
WORKER = Path(__file__).resolve().parents[1] / 'vieneu_worker.py'
RESTART_BACKOFF_S = (1.0, 5.0, 30.0)
READY_TIMEOUT_S = 180.0
STOP_GRACE_S = 3.0             # T4.43: SIGTERM rồi chờ chừng này, sau đó SIGKILL
SOCKET_PREFIX = 'live-assistant-vieneu-'
DEFAULT_VOICE = 'Ngọc Huyền'   # L-37
# T5.24: 25 giọng của gói vieneu 3.8.3 (assets/voices_v3_turbo.json), đúng thứ tự và chính tả của gói; ID = tên.
# Bảng có vùng miền/nam-nữ: docs/spike/vieneu-voices.md. "Minh Quân" là bí danh của Hải Đăng, không liệt kê.
VOICES = ('Adam bựa', 'Trúc Ly', 'Thiện Minh', 'Mai Anh', 'Hải Đăng', 'Thùy Dung', 'Thiền Tâm Đức', 'Ngọc Huyền',
          'Quang Sơn', 'Ngọc Trân', 'Minh Đức', 'Phạm Tuyên', 'Thái Sơn', 'Xuân Vĩnh', 'Thanh Bình', 'Ngọc Linh',
          'Đoan Trang', 'Thục Đoan', 'Minh Triết', 'Mỹ Duyên', 'Quỳnh Anh', 'Đức Trí', 'Kim Thanh', 'Adam',
          'Quốc Tuấn')
# T5.23: nghe trạng thái worker. Gọi từ thread của supervisor: fn(code, info), code là 'tts_local_recovering'
# (worker chết, đang dậy lại) hoặc 'tts_local_ready' (dậy lại xong; lần sẵn sàng đầu không báo).
_LISTENERS: list = []


def add_listener(fn) -> None:
    _LISTENERS.append(fn)


def remove_listener(fn) -> None:
    if fn in _LISTENERS:
        _LISTENERS.remove(fn)


def _notify(code: str, info: dict) -> None:
    for fn in list(_LISTENERS):
        try:
            fn(code, info)
        except Exception:  # noqa: BLE001
            log.exception('vieneu listener lỗi')


def _socket_dir() -> str:
    return os.environ.get('XDG_RUNTIME_DIR') or '/tmp'


def default_socket() -> str:
    return os.path.join(_socket_dir(), f'{SOCKET_PREFIX}{os.getpid()}.sock')


# ---------- T4.43: tiến trình, PID file, socket cũ ----------

def pidfile_for(sock: str) -> str:
    return sock + '.pid'


def _alive(pid: int) -> bool:
    """Còn chạy (zombie coi như đã chết)."""
    try:
        with open(f'/proc/{pid}/stat') as f:
            return f.read().rsplit(')', 1)[1].split()[0] != 'Z'
    except (OSError, IndexError):
        return False


def _is_our_worker(pid: int, sock: str | None = None) -> bool:
    """Đúng chủ (uid) và đúng lệnh: có vieneu_worker.py (kể cả qua wrapper exec), và đúng --socket nếu cho."""
    try:
        if os.stat(f'/proc/{pid}').st_uid != os.getuid():
            return False
        with open(f'/proc/{pid}/cmdline', 'rb') as f:
            args = [a.decode('utf-8', 'replace') for a in f.read().split(b'\0') if a]
    except OSError:
        return False
    if not any(os.path.basename(a) == 'vieneu_worker.py' for a in args):
        return False
    if sock is None:
        return True
    return any(a == '--socket' and i + 1 < len(args) and args[i + 1] == sock for i, a in enumerate(args))


def _reap(pid: int) -> None:
    try:
        os.waitpid(pid, os.WNOHANG)              # nếu là con của mình: dọn zombie
    except ChildProcessError:
        pass


def kill_worker(pid: int, grace: float = STOP_GRACE_S) -> bool:
    """SIGTERM, chờ ≤grace, rồi SIGKILL. True nếu tiến trình đã hết."""
    for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 2.0)):
        try:
            os.kill(pid, sig)
        except ProcessLookupError:
            return True
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline:
            _reap(pid)
            if not _alive(pid):
                return True
            time.sleep(0.02)
    return not _alive(pid)


def remove_socket_safely(sock: str) -> bool:
    """Chỉ xoá nếu đúng là Unix socket của user này (không xoá file thường, symlink, của người khác)."""
    try:
        st = os.lstat(sock)
    except FileNotFoundError:
        return True
    if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
        return False
    os.unlink(sock)
    return True


def _write_pidfile(sock: str, pid: int) -> None:
    path = pidfile_for(sock)
    tmp = f'{path}.{os.getpid()}.tmp'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump({'pid': pid, 'parent': os.getpid(), 'socket': sock, 'started': time.time()}, f)
    os.replace(tmp, path)


def _read_pidfile(path: str) -> dict | None:
    try:
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid():
            return None
        with open(path) as f:
            d = json.load(f)
        return d if isinstance(d.get('pid'), int) else None
    except (OSError, ValueError):
        return None


def cleanup_stale(sock: str) -> list[int]:
    """Dọn trước khi mở worker cho `sock`: worker cũ cùng socket (bất kể cha), và worker mồ côi (cha đã chết) có PID
    file trong thư mục socket mặc định. Trả các PID đã giết."""
    killed = []
    files = {pidfile_for(sock)}
    files.update(glob.glob(os.path.join(_socket_dir(), f'{SOCKET_PREFIX}*.sock.pid')))
    for pf in sorted(files):
        d = _read_pidfile(pf)
        if d is None:
            continue
        own = pf == pidfile_for(sock)
        parent = d.get('parent')
        if not own and isinstance(parent, int) and (parent == os.getpid() or _alive(parent)):
            continue                                  # worker của máy chủ (hoặc supervisor) khác còn sống: không đụng
        pid, wsock = d['pid'], d.get('socket') or pf[:-4]
        if _alive(pid) and _is_our_worker(pid, wsock):
            log.warning('vieneu: dọn worker cũ pid %d (socket %s, cha %s)', pid, wsock, parent)
            if kill_worker(pid):
                killed.append(pid)
        if not _alive(pid) or not _is_our_worker(pid, wsock):
            remove_socket_safely(wsock)
            try:
                os.unlink(pf)
            except OSError:
                pass
    if not os.path.exists(pidfile_for(sock)):
        remove_socket_safely(sock)                    # socket mồ côi không có PID file
    for old in glob.glob(os.path.join(_socket_dir(), f'{SOCKET_PREFIX}*.sock')):
        tag = os.path.basename(old)[len(SOCKET_PREFIX):-len('.sock')]
        if tag.isdigit() and int(tag) != os.getpid() and not _alive(int(tag)) \
                and not os.path.exists(pidfile_for(old)):
            remove_socket_safely(old)                 # socket mặc định của máy chủ đã chết (bản trước T4.43)
    return killed


# ---------- T4.43: tắt worker cả khi máy chủ chết vì tín hiệu ----------

_PREV_HANDLERS: dict = {}


def _on_signal(signum, frame) -> None:
    try:
        stop_all()
    finally:
        prev = _PREV_HANDLERS.get(signum, signal.SIG_DFL)
        if callable(prev):
            prev(signum, frame)
        else:                                         # SIG_DFL: chết đúng như không có handler (mã 128+sig)
            signal.signal(signum, signal.SIG_DFL)
            signal.raise_signal(signum)


def install_signal_hook() -> bool:
    """Cài một lần, ở luồng chính, trước uvicorn.run (warmup gọi). uvicorn lưu handler này làm 'gốc', tắt êm xong
    thì trả lại và phát lại tín hiệu -> handler này tắt worker rồi chuyển tiếp."""
    if threading.current_thread() is not threading.main_thread():
        return False
    ok = False
    for sig in (signal.SIGTERM, signal.SIGHUP):
        cur = signal.getsignal(sig)
        if cur is _on_signal:
            ok = True
            continue
        if cur == signal.SIG_IGN:
            continue
        _PREV_HANDLERS[sig] = cur
        signal.signal(sig, _on_signal)
        ok = True
    return ok


class VieneuSupervisor:
    def __init__(self, python: str, socket_path: str, device: str = 'cuda', voice: str = 'Ngọc Huyền',
                 extra_args: tuple[str, ...] = (), env: dict | None = None):
        self.python = os.path.expanduser(python)
        self.socket = socket_path
        self.device, self.voice = device, voice
        self.extra_args, self.env = extra_args, env or {}
        self.proc: subprocess.Popen | None = None
        self.state = 'stopped'            # stopped | starting | ready | restarting | failed
        self.restarts = 0
        self.last_error: str | None = None
        self.ready_ms: int | None = None
        self._ready = threading.Event()
        self._stop = False
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    # ---------- vòng đời ----------
    def start(self) -> None:
        install_signal_hook()
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._stop = False
            self._thread = threading.Thread(target=self._run, name='vieneu-supervisor', daemon=True)
            self._thread.start()

    def wait_ready(self, timeout: float = READY_TIMEOUT_S) -> bool:
        return self._ready.wait(timeout)

    def stop(self) -> None:
        """SIGTERM, chờ ≤STOP_GRACE_S, rồi SIGKILL; xoá PID file và socket. Gọi lại nhiều lần vẫn an toàn."""
        self._stop = True
        p = self.proc
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(STOP_GRACE_S)
            except subprocess.TimeoutExpired:
                p.kill()
                try:
                    p.wait(2)
                except subprocess.TimeoutExpired:
                    log.error('vieneu worker pid %d không chết sau SIGKILL', p.pid)
        if p and p.poll() is not None:
            try:
                os.unlink(pidfile_for(self.socket))
            except OSError:
                pass
            remove_socket_safely(self.socket)
        self.state = 'stopped'
        self._ready.clear()

    def _spawn(self) -> subprocess.Popen:
        if not os.path.exists(self.python):
            raise FileNotFoundError(f'không thấy python của venv VieNeu: {self.python}')
        killed = cleanup_stale(self.socket)          # T4.43: không bao giờ chạy 2 worker cho một socket
        if killed:
            self.last_error = f'đã dọn worker cũ {killed}'
        env = {**os.environ, 'HF_HUB_OFFLINE': '1', 'PYTHONUNBUFFERED': '1', **self.env}
        p = subprocess.Popen([self.python, str(WORKER), '--socket', self.socket, '--device', self.device,
                              '--voice', self.voice, '--parent-pid', str(os.getpid()), *self.extra_args],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
        _write_pidfile(self.socket, p.pid)
        return p

    def _run(self) -> None:
        attempt = 0
        while not self._stop:
            self.state = 'starting' if attempt == 0 else 'restarting'
            t0 = time.monotonic()
            try:
                self.proc = self._spawn()
            except Exception as e:  # noqa: BLE001
                self.last_error = str(e)[:200]
                self.state = 'failed'
                log.warning('vieneu worker không khởi động được: %s', self.last_error)
                return   # thiếu venv/python: không thử lại vòng vô tận
            ready = False
            tail: list[str] = []
            for line in self.proc.stdout:            # đọc tới dòng ready, rồi xả log của worker
                tail = (tail + [line.rstrip()[:300]])[-10:]
                if not ready and line.startswith('{') and '"ready": true' in line:
                    ready = True
                    self.ready_ms = int((time.monotonic() - t0) * 1000)
                    self.state = 'ready'
                    self._ready.set()
                    log.warning('vieneu worker sẵn sàng sau %d ms (pid %d, lần khởi động %d)', self.ready_ms,
                                self.proc.pid, attempt + 1)
                    if attempt:
                        _notify('tts_local_ready', {'restarts': self.restarts, 'ready_ms': self.ready_ms})
            code = self.proc.wait()
            self._ready.clear()
            if self._stop:
                return
            self.restarts += 1
            self.last_error = f'worker thoát mã {code}'
            delay = RESTART_BACKOFF_S[min(attempt, len(RESTART_BACKOFF_S) - 1)]
            log.warning('vieneu worker chết (mã %s); khởi động lại sau %.0f s. Log cuối:\n%s', code, delay,
                        '\n'.join(tail))
            self.state = 'restarting'
            _notify('tts_local_recovering', {'restarts': self.restarts, 'exit_code': code})
            attempt += 1
            time.sleep(delay)

    def health(self) -> dict:
        p = self.proc
        return {'state': self.state, 'pid': p.pid if p and p.poll() is None else None, 'restarts': self.restarts,
                'ready_ms': self.ready_ms, 'last_error': self.last_error, 'socket': self.socket,
                'pidfile': pidfile_for(self.socket)}


_SUPERVISORS: dict[str, VieneuSupervisor] = {}


def supervisor_for(cfg: TtsConfig) -> VieneuSupervisor:
    path = cfg.worker_socket or default_socket()
    if path not in _SUPERVISORS:
        _SUPERVISORS[path] = VieneuSupervisor(cfg.worker_python, path, cfg.worker_device, cfg.voice or 'Ngọc Huyền',
                                              tuple(cfg.worker_args))
    return _SUPERVISORS[path]


def stop_all() -> None:
    for s in list(_SUPERVISORS.values()):
        s.stop()


atexit.register(stop_all)   # tắt máy chủ thì tắt luôn worker


class VieneuLocalTts:
    name = 'vieneu_local'
    sample_rate = SAMPLE_RATE
    cancel_billing = 'free'
    reports_start = True     # gọi meta['on_start']() khi worker thật sự bắt đầu câu (hết xếp hàng)

    def __init__(self, cfg: TtsConfig, **_):
        self.cfg = cfg                               # dùng chung giữa các phiên: không sửa
        self.sup = supervisor_for(cfg)
        self.voice: str | None = None                # T5.24: giọng riêng của phiên; None = cfg.voice

    @property
    def current_voice(self) -> str:
        return self.voice or self.cfg.voice or DEFAULT_VOICE

    async def synth(self, text: str, meta: dict | None = None) -> AsyncIterator[bytes]:
        if meta is not None:
            meta.update(engine=self.name, model='vieneu-v3-turbo', cost_final=True, voice=self.current_voice)
        if self.sup.state != 'ready':
            self.sup.start()                         # lần đầu chưa khởi động thì khởi động ngay, nhưng không chờ
            raise TtsError(f'vieneu worker chưa sẵn sàng ({self.sup.state})', kind='unavailable')
        try:
            reader, writer = await asyncio.open_unix_connection(self.sup.socket)
        except OSError as e:
            raise TtsError(f'vieneu worker: không kết nối được ({type(e).__name__})', kind='unavailable') from None
        try:
            writer.write((json.dumps({'op': 'synth', 'text': text, 'voice': self.current_voice}, ensure_ascii=False)
                          + '\n').encode())
            await writer.drain()
            while True:
                try:
                    head = await reader.readexactly(5)
                except asyncio.IncompleteReadError:
                    raise TtsError('vieneu worker ngắt giữa chừng', kind='network') from None
                kind, n = head[:1], struct.unpack('<I', head[1:])[0]
                payload = await reader.readexactly(n) if n else b''
                if kind == b'M':
                    if meta is not None and callable(meta.get('on_start')):
                        meta['on_start']()           # worker gửi M khi đã lấy được lượt chạy GPU
                elif kind == b'A':
                    yield payload
                elif kind == b'E':
                    return
                elif kind == b'X':
                    raise TtsError(f'vieneu worker lỗi: {payload[:120].decode("utf-8", "replace")}', kind='upstream')
        finally:
            writer.close()                           # huỷ giữa chừng: worker thấy client ngắt và dừng sinh tiếng

    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None = None) -> float:
        return 0.0
