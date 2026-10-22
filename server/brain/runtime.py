"""Factory thật; nạp /pricing công khai một lần, key chỉ đọc lúc POST streaming."""
from dataclasses import fields
from datetime import datetime
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from .async_provider import AsyncProvider
from .config import load_config, ConfigError
from .costs import estimate
from .engine import BrainEngine
from .ledger import BudgetLedger
from .profiles import load_profiles
from .providers import ProviderError, Usage
from .session import BrainSession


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


def reserve_request(rate, prompt, system, image, history, max_tokens, exchange=3250):
    # Dự phòng theo byte UTF-8 + envelope; ảnh JPEG <=1280px dự phòng theo diện tích (tối thiểu1600 token).
    # Đây là ước tính admission, không phải hoá đơn; usage vượt dự phòng vẫn ghi đủ.
    input_bound = 256 + len(prompt.encode()) + len(system.encode())
    input_bound += sum(len(m['content'].encode()) + 128 for m in history)
    if image is not None:
        width, height = jpeg_dimensions(image)
        input_bound += max(1600, math.ceil(width * height / 512) + 128)
    conservative = dict(rate)
    conservative['input'] = max(rate['input'], rate.get('cacheWrite') or 0, rate.get('cacheRead') or 0)
    return estimate(Usage(input_bound, max_tokens), conservative,
                    adjustment=rate.get('adjustment', 1), credit_to_vnd=exchange)['vnd']


class OperationalTrace:
    """Allowlist: không có prompt/transcript/ảnh/key; mọi attempt đều có giờ và outcome."""
    fields = {'type', 'attempt_id', 'model', 'source', 'at_ms', 'outcome', 'cost', 'elapsed_ms',
              'turn', 'revision', 'ttft_ms', 'winner', 'usage', 'hedged', 'observe_id'}
    def __init__(self, path, *, group, pricing_version):
        self.path, self.group, self.version = Path(path), group, pricing_version
        self.path.parent.mkdir(parents=True, exist_ok=True)
    def __call__(self, event):
        safe = {k: v for k, v in event.items() if k in self.fields}
        safe.update(group=self.group, pricing_version=self.version,
                    hour=datetime.now(ZoneInfo('Asia/Bangkok')).strftime('%Y-%m-%dT%H:00%z'))
        with self.path.open('a', encoding='utf-8') as out:
            out.write(json.dumps(safe, ensure_ascii=False) + '\n')


class RuntimeFactory:
    def __init__(self, config, pricing, *, provider_factory=AsyncProvider, ledger=None, trace=None):
        self.config = config
        self.provider_factory = provider_factory
        self.ledger = ledger or BudgetLedger(config.cost['ledger_path'], config.cost['daily_vnd'],
            observe_policy=config.observe_policy if config.session_policy.observe else None)
        if config.session_policy.observe:
            self.ledger.observe_policy = config.observe_policy
        self.catalog = load_profiles(config.root / config.brain.get('profiles_dir', 'profiles'))
        group_name = config.cost.get('claude_group', 'claude_code')
        try:
            group = next(g for g in pricing['groups'] if g['name'] == group_name)
            names = {getattr(config.policy, f.name) for f in fields(config.policy) if f.name.endswith('_model')}
            self.rates = {}
            for name in names:
                rate = dict(next(m for m in group['models'] if m['name'] == name))
                rate['adjustment'] = config.cost.get('adjustment', 1)
                if estimate(Usage(1, 1), rate, adjustment=rate['adjustment']) is None:
                    raise ValueError()
                self.rates[name] = rate
        except (KeyError, StopIteration, ValueError, TypeError):
            raise ConfigError('Thiếu giá nhóm/model đã cấu hình; không mở phiên trả tiền') from None
        self.trace = trace or OperationalTrace(config.cost['trace_path'], group=group_name,
                                               pricing_version=pricing.get('pricing_version'))

    def __call__(self, ctx, voice):
        engine = BrainEngine(self.provider_factory(), self.ledger, self.rates, self.config.policy,
                             credit_to_vnd=self.config.cost['credit_to_vnd'],
                             reserve_estimator=reserve_request)
        return BrainSession(ctx, voice, engine, self.catalog, policy=self.config.session_policy, trace=self.trace,
                            observe_policy=self.config.observe_policy)

    @classmethod
    async def load(cls, path, **kwargs):
        config = load_config(path)
        async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=10) as client:
            try:
                response = await client.get(config.cost['pricing_url'])
                response.raise_for_status()
                pricing = response.json()
            except (httpx.HTTPError, ValueError):
                raise ConfigError('Không nạp được bảng giá mới; chưa mở phiên trả tiền') from None
        return cls(config, pricing, **kwargs)
