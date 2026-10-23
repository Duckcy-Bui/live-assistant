"""T5.20: app thật, Whisper thật, brain giả, TTS giả hoặc VieNeu trong máy. Chỉ chạy sau GO GPU.

Không có cờ bật brain hoặc TTS shop thật. Chỉ phục vụ ảnh tự tạo trong tests/fixtures.
"""
import argparse
import asyncio
from dataclasses import replace
import shlex
import struct
import tomllib
import ipaddress
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def describe(port=8770, tts_mode='fake'):
    if tts_mode not in ('fake', 'vieneu'):
        raise ValueError('TTS soak chỉ fake hoặc vieneu')
    if not 1024 <= port <= 65535:
        raise ValueError('Cổng test không hợp lệ')
    return {'host': '127.0.0.1', 'port': port, 'voice': 'real', 'brain': 'fake', 'tts': 'fake' if tts_mode == 'fake' else 'vieneu_local+shop_guard+piper',
            'fixtures_dir': str(ROOT / 'tests/fixtures'), 'paid_api_calls': 0,
            'requires': ['T4.33', 'T5.15', 'T5.16', 'T5.17', 'T5.18', *(['T4.40'] if tts_mode == 'vieneu' else []), 'la-lead GO GPU'],
            'state': 'PREPARED_NOT_RUN'}


def loopback_only(event, args):
    """Audit hook trong tiến trình soak: chặn DNS/connect ra ngoài loopback, kể cả provider gọi nhầm."""
    if event == 'socket.getaddrinfo':
        host = args[0]
    elif event == 'socket.connect':
        address = args[1]
        if not isinstance(address, tuple):  # AF_UNIX nội bộ (GNOME/CUDA).
            return
        host = address[0]
    else:
        return
    if isinstance(host, bytes):
        host = host.decode('ascii')
    if host == 'localhost':
        return
    try:
        if ipaddress.ip_address(host).is_loopback:
            return
    except ValueError:
        pass
    raise PermissionError('Soak chỉ được kết nối loopback; không API/download')


class ShopGuard:
    """Giữ vị trí/mốc hedge của shop, tuyệt đối không tạo client hoặc đọc key."""
    name, sample_rate, cancel_billing = 'openai', 24000, 'free'
    sends_text_out = True  # Giả lập đúng notice tts_text_sent; không gửi chữ thật ra ngoài.

    def __init__(self, counters):
        self.counters = counters

    async def synth(self, text, meta=None):
        self.counters['calls'] += 1
        if meta is not None:
            meta.update(engine=self.name, model='offline-guard', cost_final=True)
        await asyncio.Event().wait()  # đợi VieNeu/Piper thắng rồi huỷ; không giả audio shop.
        yield b''

    def cost_vnd(self, *_args, **_kwargs):
        return 0.0


def worker_socket_path(run_dir):
    path = str(Path(run_dir) / 'v.sock')
    if len(path.encode('utf-8')) >= 108:
        raise ValueError('Socket VieNeu cần dưới108byte; chọn run-dir ngắn trong dự án')
    return path


async def probe_worker(socket_path):
    """Chỉ đọc health qua Unix socket, không mở phiên synth hay API."""
    async def read():
        reader, writer = await asyncio.open_unix_connection(socket_path)
        try:
            writer.write(b'{"op":"health"}\n')
            await writer.drain()
            head = await reader.readexactly(5)
            size = struct.unpack('<I', head[1:])[0]
            if head[:1] != b'M' or size > 65536:
                raise ValueError('Health frame sai')
            info = json.loads(await reader.readexactly(size))
            return {key: info.get(key) for key in ('pid', 'uptime_s', 'synth', 'cancelled', 'voices')}
        finally:
            writer.close()
            await writer.wait_closed()
    return await asyncio.wait_for(read(), 1)


def vieneu_config(run_dir):
    """Chỉ gọi lúc execute; thiếu T4.40/chain/cache thì dừng trước khi nạp model."""
    from server.voice.tts import vieneu_local  # noqa: F401 - interface phải được lead gộp
    run_dir = Path(run_dir).resolve()
    if not run_dir.is_relative_to(ROOT) or not run_dir.is_dir():
        raise ValueError('run-dir phải có sẵn trong cây dự án')
    socket_path = worker_socket_path(run_dir)
    conf = tomllib.loads((ROOT / 'config/config.toml').read_text())
    chain = conf.get('tts', {}).get('chain', [])
    if [item.get('engine') for item in chain] != ['vieneu_local', 'openai', 'piper']:
        raise ValueError('Cần chain L-37 đã gộp: VieNeu → openai → Piper')
    primary = chain[0]
    python = Path(primary.get('worker_python', '~/.cache/la-voice-ttsr/venv-vieneu/bin/python')).expanduser()
    if not python.is_file():
        raise ValueError('Thiếu python VieNeu đã cài trong cache')
    wrapper = run_dir / 'vieneu-python'
    wrapper.write_text('#!/bin/bash\nexec ' + shlex.quote(str(python)) + ' ' +
                       shlex.quote(str(ROOT / 'bench/soak_worker.py')) + ' "$@"\n')
    wrapper.chmod(0o700)
    primary.update(worker_python=str(wrapper), worker_socket=socket_path)
    return conf


class VoiceMetrics:
    def __init__(self):
        self.guard = {'calls': 0}
        self.tts = {'engines': {}, 'errors': 0, 'nonzero_cost': 0, 'fallbacks': 0, 'text_sent_notices': 0}
        self.speech_starts = []

    def record(self, event):
        if not isinstance(event, dict):
            return
        if event.get('type') == 'user.speech_start':
            wall_ms, mono_ns = time.time()*1000, time.monotonic_ns()
            detected_ns = event.get('t_mono_ns')
            self.speech_starts.append({k: event.get(k) for k in
                ('turn','speech_start_ms','barge_in','prev_state','t_mono_ns')})
            self.speech_starts[-1]['detected_server_ms'] = (wall_ms-(mono_ns-detected_ns)/1e6
                if type(detected_ns) is int and detected_ns<=mono_ns else None)
            self.speech_starts = self.speech_starts[-100:]
        if event.get('type') == 'voice.cost':
            if event.get('vnd', 0) != 0:
                self.tts['nonzero_cost'] += 1
            if event.get('audio_ms', 0) > 0:
                engine = event.get('engine', 'unknown')
                self.tts['engines'][engine] = self.tts['engines'].get(engine, 0) + 1
        elif event.get('type') == 'voice.error' and event.get('stage') == 'tts':
            self.tts['errors'] += 1
        elif event.get('type') == 'voice.notice' and event.get('code') == 'tts_text_sent':
            self.tts['text_sent_notices'] += 1
        elif event.get('type') == 'voice.notice' and event.get('code') == 'provider_fallback':
            self.tts['fallbacks'] += 1


def create_soak_app(port=8770, tts_mode='fake', run_dir=None):
    describe(port, tts_mode)
    # Cache thiếu thì fail, không tự download model.
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    from server.app.wiring import voice_factory, brain_factory, voice_meta
    from server.app.ws import AppConfig, create_app
    from server.app.inhibit import default_inhibit_cmd
    monitor = VoiceMetrics()
    conf = {'voice': {'end_of_turn_silence_ms': 5000, 'half_duplex': False},
            'brain': {'policy': {'observe': False, 'memory': False}}}
    if tts_mode == 'vieneu':
        conf = vieneu_config(run_dir)
        conf.setdefault('voice', {}).update(end_of_turn_silence_ms=5000, half_duplex=False)
        conf.setdefault('brain', {}).setdefault('policy', {}).update(observe=False, memory=False)
        from server.voice.tts import register
        register('openai', lambda *_a, **_kw: ShopGuard(monitor.guard))
        register('gemini', lambda *_a, **_kw: ShopGuard(monitor.guard))
    override = 'fake' if tts_mode == 'fake' else None
    original_vf = voice_factory('real', tts_engine=override, conf=conf)

    def vf(hooks):
        async def emit(event):
            monitor.record(event)
            await hooks.emit(event)
        return original_vf(replace(hooks, emit=emit))
    bf = brain_factory('fake', conf=conf)
    meta = voice_meta('real', conf=conf, tts_engine=override)
    cfg = AppConfig(port=port, fixtures_dir=ROOT / 'tests/fixtures', health=meta['health'],
                    features={'barge_in': meta['barge_in']},
                    privacy={'llm': 'không gửi ra ngoài (fake soak)',
                             'tts': 'trong máy; shop bị chặn (soak)' if tts_mode == 'vieneu' else 'không gửi ra ngoài (fake soak)'})
    # Giữ mặc định đã duyệt, không tự chọn chặn khoá màn hình.
    cfg.inhibit_cmd = default_inhibit_cmd('suspend')
    cfg.inhibit_mode = 'suspend'
    cfg.control_token_path = None  # Không tạo/sửa token dưới ~/.config.
    app = create_app(cfg, vf, bf)
    import subprocess
    source_revision = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    from starlette.routing import Route
    from starlette.responses import JSONResponse

    async def metrics(_request):
        health = await asyncio.to_thread(meta['health']) if meta['health'] else {}
        worker = health.get('vieneu')
        detail, error = None, None
        if worker and worker.get('state') == 'ready':
            try:
                detail = await probe_worker(worker['socket'])
            except (OSError, ValueError, asyncio.TimeoutError, asyncio.IncompleteReadError) as exc:
                error = type(exc).__name__
        return JSONResponse({'worker': worker, 'worker_detail': detail, 'worker_probe_error': error,
                             'guard': monitor.guard, 'tts': monitor.tts,
                             'speech_starts': monitor.speech_starts,
                             'probe': {'voice':'real','vad':'silero_onnx_cpu','brain':'fake',
                                       'tts_mode':tts_mode,'source_revision':source_revision}})

    app.router.routes.insert(0, Route('/soak-metrics', metrics))
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8770)
    parser.add_argument('--tts-mode', choices=('fake', 'vieneu'), default='fake')
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--execute', action='store_true', help='Chỉ dùng sau GO GPU và đủ bản gộp')
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps(describe(args.port, args.tts_mode), ensure_ascii=False))
        return
    sys.addaudithook(loopback_only)
    import uvicorn
    uvicorn.run(create_soak_app(args.port, args.tts_mode, args.run_dir), host='127.0.0.1', port=args.port, ws_ping_interval=None,
                ws_max_size=2_100_000, log_level='warning')


if __name__ == '__main__':
    main()
