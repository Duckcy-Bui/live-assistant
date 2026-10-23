"""T5.57: circuit breaker và binding inject; chưa có adapter/key dự phòng thật."""
from collections import deque
from dataclasses import dataclass, fields
import math
import re
import time


@dataclass(frozen=True)
class FallbackPolicy:
    enabled: bool = False
    failure_threshold: int = 3
    failure_window_s: float = 60
    open_s: float = 60
    max_open_s: float = 300
    rate_limit_count: int = 3
    rate_limit_min_s: float = 30
    notice_interval_s: float = 60


def parse_fallback(raw):
    if not isinstance(raw, dict) or set(raw) - {f.name for f in fields(FallbackPolicy)}:
        raise ValueError('brain.fallback_provider có khoá không hỗ trợ; chưa duyệt endpoint/key thật')
    policy = FallbackPolicy(**raw)
    if type(policy.enabled) is not bool:
        raise ValueError('brain.fallback_provider.enabled phải là boolean')
    for name in ('failure_threshold', 'rate_limit_count'):
        if type(getattr(policy, name)) is not int or not 1 <= getattr(policy, name) <= 10:
            raise ValueError('brain.fallback_provider.' + name + ' phải là số nguyên 1..10')
    for f in fields(policy):
        if f.name in {'enabled', 'failure_threshold', 'rate_limit_count'}: continue
        value = getattr(policy, f.name)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 < value <= 3600:
            raise ValueError('brain.fallback_provider.' + f.name + ' cần số dương hữu hạn <=3600')
    if (policy.open_s > policy.max_open_s or policy.rate_limit_min_s > policy.failure_window_s
            or policy.notice_interval_s < 60):
        raise ValueError('Ngưỡng brain.fallback_provider không nhất quán')
    return policy


@dataclass(frozen=True)
class FallbackTarget:
    provider: object
    model: str
    rate: dict
    credit_to_vnd: float = 3250
    provider_id: str = 'fixture_backup'
    pricing_version: str = 'fixture-v1'
    model_name: str = 'Model dự phòng thử nghiệm'

    def __post_init__(self):
        from .costs import estimate
        from .providers import Usage
        if (self.provider_id != 'fixture_backup' or not isinstance(self.model, str)
                or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', self.model)
                or not isinstance(self.pricing_version, str)
                or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', self.pricing_version)):
            raise ValueError('T5.57 chỉ nhận binding fixture; chưa duyệt nguồn thật')
        if (not isinstance(self.model_name, str) or not self.model_name.strip()
                or len(self.model_name) > 128 or any(ord(c) < 32 for c in self.model_name)):
            raise ValueError('Fallback cần tên model hiển thị hợp lệ')
        if (isinstance(self.credit_to_vnd, bool) or not isinstance(self.credit_to_vnd, (int, float))
                or not math.isfinite(self.credit_to_vnd) or self.credit_to_vnd <= 0):
            raise ValueError('Fallback thiếu giá hoặc tỷ giá')
        try:
            cost = estimate(Usage(1, 1, 1, 1), self.rate,
                            adjustment=self.rate.get('adjustment', 1), credit_to_vnd=self.credit_to_vnd)
        except (ValueError, TypeError, AttributeError, ArithmeticError):
            raise ValueError('Fallback có bảng giá không hợp lệ') from None
        if cost is None:
            raise ValueError('Fallback thiếu giá token/cache')


class CircuitBreaker:
    """Chung trong một RuntimeFactory, không gọi thăm dò nền. Một half-open lease."""
    def __init__(self, policy, *, clock=time.monotonic):
        self.policy, self.clock = policy, clock
        self.failures, self.rate_limits = deque(), deque()
        self.state = 'closed'
        self.until = 0
        self.delay = policy.open_s
        self.epoch = 0

    def acquire(self):
        if self.state == 'open' and self.clock() >= self.until:
            self.state = 'half_open'
            return self.epoch
        if self.state != 'closed': return None
        return self.epoch

    def _open(self):
        self.state = 'open'
        self.until = self.clock() + self.delay
        self.delay = min(self.policy.max_open_s, self.delay * 2)
        self.epoch += 1  # Completion/drain cũ không được đóng circuit mới.

    def finish(self, ticket, outcome):
        if ticket is None or ticket != self.epoch: return False
        if outcome == 'complete':
            if self.state == 'half_open':
                self.state = 'closed'; self.epoch += 1
                self.failures.clear(); self.rate_limits.clear()
                self.delay = self.policy.open_s
            return False
        now = self.clock()
        for queue in (self.failures, self.rate_limits):
            while queue and now - queue[0] >= self.policy.failure_window_s: queue.popleft()
        qualifying = outcome == 'header_timeout' or bool(re.fullmatch(r'http_5\d\d', outcome))
        if outcome == 'http_429':
            self.rate_limits.append(now)
            qualifying = (len(self.rate_limits) >= self.policy.rate_limit_count
                          and now - self.rate_limits[0] >= self.policy.rate_limit_min_s)
        if qualifying:
            self.failures.append(now)
        if self.state == 'half_open' and not qualifying and outcome not in {
                'cancelled', 'first_text_timeout', 'total_turn_timeout', 'total_after_text_timeout'}:
            # 400/auth/nội dung không phải sự cố dịch vụ để tự chuyển nguồn.
            self.state = 'closed'; self.epoch += 1
            self.failures.clear(); self.rate_limits.clear(); self.delay = self.policy.open_s
        elif self.state == 'half_open' or (qualifying and
                (outcome == 'http_429' or len(self.failures) >= self.policy.failure_threshold)):
            self._open()
        return qualifying
