"""Schema L-24. Loader chỉ đọc TOML, không đọc key, không nạp model/gọi API."""
from dataclasses import dataclass, fields
import math
import re
from pathlib import Path
import tomllib

from .engine import Policy
from .session import SessionPolicy
from .observe_policy import ObservePolicy
from .memory_policy import MemoryPolicy
from .credentials import SHOP_KEY_PATH, brain_key_path, validate_model_key_paths
from .request_policy import validate_model_requests, options_for_model
from .fallback import parse_fallback


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class AppConfig:
    path: Path
    root: Path
    main_root: Path
    app: dict
    voice: dict
    brain: dict
    tts: dict
    cost: dict
    policy: Policy
    session_policy: SessionPolicy
    observe_policy: ObservePolicy
    memory_policy: MemoryPolicy

    def as_dict(self):
        return {name: getattr(self, name) for name in ('app', 'voice', 'brain', 'tts', 'cost')}


def positive(value, name, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ConfigError(f'{name}: cần số dương hữu hạn')
    if maximum is not None and value > maximum:
        raise ConfigError(f'{name}: vượt giới hạn đã duyệt')
    return value


def load_config(path):
    path = Path(path).resolve()
    root = path.parent.parent
    main = root.parents[1] if root.parent.name == '.worktrees' else root
    try:
        if path.stat().st_size > 128_000:
            raise ConfigError('Config quá lớn')
        with path.open('rb') as source:
            data = tomllib.load(source)
    except (OSError, tomllib.TOMLDecodeError):
        raise ConfigError('Không đọc được config TOML') from None
    return parse_config(data, path)


def parse_config(data, path):
    """Nhận dict TOML từ app; vẫn áp dụng cùng schema, không tạo file trung gian."""
    path = Path(path).resolve()
    root = path.parent.parent
    main = root.parents[1] if root.parent.name == '.worktrees' else root
    if not isinstance(data, dict):
        raise ConfigError('Config phải là bảng TOML')
    if data.get('version') != 1 or isinstance(data.get('version'), bool):
        raise ConfigError('Config cần version=1')
    if set(data) - {'version', 'app', 'voice', 'brain', 'tts', 'cost'}:
        raise ConfigError('Mục config không được hỗ trợ')
    sections = {}
    for section in ('app', 'voice', 'brain', 'tts', 'cost'):
        if not isinstance(data.get(section), dict):
            raise ConfigError(f'Thiếu mục [{section}]')
        sections[section] = dict(data[section])
    app, voice, brain, tts, cost = (sections[k] for k in ('app', 'voice', 'brain', 'tts', 'cost'))
    try:
        parse_fallback(brain.get('fallback_provider', {}))
    except (ValueError, TypeError) as exc:
        raise ConfigError(str(exc)) from None
    if app.get('host') != '127.0.0.1':
        raise ConfigError('S2: app.host phải là 127.0.0.1')
    if type(app.get('port')) is not int or not 1 <= app['port'] <= 65535:
        raise ConfigError('app.port không hợp lệ')
    key_path = Path(SHOP_KEY_PATH).expanduser()
    try:
        brain_key_path(brain.get('key_path'))
    except ValueError:
        raise ConfigError('brain.key_path phải đúng một trong hai đường dẫn được chỉ định') from None
    if not isinstance(tts.get('key_path'), str) or Path(tts['key_path']).expanduser() != key_path:
        raise ConfigError('tts.key_path phải trỏ đúng key hiện tại được chỉ định')
    def safe_tree(value, location=()):
        if isinstance(value, dict):
            if set(value) & {'api_key', 'key', 'token', 'authorization'}:
                raise ConfigError('Chỉ ghi key_path, không ghi key trong config')
            if 'key_path' in value and location != ('brain',):
                if not isinstance(value['key_path'], str) or Path(value['key_path']).expanduser() != key_path:
                    raise ConfigError('key_path ngoài brain phải đúng key hiện tại được chỉ định')
            for name, child in value.items(): safe_tree(child, location + (name,))
        elif isinstance(value, list):
            for child in value: safe_tree(child, location + ('[]',))
    safe_tree(sections)
    try:
        brain['model_requests'] = validate_model_requests(brain.get('model_requests', {}))
        brain['model_key_paths'] = validate_model_key_paths(brain.get('model_key_paths', {}))
    except ValueError as exc:
        raise ConfigError(str(exc)) from None
    if type(brain.get('cache_system_prompt', False)) is not bool:
        raise ConfigError('brain.cache_system_prompt phải là boolean')
    profiles = (root / brain.get('profiles_dir', 'profiles')).resolve()
    if not profiles.is_relative_to(root):
        raise ConfigError('brain.profiles_dir phải nằm trong dự án')
    if brain.get('log_text', False) or brain.get('save_frames', False) or voice.get('log_text', False):
        raise ConfigError('S3: không lưu chữ hoặc ảnh trong config vận hành')
    if cost.get('pricing_url') != 'https://api.shopaikey.com/pricing' or tts.get('base_url') != 'https://api.shopaikey.com':
        raise ConfigError('Endpoint shop không hợp lệ')
    positive(cost.get('daily_vnd'), 'cost.daily_vnd', 20000)
    positive(cost.get('credit_to_vnd'), 'cost.credit_to_vnd')
    positive(cost.get('adjustment', 1), 'cost.adjustment')
    group_name = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z')
    default_group = cost.get('claude_group', 'claude_code')
    if not isinstance(default_group, str) or not group_name.fullmatch(default_group):
        raise ConfigError('cost.claude_group không hợp lệ')
    model_groups = cost.get('model_groups', {})
    if not isinstance(model_groups, dict) or len(model_groups) > 64:
        raise ConfigError('cost.model_groups phải là bảng model -> nhóm, tối đa64 mục')
    for model, group in model_groups.items():
        if (not isinstance(model, str) or not re.fullmatch(r'claude-[A-Za-z0-9_.:-]{1,128}', model)
                or not isinstance(group, str) or not group_name.fullmatch(group)):
            raise ConfigError('cost.model_groups có model/nhóm không hợp lệ')
    for name in ('ledger_path', 'trace_path'):
        location = (main / cost.get(name, '')).resolve()
        if not location.is_relative_to(main) or location == main:
            raise ConfigError(f'cost.{name} phải nằm trong dự án')
        cost[name] = str(location)
    raw = brain.get('policy', {})
    allowed = {f.name for f in fields(Policy)} | {f.name for f in fields(SessionPolicy)}
    if not isinstance(raw, dict) or set(raw) - allowed:
        raise ConfigError('brain.policy có khoá không được hỗ trợ')
    try:
        policy = Policy(**{k: v for k, v in raw.items() if k in {f.name for f in fields(Policy)}})
        session = SessionPolicy(**{k: v for k, v in raw.items() if k in {f.name for f in fields(SessionPolicy)}})
    except TypeError:
        raise ConfigError('brain.policy không hợp lệ') from None
    for name in ('light_hedge_after_s', 'heavy_hedge_after_s', 'attempt_first_text_timeout_s',
                 'total_turn_timeout_s', 'total_after_text_timeout_s', 'close_timeout_s', 'header_timeout_s', 'stream_idle_timeout_s',
                 'drain_timeout_s', 'drain_notice_interval_s', 'max_output_tokens',
                 'header_collect_timeout_s', 'header_collect_max_reserved_vnd'):
        positive(getattr(policy, name), 'brain.policy.' + name)
    if policy.drain_notice_interval_s < 60:
        raise ConfigError('drain_notice_interval_s phải >=60 (L-36)')
    if type(policy.collect_late_headers) is not bool:
        raise ConfigError('collect_late_headers phải là boolean')
    if policy.collect_late_headers and parse_fallback(brain.get('fallback_provider', {})).enabled:
        raise ConfigError('T5.85 chưa hỗ trợ bật cùng fallback_provider')
    if policy.collect_late_headers and not max(policy.header_timeout_s, policy.attempt_first_text_timeout_s) <= policy.header_collect_timeout_s <= 30:
        raise ConfigError('header_collect_timeout_s phải >= hạn header/chữ đầu và <=30')
    if policy.header_collect_max_reserved_vnd > 40:
        raise ConfigError('T5.85 thử offline: header_collect_max_reserved_vnd phải <=40')
    if type(policy.max_draining) is not int or not 1 <= policy.max_draining <= 4:
        raise ConfigError('max_draining cần số nguyên 1..4 (L-36)')
    if policy.attempt_first_text_timeout_s > 8 or policy.total_turn_timeout_s > 12:
        raise ConfigError('Deadline vượt L-11')
    if not policy.total_turn_timeout_s <= policy.total_after_text_timeout_s <= 30:
        raise ConfigError('L-44: total_after_text_timeout_s phải >= total_turn_timeout_s và <=30')
    if type(policy.hedge_enabled) is not bool or type(session.speculative) is not bool or type(session.voice_commands) is not bool or type(session.observe) is not bool or type(session.memory) is not bool or type(session.frame_change_hint) is not bool:
        raise ConfigError('Các cờ brain phải là boolean')
    if type(policy.max_output_tokens) is not int or policy.max_output_tokens > 512:
        raise ConfigError('max_output_tokens vượt giới hạn runtime')
    for name in ('light_model', 'heavy_model', 'light_hedge_model', 'heavy_hedge_model'):
        if not isinstance(getattr(policy, name), str) or not getattr(policy, name).startswith('claude-'):
            raise ConfigError('L-11: runtime chỉ dùng Claude')
        try:
            options_for_model(getattr(policy, name), brain['model_requests'])
        except ValueError as exc:
            raise ConfigError(str(exc)) from None
    positive(session.final_audio_timeout_s, 'final_audio_timeout_s', 12)
    positive(session.max_drafts, 'max_drafts', 4)
    positive(session.speculative_cap_vnd, 'speculative_cap_vnd', 40)
    for name in ('settle_ms', 'max_drafts', 'max_history_turns', 'max_context_chars', 'max_frame_age_ms'):
        if type(getattr(session, name)) is not int:
            raise ConfigError(f'{name}: cần số nguyên')
    if session.settle_ms < 700:
        raise ConfigError('L-22: settle_ms phải >=700')
    for name in ('max_frame_age_ms', 'max_history_turns', 'max_context_chars'):
        positive(getattr(session, name), name)
    if session.max_history_turns > 4:
        raise ConfigError('History runtime tối đa 4 lượt')
    obs_raw = brain.get('observe', {})
    if not isinstance(obs_raw, dict) or set(obs_raw) - {f.name for f in fields(ObservePolicy)}:
        raise ConfigError('brain.observe có khoá không hợp lệ')
    obs = ObservePolicy(**obs_raw)
    for f in fields(ObservePolicy):
        value = getattr(obs, f.name)
        positive(value, 'brain.observe.' + f.name)
        if isinstance(getattr(ObservePolicy(), f.name), int) and type(value) is not int:
            raise ConfigError('brain.observe.' + f.name + ': cần số nguyên')
    for name in ('change_bp', 'small_change_bp', 'tile_change_bp', 'stable_delta_bp'):
        positive(getattr(obs, name), 'brain.observe.' + name, 10000)
    if obs.max_output_tokens > 512 or obs.max_group_frames > obs.max_frames or obs.small_change_bp > obs.change_bp:
        raise ConfigError('Ngưỡng observe không nhất quán')
    if obs.observe_vnd > obs.hour_vnd or obs.llm_reserve_vnd + obs.tts_reserve_vnd > obs.observe_vnd:
        raise ConfigError('Quỹ observe không nhất quán')
    mem_raw = brain.get('memory', {})
    if not isinstance(mem_raw, dict) or set(mem_raw) - {f.name for f in fields(MemoryPolicy)}:
        raise ConfigError('brain.memory có khoá không hợp lệ')
    mem = MemoryPolicy(**mem_raw)
    for f in fields(MemoryPolicy):
        positive(getattr(mem, f.name), 'brain.memory.' + f.name)
        if isinstance(getattr(MemoryPolicy(), f.name), int) and type(getattr(mem, f.name)) is not int:
            raise ConfigError('brain.memory.' + f.name + ': cần số nguyên')
    if mem.max_output_tokens > 512 or mem.memory_vnd > mem.hour_vnd or mem.llm_reserve_vnd + mem.tts_reserve_vnd > mem.memory_vnd:
        raise ConfigError('Quỹ/đầu ra memory không nhất quán')
    if mem.cleanup_interval_s > 86400 or mem.max_file_bytes > 8192 or mem.max_content_chars > 1500:
        raise ConfigError('Giới hạn lưu memory không hợp lệ')
    return AppConfig(path, root, main, **sections, policy=policy, session_policy=session, observe_policy=obs, memory_policy=mem)
