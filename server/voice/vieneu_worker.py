"""Worker TTS VieNeu-TTS v3 Turbo (L-37, T4.40). Chạy trong TIẾN TRÌNH RIÊNG bằng python của venv riêng
(~/.cache/la-voice-ttsr/venv-vieneu), để torch/transformers của VieNeu không đụng thư viện CUDA của faster-whisper.

Không import gì từ server/. Nghe trên Unix socket (quyền 0600). HF_HUB_OFFLINE=1: không gọi mạng khi chạy.
Giao thức: client gửi 1 dòng JSON, worker trả các khung [1 byte loại][4 byte độ dài LE][dữ liệu]:
  M: JSON meta (sample_rate, ...)   A: PCM s16le mono 24 kHz   E: JSON kết thúc (thống kê)   X: JSON lỗi
Yêu cầu: {"op": "synth", "text": "...", "voice": "Ngọc Huyền"} hoặc {"op": "health"}.
Client đóng kết nối giữa chừng thì worker dừng sinh tiếng ngay (chạy trong máy nên không tốn tiền).
Các yêu cầu synth được xếp hàng, chạy lần lượt (RTF ~0,6 nên vẫn kịp phát).

Tự thoát (T4.43) khi: tiến trình cha chết (PR_SET_PDEATHSIG + kiểm PID cha mỗi 0,5 s, cần --parent-pid), socket của
mình bị xoá hoặc bị thay, hoặc nhận SIGTERM (xoá socket rồi thoát ngay, CUDA được giải phóng khi tiến trình hết).

  python server/voice/vieneu_worker.py --socket /run/user/1000/x.sock [--device cuda] [--parent-pid PID] [--fake]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import signal
import stat
import struct
import sys
import threading
import time

OUT_RATE = 24000


WATCH_S = 0.5


def die_with_parent(parent: int) -> None:
    """Linux: nhận SIGTERM khi cha chết. Cha chết trước lúc đặt thì thoát luôn."""
    try:
        import ctypes
        ctypes.CDLL('libc.so.6', use_errno=True).prctl(1, signal.SIGTERM)   # PR_SET_PDEATHSIG = 1
    except Exception:  # noqa: BLE001 - không phải Linux: còn luồng theo dõi bên dưới
        pass
    if os.getppid() != parent:
        os._exit(0)


def _socket_inode(path: str) -> int | None:
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return st.st_ino if stat.S_ISSOCK(st.st_mode) else None


def watchdog(parent: int | None, path: str, ino: int) -> None:
    """Cha đổi (bị nhận nuôi) hoặc socket không còn là của mình -> thoát."""
    while True:
        time.sleep(WATCH_S)
        if parent is not None and os.getppid() != parent:
            os._exit(0)
        if _socket_inode(path) != ino:
            os._exit(0)


def remove_stale_socket(path: str) -> None:
    """Chỉ xoá Unix socket của user này; file thường/symlink/của người khác thì từ chối."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return
    if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
        raise SystemExit(f'{path} không phải socket của mình, không xoá')
    os.unlink(path)


def frame(kind: bytes, payload: bytes) -> bytes:
    return kind + struct.pack('<I', len(payload)) + payload


def tune_stream_scheduler(env=os.environ) -> dict:
    """T5.58 (chỉ để đo, mặc định không đổi gì): LA_VIENEU_LEADIN_FRAMES / LA_VIENEU_DECODE_FRAMES đặt số frame của
    lần giải mã đầu / mỗi lần giải mã của scheduler GPU (gói: 2 / 4). Phải gọi trước khi scheduler được tạo."""
    kw = {k: int(env[e]) for k, e in (('leadin_frames', 'LA_VIENEU_LEADIN_FRAMES'),
                                      ('decode_frames', 'LA_VIENEU_DECODE_FRAMES')) if env.get(e)}
    if kw:
        from vieneu.v3_turbo_serve.stream import V3TurboStreamScheduler as S
        orig = S.__init__

        def init(self, batch_engine, **k):
            orig(self, batch_engine, **{**k, **kw})
        S.__init__ = init
    return kw


class RealBackend:
    def __init__(self, device: str, default_voice: str):
        import numpy as np
        import soxr
        from vieneu import Vieneu
        tuned = tune_stream_scheduler()
        if tuned:
            print(f'scheduler: {tuned}', file=sys.stderr, flush=True)
        self.np, self.soxr = np, soxr
        self.tts = Vieneu(mode='v3turbo', device=device)
        self.in_rate = self.tts.sample_rate
        self.voices = [v[1] if isinstance(v, (tuple, list)) else v for v in self.tts.list_preset_voices()]   # (nhãn, id) -> id
        if default_voice not in self.voices:     # giọng lạ: không chết lặp vô hạn, lùi về giọng chính L-37
            fb = 'Ngọc Huyền' if 'Ngọc Huyền' in self.voices else self.voices[0]
            print(f'giọng {default_voice!r} không có trong gói, dùng {fb!r}', file=sys.stderr, flush=True)
            default_voice = fb
        self.default_voice = default_voice
        self._voice_cache = {}
        self.name = 'vieneu-v3-turbo'

    def _voice(self, name):
        name = name if name in self.voices else self.default_voice
        if name not in self._voice_cache:
            self._voice_cache[name] = self.tts.get_preset_voice(name)
        return self._voice_cache[name]

    def synth(self, text, voice, stop: threading.Event):
        np = self.np
        rs = self.soxr.ResampleStream(self.in_rate, OUT_RATE, 1, dtype='float32')
        gen = self.tts.infer_stream(text, voice=self._voice(voice))
        try:
            for chunk in gen:
                if stop.is_set():
                    break
                y = rs.resample_chunk(np.asarray(chunk, dtype=np.float32).reshape(-1))
                if len(y):
                    yield (np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()
            if not stop.is_set():
                y = rs.resample_chunk(np.zeros(0, np.float32), last=True)
                if len(y):
                    yield (np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()
        finally:
            gen.close()


class FakeBackend:
    """Cho test offline: không cần GPU/model. Tham số qua biến môi trường LA_FAKE_* (độ trễ, chết giữa chừng)."""

    def __init__(self, *_):
        import math
        self.math = math
        self.voices = ['Ngọc Huyền', 'Minh Quân']
        self.default_voice = 'Ngọc Huyền'
        self.name = 'fake'
        self.first_delay = float(os.environ.get('LA_FAKE_FIRST_DELAY', '0'))
        self.die_after = int(os.environ.get('LA_FAKE_DIE_AFTER_REQUESTS', '0'))
        self.rtf = float(os.environ.get('LA_FAKE_RTF', '0.05'))   # thời gian sinh / thời lượng audio
        self.n = 0

    def synth(self, text, voice, stop: threading.Event):
        self.n += 1
        if self.die_after and self.n >= self.die_after:
            os._exit(3)                      # giả lập worker chết
        time.sleep(self.first_delay)
        n = int(len(text) * 0.07 * OUT_RATE)
        step = OUT_RATE // 10
        for i in range(0, n, step):
            if stop.is_set():
                break
            m = min(step, n - i)
            yield b''.join(struct.pack('<h', int(3000 * self.math.sin(2 * self.math.pi * 220 * (i + k) / OUT_RATE)))
                           for k in range(m))
            time.sleep(m / OUT_RATE * self.rtf)


async def serve(backend, path: str, parent: int | None = None) -> None:
    lock = asyncio.Lock()
    started = time.monotonic()
    count = {'synth': 0, 'cancelled': 0, 'dropped_queued': 0}

    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            req = json.loads((await reader.readline()).decode('utf-8') or '{}')
        except Exception:  # noqa: BLE001
            writer.close()
            return
        op = req.get('op')
        try:
            if op == 'health':
                info = {'ok': True, 'backend': backend.name, 'pid': os.getpid(), 'uptime_s': round(time.monotonic() - started, 1),
                        'voices': backend.voices, 'default_voice': backend.default_voice, **count}
                writer.write(frame(b'M', json.dumps(info, ensure_ascii=False).encode()))
                await writer.drain()
                return
            if op != 'synth' or not isinstance(req.get('text'), str):
                writer.write(frame(b'X', b'{"error": "bad_request"}'))
                await writer.drain()
                return
            async with lock:
                if reader.at_eof():
                    # T4.100: client đã đóng trong lúc xếp hàng (vd bản soạn bị huỷ): không chiếm GPU cho câu bỏ đi
                    count['dropped_queued'] += 1
                    return
                count['synth'] += 1
                writer.write(frame(b'M', json.dumps({'sample_rate': OUT_RATE, 'format': 's16le'}).encode()))
                await writer.drain()
                loop = asyncio.get_running_loop()
                q: asyncio.Queue = asyncio.Queue()
                stop = threading.Event()
                t0 = time.monotonic()

                def produce():
                    try:
                        for pcm in backend.synth(req['text'], req.get('voice'), stop):
                            loop.call_soon_threadsafe(q.put_nowait, pcm)
                        loop.call_soon_threadsafe(q.put_nowait, None)
                    except Exception as e:  # noqa: BLE001
                        loop.call_soon_threadsafe(q.put_nowait, e)

                th = threading.Thread(target=produce, daemon=True)
                th.start()

                gone = []

                async def watch_eof():
                    await reader.read()          # trả b'' khi client đóng: dừng sinh ngay, không đợi lần ghi sau
                    gone.append(True)
                    stop.set()
                watcher = asyncio.ensure_future(watch_eof())
                first = None
                nbytes = 0
                try:
                    while (item := await q.get()) is not None:
                        if isinstance(item, Exception):
                            writer.write(frame(b'X', json.dumps({'error': type(item).__name__}).encode()))
                            await writer.drain()
                            return
                        first = first if first is not None else time.monotonic() - t0
                        nbytes += len(item)
                        writer.write(frame(b'A', item))
                        await writer.drain()            # client đã ngắt -> ném lỗi -> dừng sinh tiếng
                    if gone:
                        raise ConnectionResetError('client đã đóng')
                    writer.write(frame(b'E', json.dumps({'first_s': first, 'total_s': time.monotonic() - t0,
                                                         'audio_ms': nbytes // 2 * 1000 // OUT_RATE}).encode()))
                    await writer.drain()
                except (ConnectionError, BrokenPipeError):
                    count['cancelled'] += 1
                finally:
                    stop.set()
                    watcher.cancel()
                    await asyncio.to_thread(th.join, 30)
        except (ConnectionError, BrokenPipeError):
            pass
        finally:
            try:
                writer.close()
            except Exception:  # noqa: BLE001
                pass

    remove_stale_socket(path)
    old = os.umask(0o177)
    try:
        server = await asyncio.start_unix_server(handle, path=path)
    finally:
        os.umask(old)
    ino = _socket_inode(path)

    def on_term(*_):
        if _socket_inode(path) == ino:
            try:
                os.unlink(path)
            except OSError:
                pass
        os._exit(0)
    signal.signal(signal.SIGTERM, on_term)
    threading.Thread(target=watchdog, args=(parent, path, ino), daemon=True).start()
    print(json.dumps({'ready': True, 'socket': path, 'backend': backend.name, 'pid': os.getpid()}), flush=True)
    async with server:
        await server.serve_forever()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--socket', required=True)
    ap.add_argument('--device', default='cuda')
    ap.add_argument('--voice', default='Ngọc Huyền')
    ap.add_argument('--fake', action='store_true')
    ap.add_argument('--parent-pid', type=int)
    a = ap.parse_args()
    if a.parent_pid:
        die_with_parent(a.parent_pid)              # đặt trước khi nạp model: cha chết lúc đang nạp cũng thoát
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    backend = FakeBackend() if a.fake else RealBackend(a.device, a.voice)
    if not a.fake:   # làm nóng: lượt đầu không chậm
        for _ in backend.synth('Xin chào.', None, threading.Event()):
            pass
    try:
        asyncio.run(serve(backend, a.socket, a.parent_pid))
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
