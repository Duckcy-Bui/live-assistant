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
                                           'whisper_not_warmed', 'vieneu_worker_None', 'vieneu_pid_invalid',
                                           'no_gpu', 'problems'])
    assert H.measure_ready(None) == (False, ['health_invalid'])
    assert H.measure_ready({'status': 'ready', 'models': 'x', 'gpu': {'free_mib': '4000'}})[0] is False


@pytest.fixture
def measurement_fixture(monkeypatch):
    """Chỉ dict sẵn có; cấm mọi đường tự đo/nạp trong nhóm kiểm C3."""
    def forbidden(*args, **kwargs):
        raise AssertionError('C3 chỉ được đọc fixture')
    for name in ('health', 'gpu_info', 'warmup'):
        monkeypatch.setattr(H, name, forbidden)
    return {'status': 'ready', 'models': {m: 'loaded' for m in ('whisper', 'silero', 'vieneu')},
            'warmup': {'whisper_text_ok': True}, 'vieneu': {'state': 'ready', 'pid': 123},
            'gpu': {'free_mib': 500}, 'problems': []}


@pytest.mark.parametrize('case,expected', [
    ('valid_fixture', True), ('degraded', False), ('missing_pid', False),
    ('bool_pid', False), ('string_pid', False), ('negative_pid', False),
    ('null_problems', False), ('string_problems', False), ('missing_problems', False),
])
def test_measure_ready_c3_original_nine(measurement_fixture, case, expected):
    h = measurement_fixture
    if case == 'degraded': h['status'] = 'degraded'
    elif case == 'missing_pid': h['vieneu'].pop('pid')
    elif case == 'bool_pid': h['vieneu']['pid'] = True
    elif case == 'string_pid': h['vieneu']['pid'] = 'fixture'
    elif case == 'negative_pid': h['vieneu']['pid'] = -1
    elif case == 'null_problems': h['problems'] = None
    elif case == 'string_problems': h['problems'] = ''
    elif case == 'missing_problems': h.pop('problems')
    ok, why = H.measure_ready(h)
    assert ok is expected
    assert bool(why) is not expected


@pytest.mark.parametrize('pid', [None, 0, False, 123.0, '', [], {}, -100])
def test_measure_ready_c3_rejects_other_invalid_pids(measurement_fixture, pid):
    measurement_fixture['vieneu']['pid'] = pid
    ok, why = H.measure_ready(measurement_fixture)
    assert ok is False and why == ['vieneu_pid_invalid']


@pytest.mark.parametrize('problems', [False, 0, (), {}, ['worker_failed'], 'worker_failed'])
def test_measure_ready_c3_requires_empty_list(measurement_fixture, problems):
    measurement_fixture['problems'] = problems
    assert H.measure_ready(measurement_fixture) == (False, ['problems'])


@pytest.mark.parametrize('pid', [1, 2147483647])
def test_measure_ready_c3_accepts_positive_integer(measurement_fixture, pid):
    measurement_fixture['vieneu']['pid'] = pid
    assert H.measure_ready(measurement_fixture) == (True, [])


@pytest.mark.gpu
def test_real_warmup_and_health():
    if not has_gpu():
        pytest.skip('không có GPU')
    rep = H.warmup()
    h = H.health()
    assert h['models']['whisper'] == 'loaded' and h['models']['silero'] == 'loaded'
    assert h['ready'] and rep['whisper_text_ok'] and rep['whisper_after_warm_ms'] < 1000
    assert H.warmup() is rep, 'gọi lại không nạp lại'
