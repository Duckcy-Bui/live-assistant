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


class FakeSup:
    def __init__(self, state, pid=4242):
        self.state, self.pid = state, pid

    def health(self):
        return {'state': self.state, 'pid': self.pid, 'restarts': 0, 'ready_ms': 6500, 'last_error': None}


def test_measure_ready_is_stricter_than_ready(monkeypatch):
    """voice.md mục 18: /ready cho cả 'degraded' (nói bằng shop/Piper); đo T5.70 chỉ hợp lệ khi VieNeu sẵn sàng."""
    fake_gpu(monkeypatch, 4000)

    def full(vieneu_state='ready', vieneu_model='loaded', text_ok=True, pid=4242):
        H._state.update(status='ready', models={'whisper': 'loaded', 'silero': 'loaded', 'piper': 'not_used',
                                                'vieneu': vieneu_model},
                        warmup={'total_ms': 1, 'whisper_text_ok': text_ok}, errors=[])
        H._state['vieneu_sup'] = FakeSup(vieneu_state, pid)
        return H.health()

    h = full()
    assert h['ready'] and H.measure_ready(h) == (True, [])
    h = full(vieneu_state='restarting', pid=None)
    assert h['ready'] is True and h['status'] == 'degraded', '/ready vẫn 200: tầng sau nói được'
    ok, why = H.measure_ready(h)
    assert not ok and 'status_degraded' in why and 'vieneu_worker_restarting' in why
    ok, why = H.measure_ready(full(vieneu_model='not_used'))
    assert not ok and 'vieneu_not_used' in why, 'chuỗi không có VieNeu: không đo'
    ok, why = H.measure_ready(full(text_ok=False))
    assert not ok and why == ['whisper_not_warmed']
    fake_gpu(monkeypatch, 300)
    ok, why = H.measure_ready(full())
    assert not ok and 'low_vram' in why
    H._reset_for_test()
    ok, why = H.measure_ready(H.health())
    assert not ok and 'status_cold' in why
    # fail-closed với dữ liệu thiếu/sai kiểu (vd JSON lạ từ GET /health)
    assert H.measure_ready({}) == (False, ['status_None', 'whisper_None', 'silero_None', 'vieneu_None',
                                           'whisper_not_warmed', 'vieneu_worker_None', 'no_gpu'])
    assert H.measure_ready(None) == (False, ['health_invalid'])
    assert H.measure_ready({'status': 'ready', 'models': 'x', 'gpu': {'free_mib': '4000'}})[0] is False


@pytest.mark.gpu
def test_real_warmup_and_health():
    if not has_gpu():
        pytest.skip('không có GPU')
    rep = H.warmup()
    h = H.health()
    assert h['models']['whisper'] == 'loaded' and h['models']['silero'] == 'loaded'
    assert h['ready'] and rep['whisper_text_ok'] and rep['whisper_after_warm_ms'] < 1000
    assert H.warmup() is rep, 'gọi lại không nạp lại'
