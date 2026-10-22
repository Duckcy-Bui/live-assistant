import pytest
from conftest import has_gpu

from server.voice import health as H


@pytest.fixture(autouse=True)
def clean_state():
    saved = dict(H._state), H._gpu_cache
    yield
    H._state.clear(); H._state.update(saved[0]); H._gpu_cache = saved[1]


def fake_gpu(monkeypatch, free):
    info = {'name': 'GPU giả', 'total_mib': 6144, 'used_mib': 6144 - free, 'free_mib': free, 'driver': 'x',
            'process_mib': 2180}
    monkeypatch.setattr(H, 'gpu_info', lambda force=False: info)


def set_state(status, **models):
    H._state.update(status=status, models=models, warmup={'total_ms': 1}, errors=[])


def test_cold_not_ready(monkeypatch):
    fake_gpu(monkeypatch, 4000)
    H._reset_for_test()
    h = H.health()
    assert h['ready'] is False and h['status'] == 'cold'


def test_ready_and_degraded(monkeypatch):
    fake_gpu(monkeypatch, 4000)
    set_state('ready', whisper='loaded', silero='loaded', piper='loaded')
    assert H.health()['status'] == 'ready' and H.health()['ready']
    set_state('ready', whisper='loaded', silero='loaded', piper='error')
    h = H.health()
    assert h['status'] == 'degraded' and h['ready'] is True       # thiếu Piper: vẫn chạy được, mất tầng dự phòng
    fake_gpu(monkeypatch, 300)
    set_state('ready', whisper='loaded', silero='loaded', piper='loaded')
    h = H.health()
    assert h['status'] == 'degraded' and any('VRAM' in p for p in h['problems'])


def test_no_gpu_is_error(monkeypatch):
    monkeypatch.setattr(H, 'gpu_info', lambda force=False: None)
    set_state('ready', whisper='loaded', silero='loaded', piper='loaded')
    h = H.health()
    assert h['ready'] is False and h['status'] == 'error'


@pytest.mark.gpu
def test_real_warmup_and_health():
    if not has_gpu():
        pytest.skip('không có GPU')
    rep = H.warmup()
    h = H.health()
    assert h['models']['whisper'] == 'loaded' and h['models']['silero'] == 'loaded'
    assert h['ready'] and rep['whisper_text_ok'] and rep['whisper_after_warm_ms'] < 1000
    assert H.warmup() is rep, 'gọi lại không nạp lại'
