"""Allowlist tham số request theo model (T4.75); thuần, không key/mạng."""
from copy import deepcopy
import re


def validate_model_requests(value):
    if not isinstance(value, dict) or len(value) > 64:
        raise ValueError('brain.model_requests phải là bảng, tối đa 64 model')
    for model, options in value.items():
        if not isinstance(model, str) or not re.fullmatch(r'claude-[A-Za-z0-9_.:-]{1,128}', model):
            raise ValueError('brain.model_requests có tên model không hợp lệ')
        if not isinstance(options, dict) or set(options) - {'thinking', 'output_config'}:
            # Bao gồm temperature/top_p/top_k; không cho chèn model/messages/key.
            raise ValueError('brain.model_requests có tham số không được hỗ trợ')
        if 'thinking' in options and options['thinking'] != {'type': 'disabled'}:
            raise ValueError('brain.model_requests chỉ hỗ trợ thinking disabled')
        if 'output_config' in options:
            output = options['output_config']
            if (not isinstance(output, dict) or set(output) != {'effort'}
                    or not isinstance(output['effort'], str)
                    or output['effort'] not in {'low', 'medium', 'high'}):
                raise ValueError('brain.model_requests effort phải là low/medium/high')
        if model.startswith('claude-haiku-5-5') and options.get('thinking') != {'type': 'disabled'}:
            raise ValueError('Haiku 5.5 cần thinking disabled')
    return deepcopy(value)


def options_for_model(model, model_requests=None):
    table = validate_model_requests({} if model_requests is None else model_requests)
    options = table.get(model, table.get('claude-haiku-5-5', {}) if model.startswith('claude-haiku-5-5') else {})
    if model.startswith('claude-haiku-5-5') and options.get('thinking') != {'type': 'disabled'}:
        # Không để caller bỏ qua config rồi vô tình dùng thinking mặc định.
        raise ValueError('Haiku 5.5 cần cấu hình thinking disabled trước khi gửi')
    return options
