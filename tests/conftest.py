"""Chạy offline mặc định, kể cả khi ai đó chọn nhầm test live_api."""
import pytest


def pytest_addoption(parser):
    parser.addoption("--allow-live-api", action="store_true", default=False,
                     help="Chỉ dùng sau khi kiểm tra quyền gửi dữ liệu và ngân sách team")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--allow-live-api"):
        skip = pytest.mark.skip(reason="API thật tắt mặc định")
        for item in items:
            if "live_api" in item.keywords:
                item.add_marker(skip)
