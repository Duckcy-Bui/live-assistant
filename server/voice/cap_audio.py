"""Kho WAV bài thử cáp Q6: chỉ cục bộ, không mạng/model; file riêng600, thư mục700.

Tên do recorder tạo có thời điểm tạo để cleanup không phụ thuộc mtime. Không đụng file tên khác.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import stat
import time
import uuid
import wave
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .config import CableRecordingConfig, SttConfig

SR = 16000
MAX_SAMPLES = 120 * SR
CLEANUP_INTERVAL_S = 60
CASE = re.compile(r'W(?:0[1-9]|[12][0-9]|30)\Z')
NAME = re.compile(r'cap-(\d{13})-(\d{13})-([a-f0-9]{32})\.(wav|json)\Z')
REASONS = {'empty', 'too_short', 'no_speech', 'low_confidence', 'hallucination', 'stt_error'}
PROFILES = {'code', 'nestwidget', 'viet-tai-lieu', 'chung'}


class RecordingError(ValueError):
    """Chỉ mã cố định, không chứa đường dẫn/chữ/ngoại lệ I/O gốc."""


def settings(cfg: SttConfig) -> dict:
    d = asdict(cfg)
    for k in ('models_dir', 'local_files_only', 'shared_lock', 'timeout_s'):
        d.pop(k, None)
    return d


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def open_directory(path: str, create: bool) -> int:
    """Mở từng cấp bằng dir_fd/O_NOFOLLOW; giữ fd để không bị đổi đường dẫn sau kiểm."""
    p = Path(path)
    if not p.is_absolute() or '..' in p.parts:
        raise RecordingError('directory')
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in p.parts[1:]:
            try:
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        st = os.fstat(fd)
        if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
            raise RecordingError('directory_permissions')
        return fd
    except BaseException:
        os.close(fd)
        raise


class AudioStore:
    def __init__(self, cfg: CableRecordingConfig, *, create: bool = False, clock=time.time):
        self.cfg, self.clock = cfg, clock
        try:
            self.fd = open_directory(cfg.directory, create)
        except FileNotFoundError:
            raise
        except (OSError, RecordingError):
            raise RecordingError('directory_unavailable') from None
        try:
            self.cleanup()
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def _check_directory(self):
        st = os.fstat(self.fd)
        if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
            raise RecordingError('directory_permissions')

    def _valid_file(self, name: str):
        self._check_directory()
        if not NAME.fullmatch(name):
            raise RecordingError('filename')
        st = os.stat(name, dir_fd=self.fd, follow_symlinks=False)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.getuid()
                or stat.S_IMODE(st.st_mode) != 0o600):
            raise RecordingError('file_permissions')
        return st

    def _write_new(self, name: str, data: bytes):
        self._check_directory()
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=self.fd)
        try:
            # umask có thể siết quyền, bảo đảm chính xác600 trên file mới của mình.
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, 'wb', closefd=False) as f:
                f.write(data)
                f.flush()
                os.fsync(fd)
        except BaseException:
            # Chỉ file do O_EXCL của lời gọi này vừa tạo; không xoá file cũ khi tên trùng.
            os.unlink(name, dir_fd=self.fd)
            raise
        finally:
            os.close(fd)

    def delete(self, name: str):
        self._valid_file(name)
        os.unlink(name, dir_fd=self.fd)

    def cleanup(self) -> int:
        """Chỉ xoá file của recorder đã quá hạn. Symlink/hardlink/quyền lạ giữ nguyên, không theo."""
        self._check_directory()
        removed = 0
        for name in os.listdir(self.fd):
            match = NAME.fullmatch(name)
            if not match:
                continue
            deadline = min(int(match[2]) / 1000, int(match[1]) / 1000 + self.cfg.retention_days * 86400)
            if self.clock() < deadline:
                continue
            try:
                self.delete(name)
                removed += 1
            except (OSError, RecordingError):
                continue
        return removed

    def save(self, audio: np.ndarray, meta: dict) -> str:
        if not self.cfg.active:
            raise RecordingError('disabled')
        if not CASE.fullmatch(str(meta.get('case_id', ''))):
            raise RecordingError('case_id')
        audio = np.asarray(audio, np.float32)
        if audio.ndim != 1 or not 0 < len(audio) <= MAX_SAMPLES or not np.isfinite(audio).all():
            raise RecordingError('audio')
        self.cleanup()
        pcm = np.rint(np.clip(audio, -1, 32767 / 32768) * 32768).astype('<i2').tobytes()
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(SR); wav.writeframes(pcm)
        # Whitelist: tuyệt đối không ghi text/prompt/token hoặc đường dẫn từ event.
        safe = {'version': 1, 'case_id': meta['case_id'], 'samples': len(audio), 'sample_rate': SR,
                'profile': meta.get('profile') if meta.get('profile') in PROFILES else 'unknown',
                'reason': meta.get('reason') if meta.get('reason') in REASONS else None,
                'commit_by': meta.get('commit_by') if meta.get('commit_by') in ('silence', 'key', 'voice_word', 'max_len') else 'unknown',
                'stt_source': meta.get('stt_source') if meta.get('stt_source') in ('full', 'early', 'early_short_tail', 'given', 'hint') else 'unknown',
                'audio_sha256': hashlib.sha256(pcm).hexdigest()}
        for key in ('stt_audio_ms', 'turn', 'avg_logprob', 'no_speech_prob', 'compression_ratio'):
            v = meta.get(key)
            safe[key] = v if type(v) in (int, float) and math.isfinite(v) else None
        for key in ('prompt_sha256', 'settings_sha256'):
            v = meta.get(key)
            safe[key] = v if isinstance(v, str) and re.fullmatch(r'[a-f0-9]{64}', v) else None
        created_ms = int(self.clock() * 1000)
        expires_ms = created_ms + self.cfg.retention_days * 86400 * 1000
        stem = f'cap-{created_ms:013d}-{expires_ms:013d}-{uuid.uuid4().hex}'
        created = []
        try:
            for name, data in ((stem + '.wav', buf.getvalue()),
                               (stem + '.json', json.dumps(safe, allow_nan=False, sort_keys=True).encode())):
                self._write_new(name, data)
                created.append(name)
        except BaseException:
            for name in created:
                try:
                    self.delete(name)
                except (OSError, RecordingError):
                    pass
            raise RecordingError('write_failed') from None
        return stem

    def read(self, name: str, limit: int) -> bytes:
        self._valid_file(name)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.fd)
        try:
            st = os.fstat(fd)
            if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.getuid()
                    or stat.S_IMODE(st.st_mode) != 0o600 or st.st_size > limit):
                raise RecordingError('file_permissions')
            with os.fdopen(fd, 'rb', closefd=False) as f:
                return f.read(limit + 1)
        finally:
            os.close(fd)

    def records(self) -> list[str]:
        self.cleanup()
        return sorted(n[:-5] for n in os.listdir(self.fd) if NAME.fullmatch(n) and n.endswith('.json'))

    def load(self, stem: str) -> tuple[np.ndarray, dict]:
        # Caller không thể dùng path hoặc basename bất kỳ.
        if not NAME.fullmatch(stem + '.json'):
            raise RecordingError('filename')
        self.cleanup()
        try:
            meta = json.loads(self.read(stem + '.json', 8192))
            with wave.open(io.BytesIO(self.read(stem + '.wav', MAX_SAMPLES * 2 + 4096)), 'rb') as wav:
                if wav.getparams()[:3] != (1, 2, SR) or wav.getnframes() > MAX_SAMPLES:
                    raise RecordingError('wav_format')
                pcm = wav.readframes(wav.getnframes())
            if (not isinstance(meta, dict) or meta.get('version') != 1 or meta.get('sample_rate') != SR
                    or type(meta.get('samples')) is not int or not 0 < meta['samples'] <= MAX_SAMPLES
                    or not isinstance(meta.get('profile'), str) or meta['profile'] not in PROFILES
                    or len(pcm) != meta['samples'] * 2
                    or hashlib.sha256(pcm).hexdigest() != meta.get('audio_sha256')
                    or not CASE.fullmatch(str(meta.get('case_id', '')))):
                raise RecordingError('integrity')
            return np.frombuffer(pcm, '<i2').astype(np.float32) / 32768, meta
        except (OSError, ValueError, TypeError, wave.Error, KeyError):
            raise RecordingError('invalid_record') from None


async def await_task_settled(task):
    """Giữ inner task sống qua MỌI lần cancel caller; trả cờ để caller huỷ sau khi đã dọn tài nguyên."""
    import asyncio
    cancelled = False
    while True:
        try:
            return await asyncio.shield(task), cancelled
        except asyncio.CancelledError:
            if task.cancelled():
                raise
            cancelled = True
        except BaseException:
            if cancelled:
                raise asyncio.CancelledError from None
            raise


class CableRecorder:
    """Wrapper cho /stt; task cleanup sống cùng server, không bật service/timer của hệ thống."""
    def __init__(self, cfg: CableRecordingConfig):
        self.cfg, self.store, self.task = cfg, None, None
        self.lock = None
        self._closing = None

    async def start(self):
        import asyncio
        import logging
        if not self.cfg.directory or self.store is not None:
            return
        self.lock = asyncio.Lock()
        opening = asyncio.create_task(asyncio.to_thread(AudioStore, self.cfg, create=self.cfg.active))
        try:
            opened, cancelled = await await_task_settled(opening)
            if cancelled:
                opened.close()
                raise asyncio.CancelledError
            self.store = opened
            self._closing = None
        except FileNotFoundError:
            return   # tắt và chưa có kho: không tạo, không có task
        except (RecordingError, OSError):
            logging.getLogger(__name__).warning('cap_recording_unavailable')
            return
        self.task = asyncio.create_task(self._cleanup_loop())

    async def _io(self, fn, *args):
        # Không đóng fd khi to_thread còn chạy sau cancellation.
        import asyncio
        task = asyncio.create_task(asyncio.to_thread(fn, *args))
        result, cancelled = await await_task_settled(task)
        if cancelled:
            raise asyncio.CancelledError
        return result

    async def _cleanup_loop(self):
        import asyncio
        import logging
        try:
            while True:
                await asyncio.sleep(CLEANUP_INTERVAL_S)
                async with self.lock:
                    try:
                        await self._io(self.store.cleanup)
                    except (OSError, RecordingError):
                        logging.getLogger(__name__).warning('cap_recording_cleanup_failed')
        except asyncio.CancelledError:
            return

    async def save(self, audio, meta):
        import asyncio
        if not self.cfg.active or self.store is None:
            return False
        async with self.lock:
            await self._io(self.store.save, audio, meta)
        return True

    async def _close(self):
        import asyncio
        import contextlib
        task, self.task = self.task, None
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        if self.store:
            async with self.lock:
                if self.store:
                    self.store.close()
                    self.store = None

    async def close(self):
        import asyncio
        if self._closing is None:
            self._closing = asyncio.create_task(self._close())
        _, cancelled = await await_task_settled(self._closing)
        if cancelled:
            raise asyncio.CancelledError
