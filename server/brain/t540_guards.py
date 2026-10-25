"""Cổng probe cache; chỉ CPU khi chưa mở cờ/GO. Không đọc key lúc import."""
from contextlib import closing
from decimal import Decimal
from pathlib import Path
import re
import sqlite3
import subprocess

from .bench_t478 import canonical, sha
from .t570_plan import source_code_pins
from .t540_pricing import PIN_KIND, validate_binding, binding_sha256, configured_group

SHARED_SLOT = 'data/api-run-slot.json'
SETTLE_S = [0, 30, 120]
# Lead 24/10 22:53: cho phép đường CLI; mỗi run vẫn cần GO JSON + SHA đã công bố.
# Cờ này KHÔNG cấp GO, không bỏ guard giá/quỹ/slot hoặc quyền chạy của lead.
LIVE_PROBE_ENABLED = True


def code_pins():
    return source_code_pins(Path(__file__).resolve().parents[2])


def ledger_admission(ledger):
    with closing(sqlite3.connect(ledger.path.resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        pending = conn.execute("SELECT count(*) FROM requests WHERE status='reserved'").fetchone()[0]
        amounts = conn.execute('SELECT amount FROM requests WHERE day=?', (ledger.day(),)).fetchall()
    return pending, ledger.cap - sum((Decimal(row[0]) for row in amounts), Decimal(0))


def run_paths(root, output, fence):
    """Đường artifact tường minh, chuẩn hoá và nằm trong checkout sẽ chạy."""
    root = Path(root).resolve()
    result = {}
    for name, value in (('output', output), ('fence', fence)):
        if not isinstance(value, (str, Path)) or not str(value):
            raise ValueError('run_paths_required')
        path = Path(value)
        if not path.is_absolute():
            path = root / path
        # Không theo symlink có sẵn khi xác định đường được lead duyệt.
        if any(part.is_symlink() for part in (path, *path.parents)):
            raise ValueError('run_path_symlink')
        path = path.resolve()
        if not path.is_relative_to(root) or path == root:
            raise ValueError('run_path_outside_root')
        result[name] = str(path)
    if result['output'] == result['fence']:
        raise ValueError('run_paths_collide')
    return result


def verify_run_paths(plan, cfg, output=None, fence=None):
    pinned = plan.get('run_paths')
    if not isinstance(pinned, dict) or set(pinned) != {'output', 'fence'}:
        raise ValueError('run_paths_required')
    if run_paths(cfg.root, pinned['output'], pinned['fence']) != pinned:
        raise ValueError('run_paths_not_canonical')
    actual = run_paths(cfg.root, output if output is not None else pinned['output'],
                       fence if fence is not None else pinned['fence'])
    if actual != pinned:
        raise ValueError('run_paths_mismatch')
    return Path(actual['output']), Path(actual['fence'])


def verify_plan(plan, images, cfg):
    unsigned = {k:v for k,v in plan.items() if k != 'plan_sha256'}
    if sha(canonical(unsigned)) != plan.get('plan_sha256'):
        raise ValueError('plan_changed')
    if not isinstance(plan.get('pricing_sha256'),str) or not re.fullmatch(r'[0-9a-f]{64}',plan['pricing_sha256']):
        raise ValueError('pricing_sha256_required')
    if plan.get('pricing_pin_kind') != PIN_KIND:
        raise ValueError('pricing_binding_required')
    binding=plan.get('pricing_binding')
    validate_binding(binding,model=plan['model'],group=configured_group(cfg,plan['model']))
    if (not isinstance(plan.get('pricing_binding_sha256'),str) or
            not re.fullmatch(r'[0-9a-f]{64}',plan['pricing_binding_sha256']) or
            binding_sha256(binding)!=plan['pricing_binding_sha256']):
        raise ValueError('pricing_binding_hash_mismatch')
    if subprocess.check_output(['git','-C',str(cfg.root),'rev-parse','HEAD'],text=True).strip()!=plan['main_commit']:
        raise ValueError('source_revision_changed')
    if plan['source_code_pins'] != code_pins():
        raise ValueError('runner_changed_since_plan')
    if sha((Path(cfg.root)/'config/config.toml').read_bytes()) != plan['config_sha256']:
        raise ValueError('config_changed')
    verify_run_paths(plan, cfg)
    if plan['settle_s'] != SETTLE_S or plan['shared_slot'] != SHARED_SLOT:
        raise ValueError('execution_plan_changed')
    for row in plan['rows']:
        if sha(images[row['ordinal']]) != row['image_sha256']:
            raise ValueError('image_changed')
