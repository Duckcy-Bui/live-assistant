"""Đường dẫn key riêng đã được chỉ định (T4.47/T4.69); không đọc file."""
from pathlib import Path
import re

SHOP_KEY_PATH = '~/.config/shopaikey/live-assistant.key'
BRAIN_KEY_PATH = '~/.config/shopaikey/live-assistant-brain.key'
BRAIN_KEY_PATHS = (SHOP_KEY_PATH, BRAIN_KEY_PATH)
MODEL_KEY_PATHS = {
    'claude-haiku-4-5-20251001': SHOP_KEY_PATH,
    'claude-sonnet-5-5': SHOP_KEY_PATH,
    'claude-haiku-5-5': BRAIN_KEY_PATH,
}


def brain_key_path(value):
    """Chỉ kiểm tên đường dẫn; không stat/resolve/open key hoặc dò đường dự phòng."""
    if not isinstance(value, (str, Path)):
        raise ValueError('brain.key_path không hợp lệ')
    path = Path(value).expanduser()
    if path not in {Path(item).expanduser() for item in BRAIN_KEY_PATHS}:
        raise ValueError('brain.key_path phải đúng một trong hai đường dẫn được chỉ định')
    return path


def validate_model_key_paths(value):
    """L-48: một model/một tệp; ba model UI có routing đã chốt, không fallback."""
    if not isinstance(value, dict) or len(value) > 64:
        raise ValueError('brain.model_key_paths phải là bảng tối đa 64 model')
    result = dict(MODEL_KEY_PATHS)
    for model, path in value.items():
        if not isinstance(model, str) or not re.fullmatch(r'claude-[A-Za-z0-9_.:-]{1,128}', model):
            raise ValueError('brain.model_key_paths có model không hợp lệ')
        selected = brain_key_path(path)
        required = next((path for family, path in MODEL_KEY_PATHS.items()
                         if model == family or model.startswith(family + '-')), None)
        if required is not None and selected != brain_key_path(required):
            raise ValueError('brain.model_key_paths không khớp key của model đã chốt L-48')
        result[model] = str(path)
    return result


def model_key_path(model, paths, fallback):
    if model in paths: return paths[model]
    for family in ('claude-haiku-5-5', 'claude-sonnet-5-5'):
        if model.startswith(family + '-') and family in paths: return paths[family]
    return fallback
