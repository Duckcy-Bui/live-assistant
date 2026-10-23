"""Cổng đồng bộ cho server.app.wiring; chỉ GET bảng giá trước uvicorn, LLM vẫn async."""
import json
from pathlib import Path
import urllib.error
import urllib.request

from .async_provider import AsyncProvider
from .config import ConfigError, parse_config
from .providers import NoRedirect
from .runtime import RuntimeFactory

ROOT = Path(__file__).resolve().parents[2]


def fetch_pricing(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(url, timeout=10) as response:
            payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ConfigError('Bảng giá vượt giới hạn')
        return json.loads(payload)
    except (OSError, ValueError, urllib.error.URLError):
        raise ConfigError('Không lấy được bảng giá hiện tại; chưa mở phiên trả tiền') from None


def make_brain_factory(conf, *, pricing=None, provider_factory=AsyncProvider, ledger=None, trace=None, memory_store=None,
                       fallback_target_factory=None, fallback_circuit=None):
    """Đúng chữ ký app đang gọi. Không đọc key hoặc tạo HTTP LLM khi khởi động.

    pricing/provider_factory/ledger/trace cho QA inject cổng giả, RuntimeFactory/BrainSession vẫn thật.
    conf được parse bởi app; đường dẫn tương đối tính từ repo chứa module đang chạy.
    """
    cfg = parse_config(conf, ROOT / 'config/config.toml')
    RuntimeFactory.validate_fallback(cfg, provider_factory, fallback_target_factory)
    if cfg.brain.get('fallback_provider', {}).get('enabled') and pricing is None:
        raise ConfigError('Prototype fallback cần inject bảng giá fixture, không GET bảng giá thật')
    if pricing is None:
        pricing = fetch_pricing(cfg.cost['pricing_url'])
    return RuntimeFactory(cfg, pricing, provider_factory=provider_factory, ledger=ledger, trace=trace, memory_store=memory_store,
                          fallback_target_factory=fallback_target_factory, fallback_circuit=fallback_circuit)
