"""T4.25: giữ chỗ khác tiền ước tính sau hủy; không giả tokenizer chính thức."""
import math
from .costs import estimate
from .providers import ProviderError, Usage


def jpeg_dimensions(data):
    """Chỉ đọc marker JPEG trong RAM; không decode/lưu ảnh."""
    if not data.startswith(b'\xff\xd8') or len(data) > 2_000_000:
        raise ProviderError('invalid_frame')
    i = 2
    while i + 4 <= len(data):
        if data[i] != 255:
            raise ProviderError('invalid_frame')
        while i < len(data) and data[i] == 255:
            i += 1
        if i >= len(data): break
        marker = data[i]; i += 1
        if marker in {0xD8, 0xD9, 0x01} or 0xD0 <= marker <= 0xD7:
            continue
        if i + 2 > len(data): break
        length = int.from_bytes(data[i:i+2], 'big')
        if length < 2 or i + length > len(data): break
        if marker in {0xC0, 0xC1, 0xC2} and length >= 8:
            h = int.from_bytes(data[i+3:i+5], 'big')
            w = int.from_bytes(data[i+5:i+7], 'big')
            if not 0 < w <= 1280 or not 0 < h <= 1280:
                raise ProviderError('frame_dimensions')
            return w, h
        if marker == 0xDA: break
        i += length
    raise ProviderError('invalid_frame')


def request_input_bound(prompt, system, image, history):
    # Dự phòng theo byte UTF-8 + envelope; ảnh JPEG <=1280px dự phòng theo diện tích (tối thiểu1600 token).
    # Đây là ước tính admission, không phải hoá đơn; usage vượt dự phòng vẫn ghi đủ.
    input_bound = 256 + len(prompt.encode()) + len(system.encode())
    input_bound += sum(len(m['content'].encode()) + 128 for m in history)
    if image is not None:
        width, height = jpeg_dimensions(image)
        input_bound += max(1600, math.ceil(width * height / 512) + 128)
    return input_bound


def reserve_request(rate, prompt, system, image, history, max_tokens, exchange=3250):
    input_bound = request_input_bound(prompt, system, image, history)
    conservative = dict(rate)
    conservative['input'] = max(rate['input'], rate.get('cacheWrite') or 0, rate.get('cacheRead') or 0)
    return estimate(Usage(input_bound, max_tokens), conservative,
                    adjustment=rate.get('adjustment', 1), credit_to_vnd=exchange)['vnd']


def streamed_tokens(byte_count):
    # Không có tokenizer Claude tại máy. Ước lượng theo toàn bộ UTF-8, không theo số chunk.
    # Usage message_delta được ưu tiên; đây chỉ là ước tính khi stream bị cắt trước usage cuối.
    return math.ceil(byte_count / 3)


def interrupted_usage(last_usage, usage_source, output_bytes, bytes_at_usage, input_bound):
    if last_usage is None:
        return Usage(input_bound, streamed_tokens(output_bytes)), {
            'input_source': 'request_bound', 'output_source': 'stream_utf8_div3'}
    zero_input = last_usage.input_tokens + last_usage.cache_read_tokens + last_usage.cache_write_tokens == 0
    if usage_source == 'message_start':
        output = max(last_usage.output_tokens, streamed_tokens(output_bytes))
        output_source = 'stream_utf8_div3' if output_bytes else 'message_start'
    else:
        extra = output_bytes - bytes_at_usage
        output = last_usage.output_tokens + streamed_tokens(extra)
        output_source = 'usage_plus_stream_utf8_div3' if extra else 'usage'
    return Usage(input_bound if zero_input else last_usage.input_tokens, output, last_usage.cache_read_tokens, last_usage.cache_write_tokens), {
        'input_source': 'request_bound_zero_usage' if zero_input else 'usage', 'output_source': output_source}
