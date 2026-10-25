"""Factory thật; nạp /pricing công khai một lần, key chỉ đọc lúc POST streaming."""
from dataclasses import fields
from datetime import datetime
from functools import partial
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from .async_provider import AsyncProvider
from .config import load_config, ConfigError
from .costs import estimate
from .transport_trace import safe_phase
from .engine import BrainEngine
from .ledger import BudgetLedger
from .profiles import load_profiles
from .providers import ProviderError, Usage
from .session import BrainSession
from .memory_store import MemoryStore
from .usage_estimation import jpeg_dimensions, reserve_request
from .model_catalog import ModelCatalog, MODELS
from .fallback import parse_fallback, CircuitBreaker, FallbackTarget




class OperationalTrace:
    """Allowlist: không có prompt/transcript/ảnh/key; mọi attempt đều có giờ và outcome."""
    fields = {'type', 'attempt_id', 'model', 'source', 'at_ms', 'outcome', 'cost', 'elapsed_ms',
              'turn', 'revision', 'ttft_ms', 'header_ms', 'winner', 'usage', 'hedged', 'observe_id', 'usage_basis', 'output_bytes', 'discard_reason', 'level', 'reason', 'request_id', 'provider', 'provider_pricing_version',
              'collect_header', 'effective_header_timeout_s', 'stop_reason', 'finish_reason',
              'phase', 'phase_state', 'phase_ms'}
    def __init__(self, path, *, group, pricing_version, model_groups=None):
        self.path, self.group, self.version = Path(path), group, pricing_version
        self.model_groups = dict(model_groups or {})
        self.path.parent.mkdir(parents=True, exist_ok=True)
    def __call__(self, event):
        safe = {k: v for k, v in event.items() if k in self.fields}
        if event.get('type') == 'attempt_transport_phase':
            phase = safe_phase(event)
            if phase is None: return
            # Only identifiers and validated scalar diagnostics for this event.
            safe = {k: v for k, v in safe.items() if k in {
                'type', 'attempt_id', 'model', 'source', 'provider',
                'provider_pricing_version', 'at_ms'}} | phase
        safe.update(group=self.model_groups.get(safe.get('model'), self.group), pricing_version=self.version,
                    hour=datetime.now(ZoneInfo('Asia/Bangkok')).strftime('%Y-%m-%dT%H:00%z'))
        if safe.get('provider') not in {None, 'shopaikey'}:
            safe.update(group=None, pricing_version=safe.get('provider_pricing_version'))
        with self.path.open('a', encoding='utf-8') as out:
            out.write(json.dumps(safe, ensure_ascii=False) + '\n')


class RuntimeFactory:
    def __init__(self, config, pricing, *, provider_factory=AsyncProvider, ledger=None, trace=None, memory_store=None,
                 fallback_target_factory=None, fallback_circuit=None):
        self.config = config
        self.fallback_policy = parse_fallback(config.brain.get('fallback_provider', {}))
        self.validate_fallback(config, provider_factory, fallback_target_factory)
        self.fallback_target_factory = fallback_target_factory if self.fallback_policy.enabled else None
        self.fallback_circuit = (fallback_circuit or CircuitBreaker(self.fallback_policy)) if self.fallback_policy.enabled else None
        self.catalog = load_profiles(config.root / config.brain.get('profiles_dir', 'profiles'))
        prefixes = tuple(p.system_prompt for p in self.catalog.profiles.values()) if config.brain.get('cache_system_prompt', False) else ()
        self.provider_factory = (partial(AsyncProvider, key_path=config.brain['key_path'],
                                         model_requests=config.brain.get('model_requests', {}),
                                         model_key_paths=config.brain['model_key_paths'], system_cache_prefixes=prefixes)
                                 if provider_factory is AsyncProvider else provider_factory)
        # Preflight trước khi tạo ledger/kho nhớ/provider: không dò nhóm khác khi thiếu.
        self.rates, self.model_groups = resolve_model_rates(config, pricing)
        # Model UI chưa dùng có thể thiếu giá; không làm hỏng model mặc định.
        for name, _ in MODELS:
            if name in self.rates: continue
            try:
                rates, groups = resolve_model_rates(config, pricing, names={name})
            except ConfigError:
                continue
            self.rates.update(rates); self.model_groups.update(groups)
        self.models = ModelCatalog(self.rates, config.brain['model_key_paths'],
            output_tokens=config.policy.max_output_tokens, credit_to_vnd=config.cost['credit_to_vnd'])
        self.ledger = ledger or BudgetLedger(config.cost['ledger_path'], config.cost['daily_vnd'],
            observe_policy=config.observe_policy if config.session_policy.observe else None,
            memory_policy=config.memory_policy if config.session_policy.memory else None)
        if config.session_policy.observe:
            self.ledger.observe_policy = config.observe_policy
        self.memory_store = None
        if config.session_policy.memory:
            self.ledger.memory_policy = config.memory_policy
            self.memory_store = memory_store or MemoryStore(config.main_root / 'data/memory/v1', config.memory_policy)
            self.memory_store.cleanup()
        self.trace = trace or OperationalTrace(config.cost['trace_path'], group=config.cost.get('claude_group', 'claude_code'),
                                               pricing_version=pricing.get('pricing_version'), model_groups=self.model_groups)

    def __call__(self, ctx, voice):
        target = self.fallback_target_factory() if self.fallback_target_factory else None
        if self.fallback_target_factory is not None and not isinstance(target, FallbackTarget):
            raise ConfigError('Fallback chỉ hỗ trợ binding fixture đã kiểm tra')
        engine = BrainEngine(self.provider_factory(), self.ledger, self.rates, self.config.policy,
                             credit_to_vnd=self.config.cost['credit_to_vnd'],
                             reserve_estimator=reserve_request, fallback_target=target,
                             fallback_circuit=self.fallback_circuit)
        return BrainSession(ctx, voice, engine, self.catalog, policy=self.config.session_policy, trace=self.trace,
                            observe_policy=self.config.observe_policy, memory_store=self.memory_store,
                            memory_policy=self.config.memory_policy, models=self.models)

    @classmethod
    async def load(cls, path, **kwargs):
        config = load_config(path)
        cls.validate_fallback(config, kwargs.get('provider_factory', AsyncProvider), kwargs.get('fallback_target_factory'))
        if parse_fallback(config.brain.get('fallback_provider', {})).enabled:
            raise ConfigError('Prototype fallback cần RuntimeFactory với bảng giá fixture; không GET thật')
        async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=10) as client:
            try:
                response = await client.get(config.cost['pricing_url'])
                response.raise_for_status()
                pricing = response.json()
            except (httpx.HTTPError, ValueError):
                raise ConfigError('Không nạp được bảng giá mới; chưa mở phiên trả tiền') from None
        return cls(config, pricing, **kwargs)

    @staticmethod
    def validate_fallback(config, provider_factory, fallback_target_factory):
        if parse_fallback(config.brain.get('fallback_provider', {})).enabled and (
                provider_factory is AsyncProvider or fallback_target_factory is None):
            raise ConfigError('T5.57 chỉ bật với hai provider inject giả; nguồn/key thật chưa được duyệt')


def resolve_model_rates(config, pricing, *, names=None):
    """Giá nhóm đã khai cho các model primary/hedge đang cấu hình; không I/O/key/API."""
    default = config.cost.get('claude_group', 'claude_code')
    overrides = config.cost.get('model_groups', {})
    if names is None:
        names = {getattr(config.policy, f.name) for f in fields(config.policy) if f.name.endswith('_model')}
    rates, selected = {}, {}
    try:
        for name in sorted(names):
            group_name = overrides.get(name, default)
            groups = [g for g in pricing['groups'] if g['name'] == group_name]
            if len(groups) != 1: raise ValueError()
            matches = [m for m in groups[0]['models'] if m['name'] == name]
            if len(matches) != 1: raise ValueError()
            rate = dict(matches[0])
            rate['adjustment'] = config.cost.get('adjustment', 1)
            if estimate(Usage(1, 1), rate, adjustment=rate['adjustment']) is None:
                raise ValueError()
            rates[name], selected[name] = rate, group_name
    except (KeyError, ValueError, TypeError, ArithmeticError):
        raise ConfigError('Thiếu hoặc không hợp lệ giá nhóm/model đã cấu hình; không mở phiên trả tiền') from None
    return rates, selected
