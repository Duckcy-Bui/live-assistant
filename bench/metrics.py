"""Tổng hợp số đo; không gọi API, không ghi nội dung hội thoại."""
import math
from statistics import median


def elapsed_ms(start_ns: int, end_ns: int) -> float:
    """Hai mốc cùng đồng hồ monotonic_ns/perf_counter_ns, cùng tiến trình."""
    if end_ns < start_ns:
        raise ValueError("Mốc kết thúc phải sau mốc bắt đầu")
    return (end_ns - start_ns) / 1_000_000


def summarize_ms(samples: list[float | None]) -> dict:
    """None = lỗi/chưa đo; p95 dùng nearest-rank, không thay None bằng 0."""
    values = sorted(x for x in samples if x is not None)
    if any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError("Độ trễ phải hữu hạn và không âm")
    return {
        "unit": "ms", "n_total": len(samples), "n_ok": len(values),
        "n_missing": len(samples) - len(values),
        "median": median(values) if values else None,
        "p95": values[math.ceil(.95 * len(values)) - 1] if values else None,
        "max": max(values) if values else None,
    }
