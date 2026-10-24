"""Nhận dạng qua cáp USB cho app Android (L-61, docs/spike/android-stt-usb.md).

Chạy TRONG tiến trình máy chủ hiện có (dùng chung model Whisper đã nạp, `stt.get_model`: một tiến trình GPU) nhưng ở
cổng riêng 127.0.0.1:8771. `adb reverse tcp:8771 tcp:8771` chỉ mở cổng này cho điện thoại, không mở /ws, /control hay
trang web. Mỗi kết nối là một VoiceSession (VAD Silero + Whisper + L-17, prompt theo hồ sơ), không TTS.
Không ghi âm, không log chữ: log chỉ có số và mã.

Giao thức v1 (mục 4 của doc): bắt tay có header X-LA-STT-Token, không có Origin; khung binary = PCM s16le 16 kHz mono;
khung text JSON hello / listen / commit / profile / bye; máy chủ gửi ready / speech / partial / pending / final /
rejected / notice.
"""
from __future__ import annotations

import asyncio
import contextlib
import hmac
import json
import logging
import os
import secrets
import stat
import time
import tomllib
from collections import deque
from dataclasses import replace
from pathlib import Path
from typing import Any, Awaitable, Callable

from starlette.applications import Starlette
from starlette.routing import WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect, WebSocketState

from .cap_audio import CableRecorder, CASE, digest, settings, await_task_settled
from .config import VoiceConfig
from .session import VoiceSession
from .stt import Stt

log = logging.getLogger(__name__)

HOST = '127.0.0.1'
DEFAULT_PORT = 8771
PROTO = 1
TOKEN_HEADER = 'x-la-stt-token'
DEFAULT_TOKEN_PATH = Path.home() / '.config/live-assistant/stt-usb.token'
REPO = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = REPO / 'profiles/manifest.toml'
SR = 16000

MIN_BINARY = 640             # byte mỗi khung âm: ≥ 20 ms (review la-brain 10f92bb: khung rỗng/2 byte không bị chặn)
MAX_BINARY = 8000            # ≤ 250 ms
MAX_TEXT = 4096              # byte UTF-8 (không phải số ký tự)
MAX_FRAMES_WINDOW = 1000     # số khung âm tối đa trong RATE_WINDOW_S (20 ms × 2 lần thời gian thực)
IDLE_S = 30.0
RATE_WINDOW_S = 10.0         # âm vào nhanh hơn RATE_MAX lần thời gian thực trong cửa sổ này thì đóng
RATE_MAX = 2.0

CLOSE_BAD_FRAME = 4400
CLOSE_IDLE = 4408
CLOSE_BUSY = 4409
CLOSE_TOO_FAST = 4429
CLOSE_STT = 4503


class TokenError(RuntimeError):
    pass


def ensure_token(path: Path = DEFAULT_TOKEN_PATH) -> str:
    """Đọc token; chưa có thì tạo (thư mục 700, file 600, O_EXCL|O_NOFOLLOW). Symlink hay quyền lỏng thì từ chối.
    Lỗi không chứa token."""
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    st = os.lstat(path.parent)
    if not stat.S_ISDIR(st.st_mode) or st.st_mode & 0o077:
        raise TokenError(f'thư mục token phải là thư mục quyền 700: {path.parent}')
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, 'w') as f:
            f.write(secrets.token_urlsafe(32) + '\n')
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as e:
        raise TokenError(f'không mở được file token ({type(e).__name__})') from None
    with os.fdopen(fd) as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077:
            raise TokenError(f'file token phải là file thường quyền 600: {path}')
        tok = f.read().strip()
    if len(tok) < 32:
        raise TokenError('token quá ngắn')
    return tok


def check_handshake(headers: Any, token: str, port: int) -> str | None:
    """Lý do từ chối (không chứa token) hoặc None. Trình duyệt luôn gửi Origin, app native thì không."""
    if 'origin' in headers or 'sec-fetch-site' in headers:
        return 'browser'
    if headers.get('host') != f'{HOST}:{port}':
        return 'host'
    got = headers.get(TOKEN_HEADER)
    if not got:
        return 'no_token'
    if not hmac.compare_digest(got.encode(), token.encode()):
        return 'bad_token'
    return None


def load_prompts(manifest: Path = DEFAULT_MANIFEST) -> tuple[dict[str, str], str]:
    """initial_prompt của từng hồ sơ trong profiles/manifest.toml (L-08) và hồ sơ mặc định."""
    d = tomllib.loads(Path(manifest).read_text(encoding='utf-8'))
    return {k: v['initial_prompt'] for k, v in d['profiles'].items()}, d['default_profile']


class _NoTts:
    """Engine rỗng: /stt không đọc gì. VoiceSession chỉ cần engine khi speak/preview, mà /stt không gọi tới."""


class UsbStt:
    def __init__(self, cfg: VoiceConfig, *, token: str, port: int = DEFAULT_PORT,
                 prompts: dict[str, str] | None = None, default_profile: str = 'chung',
                 stt_factory: Callable[[VoiceConfig], Stt] | None = None,
                 clock: Callable[[], float] = time.monotonic, idle_s: float = IDLE_S):
        # Phía PC không biết loa điện thoại: điện thoại tự ngừng gửi âm khi trợ lý đọc (listen:false), nên tắt
        # half_duplex ở đây. Không trace VAD, không log chữ.
        self.cfg = replace(cfg, half_duplex=False, vad_trace_path=None, log_text=False)
        self.token, self.port = token, port
        self.prompts = prompts if prompts is not None else load_prompts()[0]
        self.default_profile = default_profile
        self.stt_factory = stt_factory or (lambda c: Stt(c.stt))
        self.clock, self.idle_s = clock, idle_s
        self.busy = False
        self.recorder = CableRecorder(cfg.cable_recording)

    def app(self) -> Starlette:
        return Starlette(routes=[WebSocketRoute('/stt', self.handle)])

    async def handle(self, ws: WebSocket) -> None:
        deny = check_handshake(ws.headers, self.token, self.port)
        if deny is not None:
            log.warning('/stt từ chối bắt tay: %s', deny)
            await ws.close(code=1008)          # trước accept: uvicorn trả HTTP 403
            return
        if self.busy:
            await ws.accept()
            await ws.close(code=CLOSE_BUSY, reason='busy')
            return
        self.busy = True
        try:
            await ws.accept()
            await _Phien(self, ws).run()
        finally:
            self.busy = False


class _Phien:
    """Một kết nối /stt."""

    def __init__(self, owner: UsbStt, ws: WebSocket):
        self.o, self.ws = owner, ws
        self.lock = asyncio.Lock()
        self.voice: VoiceSession | None = None
        self.am: deque[tuple[float, int]] = deque()   # (giờ nhận, số mẫu) trong cửa sổ RATE_WINDOW_S
        self.mau_cua_so = 0                           # tổng mẫu trong cửa sổ (cộng dồn, không cộng lại cả deque)
        self.so_luot = 0
        self.mau = 0
        self.record_test = False
        self.case_id = None
        self.profile: str | None = None  # doi_ho_so() gán sau hello, trước khi nhận audio
        self.recorded_cases = set()
        self.record_context = {}

    async def gui(self, m: dict) -> None:
        async with self.lock:
            if self.ws.application_state == WebSocketState.CONNECTED:
                await self.ws.send_text(json.dumps(m, ensure_ascii=False))

    async def dong(self, code: int, reason: str) -> None:
        with contextlib.suppress(Exception):
            await self.ws.close(code=code, reason=reason)

    async def emit(self, ev: dict) -> None:
        t, turn = ev.get('type'), ev.get('turn')
        if t == 'user.speech_start':
            if (self.record_test and self.o.cfg.cable_recording.active and isinstance(self.case_id, str)
                    and CASE.fullmatch(self.case_id)):
                self.record_context[turn] = (self.case_id, self.profile, digest(self.voice.prompt),
                                             digest(settings(self.voice.stt.cfg)))
                while len(self.record_context) > 32:
                    self.record_context.pop(next(iter(self.record_context)))
            await self.gui({'type': 'speech', 'turn': turn})
        elif t == 'user.transcript_preview':
            await self.gui({'type': 'partial', 'turn': turn, 'text': ev.get('text', '')})
        elif t == 'user.turn_pending':
            await self.gui({'type': 'pending', 'turn': turn, 'remaining_ms': ev.get('remaining_ms')})
        elif t == 'user.speech_resume':
            await self.gui({'type': 'pending', 'turn': turn, 'remaining_ms': None})
        elif t == 'user.utterance':
            self.so_luot += 1
            by = {'voice_word': 'word'}.get(ev.get('commit_by'), ev.get('commit_by'))   # giao thức: silence|word|key
            await self.gui({'type': 'final', 'turn': turn, 'text': ev.get('text', ''), 'by': by,
                            'stt_ms': ev.get('stt_ms')})
        elif t == 'user.utterance_rejected':
            # Chỉ event nội bộ từ VoiceSession; diagnostics được dựng riêng, không chứa text/prompt.
            log.info('/stt rejected %s', json.dumps({
                'turn': turn, 'reason': ev.get('reason'), 'audio_ms': ev.get('audio_ms'),
                'stt_ms': ev.get('stt_ms'), 'stt_source': ev.get('stt_source'),
                'commit_by': ev.get('commit_by'), **ev.get('stt_diagnostics', {})}, ensure_ascii=True))
            await self.gui({'type': 'rejected', 'turn': turn, 'reason': ev.get('reason')})
        elif t == 'voice.notice' and ev.get('code') in ('stt_recovering', 'stt_recovered'):
            await self.gui({'type': 'notice', 'code': ev['code']})
        elif t == 'voice.error' and ev.get('code') in ('stt_unavailable', 'vad_reset'):
            await self.gui({'type': 'notice', 'code': ev['code']})

    async def record_utterance(self, audio, meta):
        context = self.record_context.pop(meta.get('turn'), None)
        if (not context or not self.record_test or not self.o.cfg.cable_recording.active
                or not self.voice.listening):
            return
        case, profile, prompt_hash, settings_hash = context
        if case in self.recorded_cases or len(self.recorded_cases) >= 30:
            return
        self.recorded_cases.add(case)
        await self.o.recorder.save(audio, {**meta, 'case_id': case, 'profile': profile,
            'prompt_sha256': prompt_hash, 'settings_sha256': settings_hash})

    async def _noop(self, *_a) -> None:
        return None

    async def nhan(self) -> dict | None:
        try:
            return await asyncio.wait_for(self.ws.receive(), timeout=self.o.idle_s)
        except asyncio.TimeoutError:
            await self.dong(CLOSE_IDLE, 'idle')
            return None

    def qua_nhanh(self, mau: int) -> bool:
        """Quá nhịp mẫu (> RATE_MAX lần thời gian thực) hoặc quá số khung trong cửa sổ RATE_WINDOW_S."""
        now = self.o.clock()
        self.am.append((now, mau))
        self.mau_cua_so += mau
        while self.am and now - self.am[0][0] > RATE_WINDOW_S:
            self.mau_cua_so -= self.am.popleft()[1]
        return len(self.am) > MAX_FRAMES_WINDOW or self.mau_cua_so / SR > RATE_MAX * RATE_WINDOW_S

    async def run(self) -> None:
        bat_dau = self.o.clock()
        try:
            await self._run()
        except WebSocketDisconnect:
            pass
        finally:
            if self.voice is not None:
                with contextlib.suppress(Exception):
                    await self.voice.close()
            log.info('/stt đóng: %.1f s âm, %d lượt, %.0f s kết nối',
                     self.mau / SR, self.so_luot, self.o.clock() - bat_dau)

    async def _run(self) -> None:
        msg = await self.nhan()
        if msg is None or msg.get('type') == 'websocket.disconnect':
            return
        hello = _json(msg)
        # type(...) is int: True == 1 trong Python nên proto=true từng lọt (review la-brain 10f92bb)
        if not hello or hello.get('type') != 'hello' or type(hello.get('proto')) is not int or hello['proto'] != PROTO:
            await self.dong(CLOSE_BAD_FRAME, 'hello')
            return
        try:
            stt = await asyncio.to_thread(self.o.stt_factory, self.o.cfg)
        except Exception as e:  # noqa: BLE001 - Whisper chưa nạp được: báo mã, không lộ chi tiết
            log.warning('/stt: không có STT (%s)', type(e).__name__)
            await self.dong(CLOSE_STT, 'stt_unavailable')
            return
        self.record_test = hello.get('record_test') is True
        self.voice = VoiceSession(self.o.cfg, self.emit, self._noop, self._noop, stt=stt, engine=_NoTts(),
                                  record_utterance=self.record_utterance if self.record_test and self.o.cfg.cable_recording.active else None)
        self.doi_ho_so(hello.get('profile'))
        await self.gui({'type': 'ready', 'proto': PROTO, 'model': self.o.cfg.stt.model,
                        'silence_ms': self.o.cfg.end_of_turn_silence_ms,
                        'commit_words': list(self.o.cfg.commit_words),
                        **({'record_test': self.o.cfg.cable_recording.active and self.o.recorder.store is not None}
                           if self.record_test else {})})
        while True:
            msg = await self.nhan()
            if msg is None or msg.get('type') == 'websocket.disconnect':
                return
            b = msg.get('bytes')
            if b is not None:
                if not MIN_BINARY <= len(b) <= MAX_BINARY or len(b) % 2:
                    await self.dong(CLOSE_BAD_FRAME, 'audio')
                    return
                if self.qua_nhanh(len(b) // 2):
                    await self.dong(CLOSE_TOO_FAST, 'too_fast')
                    return
                self.mau += len(b) // 2
                await self.voice.feed_mic(b)
                continue
            m = _json(msg)
            t = m.get('type') if m else None
            if t == 'listen' and isinstance(m.get('on'), bool):
                self.voice.set_listening(m['on'])
            elif t == 'commit':
                await self.voice.commit('key')
            elif t == 'profile':
                self.doi_ho_so(m.get('profile'))
                case = m.get('case_id')
                self.case_id = case if isinstance(case, str) and CASE.fullmatch(case) else None
            elif t == 'ping':
                pass                                      # giữ kết nối khi điện thoại không gửi âm (trợ lý đang đọc)
            elif t == 'bye':
                await self.dong(1000, 'bye')
                return
            else:
                await self.dong(CLOSE_BAD_FRAME, 'frame')
                return

    def doi_ho_so(self, ho_so: Any) -> None:
        ten = ho_so if isinstance(ho_so, str) and ho_so in self.o.prompts else self.o.default_profile
        self.profile = ten
        self.voice.set_stt_prompt(self.o.prompts.get(ten))


def _json(msg: dict) -> dict | None:
    s = msg.get('text')
    if s is None or len(s) > MAX_TEXT or len(s.encode('utf-8')) > MAX_TEXT:   # đo byte UTF-8 (review la-brain 10f92bb)
        return None
    try:
        v = json.loads(s)
    except ValueError:
        return None
    return v if isinstance(v, dict) else None


async def start_usb_stt(cfg: VoiceConfig, port: int = DEFAULT_PORT, token_path: Path = DEFAULT_TOKEN_PATH,
                        manifest: Path = DEFAULT_MANIFEST, **kw) -> Callable[[], Awaitable[None]]:
    """Mở /stt ở 127.0.0.1:<port> trong event loop đang chạy (gọi từ lifespan của máy chủ). Trả hàm dừng.
    Lỗi token hay hồ sơ: ném lỗi, máy chủ chính vẫn chạy được nếu bên gọi bắt."""
    import uvicorn

    token = ensure_token(token_path)
    prompts, default = load_prompts(manifest)
    usb = UsbStt(cfg, token=token, port=port, prompts=prompts, default_profile=default, **kw)
    server = None
    task = None
    cleanup_task = None

    async def cleanup(force=False):
        try:
            if server is not None:
                server.should_exit = True
            if task is not None:
                if force and not task.done():
                    task.cancel()
                if not force and not task.done():
                    try:
                        await asyncio.wait_for(asyncio.shield(task), timeout=5)
                    except (Exception, asyncio.CancelledError):
                        task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        finally:
            await usb.recorder.close()

    async def finish_cleanup(force=False):
        nonlocal cleanup_task
        if cleanup_task is None:
            cleanup_task = asyncio.create_task(cleanup(force))
        _, cancelled = await await_task_settled(cleanup_task)
        return cancelled

    try:
        await usb.recorder.start()
        class _Server(uvicorn.Server):
            # Server thứ hai không giành signal của server chính.
            @contextlib.contextmanager
            def capture_signals(self):
                yield

        server = _Server(uvicorn.Config(usb.app(), host=HOST, port=port, log_level='warning',
                                        lifespan='off', ws_max_size=MAX_BINARY + 1024))
        async def phuc_vu() -> None:
            try:
                await server.serve()
            except SystemExit as e:
                raise RuntimeError(f'/stt dừng (uvicorn thoát {e.code})') from None

        task = asyncio.create_task(phuc_vu())
        while not server.started and not task.done():
            await asyncio.sleep(0.01)
        if task.done():
            loi = None if task.cancelled() else task.exception()
            log.warning('/stt không mở được cổng %d (%s)', port, type(loi).__name__ if loi else 'thoát')
            raise RuntimeError('/stt không mở được cổng') from None
        log.info('/stt sẵn sàng ở %s:%d', HOST, port)
    except BaseException:
        # Kể cả cancel lặp khi chờ startup: drain server rồi đóng recorder trước khi trả lỗi.
        await finish_cleanup(force=True)
        raise

    async def stop() -> None:
        if await finish_cleanup():
            raise asyncio.CancelledError
    return stop
