"""Engine TTS `vieneu_local` (L-37, T4.40): VieNeu-TTS v3 Turbo chạy trong tiến trình worker riêng.

- Supervisor (một cái cho mỗi socket trong tiến trình): khởi động worker bằng python của venv riêng, chờ dòng ready,
  kiểm health, worker chết thì tự khởi động lại (backoff 1 s, 5 s, rồi 30 s). Không chặn event loop.
- Engine: mở Unix socket, gửi 1 yêu cầu, nhận PCM 24 kHz theo dòng chảy. Worker chưa sẵn sàng thì ném TtsError
  ngay (kind='unavailable') để cuộc đua L-29 chuyển sang tầng sau, không phải chờ mốc hedge.
- Chạy trong máy nên tiền = 0đ; huỷ lúc nào cũng 0đ.
"""
from __future__ import annotations

import asyncio
import atexit
import json
import logging
import os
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


def default_socket() -> str:
    base = os.environ.get('XDG_RUNTIME_DIR') or '/tmp'
    return os.path.join(base, f'live-assistant-vieneu-{os.getpid()}.sock')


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
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._stop = False
            self._thread = threading.Thread(target=self._run, name='vieneu-supervisor', daemon=True)
            self._thread.start()

    def wait_ready(self, timeout: float = READY_TIMEOUT_S) -> bool:
        return self._ready.wait(timeout)

    def stop(self) -> None:
        self._stop = True
        p = self.proc
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()
        self.state = 'stopped'
        self._ready.clear()

    def _spawn(self) -> subprocess.Popen:
        if not os.path.exists(self.python):
            raise FileNotFoundError(f'không thấy python của venv VieNeu: {self.python}')
        env = {**os.environ, 'HF_HUB_OFFLINE': '1', 'PYTHONUNBUFFERED': '1', **self.env}
        return subprocess.Popen([self.python, str(WORKER), '--socket', self.socket, '--device', self.device,
                                 '--voice', self.voice, *self.extra_args],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)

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
            for line in self.proc.stdout:            # đọc tới dòng ready, rồi xả log của worker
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
            log.warning('vieneu worker chết (mã %s); khởi động lại sau %.0f s', code, delay)
            self.state = 'restarting'
            _notify('tts_local_recovering', {'restarts': self.restarts, 'exit_code': code})
            attempt += 1
            time.sleep(delay)

    def health(self) -> dict:
        p = self.proc
        return {'state': self.state, 'pid': p.pid if p and p.poll() is None else None, 'restarts': self.restarts,
                'ready_ms': self.ready_ms, 'last_error': self.last_error, 'socket': self.socket}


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
