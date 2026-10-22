"""Đường dẫn key riêng đã được chỉ định (T4.47/T4.69); không đọc file."""
from pathlib import Path

SHOP_KEY_PATH = '~/.config/shopaikey/live-assistant.key'
BRAIN_KEY_PATH = '~/.config/shopaikey/live-assistant-brain.key'
BRAIN_KEY_PATHS = (SHOP_KEY_PATH, BRAIN_KEY_PATH)


def brain_key_path(value):
    """Chỉ kiểm tên đường dẫn; không stat/resolve/open key hoặc dò đường dự phòng."""
    if not isinstance(value, (str, Path)):
        raise ValueError('brain.key_path không hợp lệ')
    path = Path(value).expanduser()
    if path not in {Path(item).expanduser() for item in BRAIN_KEY_PATHS}:
        raise ValueError('brain.key_path phải đúng một trong hai đường dẫn được chỉ định')
    return path
