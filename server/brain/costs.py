"""Giá nhóm đã gồm ratio của shop; chỉ nhân adjustment có trong config."""
from decimal import Decimal
from .providers import Usage


def estimate(usage: Usage, rate: dict, *, adjustment=1, credit_to_vnd=3250):
    d = lambda x: Decimal(str(x))
    if rate.get("quotaType") != 0:
        raise ValueError("Spike chỉ hỗ trợ giá theo token")
    total = Decimal(0)
    for count, name in ((usage.input_tokens, "input"), (usage.output_tokens, "completion"),
                        (usage.cache_read_tokens, "cacheRead"), (usage.cache_write_tokens, "cacheWrite")):
        value = rate.get(name)
        if count and value is None:
            return None  # Không coi thiếu giá cache là miễn phí.
        if value is not None:
            value = d(value)
            if not value.is_finite() or value < 0:
                raise ValueError("Giá không hợp lệ")
            total += count * value
    factor, exchange = d(adjustment), d(credit_to_vnd)
    if not factor.is_finite() or not exchange.is_finite() or factor <= 0 or exchange <= 0:
        raise ValueError("Hệ số không hợp lệ")
    credit = total / 1_000_000 * factor
    return {"credit_usd": str(credit), "vnd": str(credit * exchange), "status": "estimated"}
