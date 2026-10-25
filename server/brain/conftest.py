"""Cô lập kho nhớ mặc định của factory khi config L-41 mở cờ tổng.

Các test MemoryStore vẫn dùng class thật/tệp tạm riêng. Chỉ dependency mặc định
của RuntimeFactory được đưa sang tmp_path; không bao giờ cleanup data/memory thật.
"""
import sys

import pytest


def pytest_addoption(parser):
    parser.addoption('--run-l63-schedules', action='store_true', default=False,
                     help='Chạy thêm các lịch tích hợp fake 69/Q7/Q8/Q11 (khoảng 3 phút).')


def pytest_configure(config):
    config.addinivalue_line('markers',
                           'l63_schedule: lịch fake đầy đủ qua adapter QA, chạy riêng có opt-in')


def pytest_collection_modifyitems(config, items):
    if config.getoption('--run-l63-schedules'):
        return
    skip = pytest.mark.skip(reason='Lịch tích hợp dài; bật --run-l63-schedules để chạy')
    for item in items:
        if item.get_closest_marker('l63_schedule') is not None:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def runtime_memory_in_test_directory(monkeypatch, tmp_path):
    # Pytest có thể thu test dưới brain.* và server.brain.* cùng một lượt.
    # Vá tất cả alias đã được collection nạp; không thay class MemoryStore thật.
    from server.brain import runtime
    modules = {runtime}
    modules.update(sys.modules[name] for name in ('brain.runtime', 'server.brain.runtime')
                   if name in sys.modules)
    for module in modules:
        store_class = module.MemoryStore

        def isolated_store(_configured_path, *args, _store_class=store_class, **kwargs):
            return _store_class(tmp_path / 'runtime-memory', *args, **kwargs)

        monkeypatch.setattr(module, 'MemoryStore', isolated_store)
