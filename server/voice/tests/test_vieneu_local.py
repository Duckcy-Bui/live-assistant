"""T4.40 (L-37): engine vieneu_local + worker riêng. Chạy worker ở chế độ --fake bằng python hiện tại: không GPU,
không model, không mạng, không tốn tiền."""
import asyncio
import json
import os
import shutil
import struct
import sys
import tempfile
import time

import pytest

from server.voice.config import TtsConfig
from server.voice.tests.test_speaker import Delayed, run_hedge
from server.voice.tts import TtsError
from server.voice.tts import vieneu_local as vl
from server.voice.tts.vieneu_local import VieneuLocalTts, VieneuSupervisor

OUT_RATE = 24000


@pytest.fixture
def sockdir():
    d = tempfile.mkdtemp(prefix='lav-', dir='/tmp')   # đường dẫn Unix socket phải ngắn (<108 ký tự)
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def worker(sockdir, monkeypatch):
    """Tạo supervisor chạy worker --fake; tự dọn sau test."""
    made = []

    def make(name='w', env=None, python=sys.executable, start=True, wait=True):
        path = os.path.join(sockdir, f'{name}.sock')
        cfg = TtsConfig(engine='vieneu_local', model='vieneu-v3-turbo', voice='Ngọc Huyền', worker_python=python,
                        worker_socket=path, worker_device='cpu', worker_args=('--fake',))
        sup = VieneuSupervisor(python, path, 'cpu', 'Ngọc Huyền', ('--fake',), env=env or {})
        monkeypatch.setitem(vl._SUPERVISORS, path, sup)
        made.append(sup)
        if start:
            sup.start()
            if wait:
                assert sup.wait_ready(20), sup.health()
        return cfg, sup
    yield make
    for s in made:
        s.stop()


async def worker_health(path: str) -> dict:
    r, w = await asyncio.open_unix_connection(path)
    w.write(b'{"op": "health"}\n')
    await w.drain()
    head = await r.readexactly(5)
    body = await r.readexactly(struct.unpack('<I', head[1:])[0])
    w.close()
    assert head[:1] == b'M'
    return json.loads(body)


def fake_bytes(text: str) -> int:
    return int(len(text) * 0.07 * OUT_RATE) * 2


def test_worker_ready_and_health(worker):
    cfg, sup = worker()
    h = sup.health()
    assert h['state'] == 'ready' and h['pid'] and h['restarts'] == 0 and h['ready_ms'] is not None
    assert oct(os.stat(cfg.worker_socket).st_mode & 0o777) == '0o600'        # chỉ user hiện tại mở được
    info = asyncio.run(worker_health(cfg.worker_socket))
    assert info['ok'] and info['backend'] == 'fake' and info['pid'] == h['pid']
    assert 'Ngọc Huyền' in info['voices'] and info['synth'] == 0


def test_worker_env_offline(worker):
    _, sup = worker()
    env = open(f'/proc/{sup.health()["pid"]}/environ', 'rb').read().split(b'\0')
    assert b'HF_HUB_OFFLINE=1' in env


def test_stream_full_bytes_and_zero_cost(worker):
    cfg, _ = worker()
    eng = VieneuLocalTts(cfg)
    text = 'Xin chào, mình là trợ lý.'

    async def go():
        meta, chunks = {}, []
        async for c in eng.synth(text, meta):
            chunks.append(c)
        return meta, chunks
    meta, chunks = asyncio.run(go())
    assert len(chunks) > 1                                    # ra theo dòng chảy, không gom cả câu
    assert sum(map(len, chunks)) == fake_bytes(text)
    assert meta['engine'] == 'vieneu_local' and meta['cost_final'] is True
    assert eng.cost_vnd(text, 5000) == 0.0 and eng.cancel_billing == 'free'


def test_cancel_midway_stops_worker(worker):
    cfg, _ = worker()
    eng = VieneuLocalTts(cfg)

    async def go():
        it = eng.synth('Một câu rất dài để còn nhiều tiếng chưa sinh ra. ' * 4).__aiter__()
        await anext(it)
        await anext(it)
        await it.aclose()                                     # cuộc đua huỷ bản thua
        for _ in range(100):
            info = await worker_health(cfg.worker_socket)
            if info['cancelled']:
                return info
            await asyncio.sleep(0.02)
        return info
    info = asyncio.run(go())
    assert info['synth'] == 1 and info['cancelled'] == 1


def test_worker_dies_then_restarts(worker, monkeypatch):
    monkeypatch.setattr(vl, 'RESTART_BACKOFF_S', (0.05,))
    cfg, sup = worker(env={'LA_FAKE_DIE_AFTER_REQUESTS': '1'})
    pid0 = sup.health()['pid']
    eng = VieneuLocalTts(cfg)

    async def go():
        async for _ in eng.synth('Câu làm worker chết.'):
            pass
    with pytest.raises(TtsError) as ei:
        asyncio.run(go())
    assert ei.value.retryable                                 # tầng sau vẫn được thử
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and not (sup.restarts == 1 and sup.state == 'ready'):
        time.sleep(0.02)
    h = sup.health()
    assert h['state'] == 'ready' and h['restarts'] == 1 and h['pid'] not in (None, pid0), h
    assert 'mã 3' in h['last_error']
    assert asyncio.run(worker_health(cfg.worker_socket))['ok']


def test_missing_python_marks_failed_and_raises_unavailable(worker):
    cfg, sup = worker(python='/khong-co/venv/bin/python', wait=False)
    sup.wait_ready(0.5)
    for _ in range(100):
        if sup.state == 'failed':
            break
        time.sleep(0.01)
    assert sup.state == 'failed' and 'không thấy python' in sup.health()['last_error']
    eng = VieneuLocalTts(cfg)

    async def go():
        async for _ in eng.synth('Xin chào.'):
            pass
    t = time.monotonic()
    with pytest.raises(TtsError) as ei:
        asyncio.run(go())
    assert ei.value.kind == 'unavailable' and ei.value.retryable and time.monotonic() - t < 0.2


def test_not_ready_engine_starts_worker_but_does_not_wait(worker):
    cfg, sup = worker(start=False)
    eng = VieneuLocalTts(cfg)

    async def go():
        async for _ in eng.synth('Xin chào.'):
            pass
    with pytest.raises(TtsError) as ei:
        asyncio.run(go())
    assert ei.value.kind == 'unavailable'
    assert sup.wait_ready(20) and sup.state == 'ready'       # lần synth đầu đã khởi động worker


# ---------- cuộc đua L-29 với mốc thật của L-37 (1,0 s / 2,8 s) ----------

def l37_cfg(cfg: TtsConfig) -> TtsConfig:
    cfg.hedge_first_s, cfg.hedge_rest_s, cfg.timeout_s = (1.0, 2.8), (1.0, 5.0), 5.0
    return cfg


def test_race_vieneu_fast_wins_no_shop(worker):
    cfg, _ = worker()
    o, p = Delayed('openai', 0.0), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([VieneuLocalTts(cfg), o, p], cfg=l37_cfg(cfg))
    assert res.completed and o.calls == [] and p.calls == []
    cost = h.ev('voice.cost')
    assert [(c['engine'], c['vnd'], c['cost_status']) for c in cost] == [('vieneu_local', 0.0, 'final')]
    assert timing['tts_api_first_byte_ms'] - timing['tts_request_ms'] < 500


def test_race_vieneu_slow_shop_hedge_at_1_0s(worker):
    cfg, _ = worker(env={'LA_FAKE_FIRST_DELAY': '1.5'})
    o, p = Delayed('openai', 0.1), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([VieneuLocalTts(cfg), o, p], cfg=l37_cfg(cfg))
    lat = (timing['tts_api_first_byte_ms'] - timing['tts_request_ms']) / 1000
    assert 1.05 <= lat <= 1.45, lat                           # shop bắt đầu ở 1,0 s, byte đầu sau 0,1 s
    assert res.completed and p.calls == [] and h.ev('voice.notice')[0]['engine'] == 'openai'
    v = [c for c in h.ev('voice.cost') if c['engine'] == 'vieneu_local']
    assert v and all(c['vnd'] == 0.0 and c['cost_status'] == 'final' for c in v)   # bản thua trong máy: 0đ


def test_race_vieneu_unavailable_moves_on_immediately(worker):
    cfg, _ = worker(python='/khong-co/venv/bin/python', wait=False)
    o, p = Delayed('openai', 0.1), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([VieneuLocalTts(cfg), o, p], cfg=l37_cfg(cfg))
    lat = (timing['tts_api_first_byte_ms'] - timing['tts_request_ms']) / 1000
    assert lat < 0.5, lat                                     # không chờ mốc 1,0 s
    assert res.completed and p.calls == [] and h.ev('voice.notice')[0]['engine'] == 'openai'
