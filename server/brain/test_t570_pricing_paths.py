"""T5.70 guard giá/đường artifact: chỉ MockTransport, key/process/voice giả, không I/O trả tiền."""
import asyncio
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import pytest

from . import t570_cli as cli, t570_entrypoint as entry, t570_parent as parent
from . import t570_pricing as guard
from .config import load_config
from .t570_plan import canonical, digest
from .test_probe_t540 import PRICING, PRICING_BYTES

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def fixture_run():
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        root = Path(folder)
        cfg = load_config(ROOT / 'config/config.toml')
        cfg = replace(cfg, main_root=root, cost={**cfg.cost, 'ledger_path': root / 'ledger'})
        price = root / 'price.json'; price.write_bytes(PRICING_BYTES)
        base = dict(max_run_vnd=100, max_arm_vnd=50)
        plan = entry.execution_plan(base, port=18770, settle_s=[0, 30, 120], pricing=deepcopy(PRICING),
                                    pricing_raw=PRICING_BYTES, config=cfg, output=root / 'report.json', fence=root / 'fence.json')
        approval = SimpleNamespace(sha256='b' * 64, path=root / 'go.json',
                                   verify=lambda *args: {'go_ref': 'OFFLINE-FIXTURE'})
        yield SimpleNamespace(root=root, config=cfg, price=price, plan=plan, approval=approval)


class Environment:
    def __init__(self): self.checks = []
    async def check(self, phase, **kwargs):
        self.checks.append(dict(phase=phase, ok=True))


async def run_parent(f, wire, *, key=None, spawn=None, **kwargs):
    def forbid(*args, **kw): raise AssertionError('key/process must not be reached')
    with patch.object(parent, 'EnvironmentGuard', Environment), \
         patch.object(parent, 'PinnedKey', key or forbid), \
         patch.object(parent.subprocess, 'Popen', spawn or forbid), \
         patch('socket.socket', side_effect=AssertionError('real network forbidden')):
        return await parent.parent_run(f.config, f.price, f.root / 'plan.json', f.plan, f.approval,
                                       f.root / 'report.json', clean_before=True,
                                       pricing_transport=httpx.MockTransport(wire),
                                       usage_transport=httpx.MockTransport(lambda request: pytest.fail('unexpected usage GET')),
                                       key_factory=key or forbid, process_factory=spawn or forbid,
                                       environment_factory=Environment, **kwargs)


def test_raw_sha_binding_and_each_run_path_are_in_new_plan_digest(fixture_run):
    f = fixture_run
    assert f.plan['execution']['pricing_sha256'] == digest(PRICING_BYTES)
    assert f.plan['execution']['pricing_pin_kind'] == 'selected_rates_v1'
    for changes in ({'pricing_raw': PRICING_BYTES + b'\n'}, {'output': f.root / 'new-report'}, {'fence': f.root / 'new-fence'}):
        kw = dict(port=18770, settle_s=[0, 30, 120], pricing=deepcopy(PRICING), pricing_raw=PRICING_BYTES,
                  config=f.config, output=f.root / 'report.json', fence=f.root / 'fence.json')
        other = entry.execution_plan(dict(max_run_vnd=100, max_arm_vnd=50), **{**kw, **changes})
        assert other['sha256'] != f.plan['sha256']
        assert other['execution']['pricing_binding_sha256'] == f.plan['execution']['pricing_binding_sha256']


@pytest.mark.parametrize('field', ['output', 'fence', 'parent', 'startup'])
def test_existing_artifact_unchanged_before_ledger_slot_key_get(fixture_run, field):
    f = fixture_run
    paths = dict(output=f.root / 'report.json', fence=f.root / 'fence.json',
                 parent=f.root / 'report.json.parent.json', startup=f.root / 'report.json.startup.json')
    paths[field].write_bytes(b'IMMUTABLE PREVIOUS RUN\n')
    with patch.object(parent, 'BudgetLedger', side_effect=AssertionError('ledger opened')), \
         pytest.raises(FileExistsError, match='run_artifact_exists'):
        asyncio.run(run_parent(f, lambda req: pytest.fail('GET')))
    assert paths[field].read_bytes() == b'IMMUTABLE PREVIOUS RUN\n'
    assert not (f.root / 'data').exists() and not (f.root / 'ledger').exists()


@pytest.mark.parametrize('field', ['output', 'fence'])
def test_override_mismatch_and_missing_paths_rejected_early(fixture_run, field):
    f = fixture_run
    with pytest.raises(ValueError, match='run_paths_mismatch'):
        guard.artifact_paths(f.config, f.plan, **{field: f.root / 'other'})
    changed = deepcopy(f.plan); changed.pop('run_paths')
    with pytest.raises(ValueError, match='run_paths_required'):
        guard.artifact_paths(f.config, changed)


def test_path_collision_symlink_outside_and_noncanonical(fixture_run):
    f = fixture_run
    alias = f.root / 'alias'; alias.symlink_to(f.root, target_is_directory=True)
    for output, fence in ((f.root / 'same', f.root / 'same'), (alias / 'out', f.root / 'fence'),
                          (f.root / 'report.json', f.root / 'report.json.startup.json'),
                          (Path('/tmp/unapproved-report'), f.root / 'fence')):
        with pytest.raises(ValueError):
            plan = deepcopy(f.plan); plan['run_paths'] = guard.run_paths(f.config.root, output, fence)
            guard.artifact_paths(f.config, plan)
    plan = deepcopy(f.plan); plan['run_paths']['fence'] = str(f.root / '..' / f.root.name / 'fence.json')
    with pytest.raises(ValueError, match='run_paths_not_canonical'):
        guard.artifact_paths(f.config, plan)


def changed_price(mode):
    p = deepcopy(PRICING); g = p['groups'][0]; m = g['models'][0]
    if mode in ('input', 'completion', 'cacheRead', 'cacheWrite', 'price'):
        m[mode] += 0.125
    elif mode == 'cheaper': m['input'] = 0.5
    elif mode == 'version': p['pricing_version'] = 'changed-version'
    elif mode == 'ratio': g['ratio'] = 2
    elif mode == 'duplicate_group': p['groups'].append(deepcopy(g))
    elif mode == 'duplicate_model': g['models'].append(deepcopy(m))
    elif mode == 'missing_cache': m.pop('cacheRead')
    elif mode == 'boolean': m['input'] = True
    elif mode == 'quota': m['quotaType'] = 1
    elif mode == 'invalid_json': return b'PRIVATE_UPSTREAM_ERROR_NEVER_LOG'
    elif mode == 'duplicate_key': return PRICING_BYTES.replace(b'{', b'{"pricing_version":"duplicate",', 1)
    return json.dumps(p).encode()


@pytest.mark.parametrize('mode', ['input', 'completion', 'cacheRead', 'cacheWrite', 'price', 'cheaper', 'version',
                                 'ratio', 'duplicate_group', 'duplicate_model', 'missing_cache', 'boolean',
                                 'quota', 'invalid_json', 'duplicate_key', 'http_error', 'redirect', 'timeout'])
def test_changed_invalid_or_failed_public_price_one_get_zero_key_post_spawn(fixture_run, mode):
    f = fixture_run; seen = []
    def wire(request):
        seen.append((request.method, request.url.path, dict(request.headers)))
        assert request.method == 'GET' and request.url.path == '/pricing'
        assert 'authorization' not in request.headers and 'x-api-key' not in request.headers
        if mode == 'timeout': raise httpx.ReadTimeout('PRIVATE_UPSTREAM_ERROR_NEVER_LOG')
        if mode == 'http_error': return httpx.Response(503)
        if mode == 'redirect': return httpx.Response(302, headers={'location': 'https://other.invalid/pricing'})
        return httpx.Response(200, content=changed_price(mode))
    with pytest.raises((ValueError, httpx.HTTPError)):
        asyncio.run(run_parent(f, wire))
    assert len(seen) == 1
    saved = json.loads((f.root / 'report.json.parent.json').read_text())
    assert saved['state'] == 'BLOCKED' and saved['slot_released'] is False
    assert (f.root / 'fence.json').is_file() and not (f.root / 'report.json').exists()
    assert 'PRIVATE_UPSTREAM_ERROR_NEVER_LOG' not in json.dumps(saved)
    from .ledger import BudgetLedger
    assert BudgetLedger(f.root / 'ledger').snapshot()['requests'] == {}


def test_semantic_match_new_raw_provenance_reaches_key_then_spawn_and_seed(fixture_run):
    f = fixture_run; calls = []
    live = deepcopy(PRICING)
    live['vendors'] = [{'name': 'unrelated'}]
    live['groups'][0]['label'] = 'presentation-only'
    live['groups'][0]['models'][0]['input'] = 1.0
    body = json.dumps(live, indent=3, sort_keys=True).encode() + b'\n'
    class ReachedSpawn(Exception): pass
    def wire(request):
        calls.append('GET'); return httpx.Response(200, content=body)
    class Key:
        def __init__(self, slot): calls.append('key_constructor'); self._stamp = (1, 2, 3, 4, 5)
        def __call__(self): calls.append('key_read'); return 'fixture-only'
    def spawn(command, **kwargs):
        calls.append('spawn')
        assert command[command.index('--fence') + 1] == str(f.root / 'fence.json')
        seed = json.loads(__import__('os').read(int(command[command.index('--seed-fd') + 1]), 4096))
        guard.verify_inherited_price(f.plan, seed['pricing_gate'])
        assert seed['pricing_gate']['pricing_sha256'] == digest(body)
        assert seed['pricing_gate']['pricing_sha256'] != f.plan['execution']['pricing_sha256']
        assert 'fixture-only' not in repr(seed)
        raise ReachedSpawn()
    with pytest.raises(ReachedSpawn):
        asyncio.run(run_parent(f, wire, key=Key, spawn=spawn))
    assert calls == ['GET', 'key_constructor', 'key_read', 'spawn']


@pytest.mark.parametrize('mode', ['raw', 'missing_binding', 'binding_hash', 'pin_kind'])
def test_local_snapshot_and_plan_pin_tampering_block_before_any_get(fixture_run, mode):
    f = fixture_run
    if mode == 'raw': f.price.write_bytes(PRICING_BYTES + b'\n')
    elif mode == 'missing_binding': f.plan['execution'].pop('pricing_binding')
    elif mode == 'binding_hash': f.plan['execution']['pricing_binding_sha256'] = '0' * 64
    else: f.plan['execution']['pricing_pin_kind'] = 'canonical_old'
    f.plan['sha256'] = digest(canonical({k:v for k,v in f.plan.items() if k != 'sha256'}))
    with patch.object(parent, 'BudgetLedger', side_effect=AssertionError('ledger')), pytest.raises(ValueError):
        asyncio.run(run_parent(f, lambda req: pytest.fail('GET')))
    assert not (f.root / 'data').exists()


def test_parent_fence_and_inherited_evidence_bound_to_plan_pid_go(fixture_run):
    f = fixture_run; path = f.root / 'fence.json'
    guard.create_fence(path, f.plan, 'OFFLINE-FIXTURE')
    slot = SimpleNamespace(record={'pid': __import__('os').getpid()})
    guard.verify_parent_fence(path, f.plan, slot, 'OFFLINE-FIXTURE')
    for plan, owner, go in (({**f.plan, 'sha256': '0' * 64}, slot, 'OFFLINE-FIXTURE'),
                            (f.plan, SimpleNamespace(record={'pid': 99999999}), 'OFFLINE-FIXTURE'),
                            (f.plan, slot, 'OTHER-GO')):
        with pytest.raises(ValueError): guard.verify_parent_fence(path, plan, owner, go)
    for evidence in (None, {}, dict(state='MATCH', pricing_sha256='a' * 64, pricing_binding={}, pricing_binding_sha256='a' * 64)):
        with pytest.raises(ValueError): guard.verify_inherited_price(f.plan, evidence)


def test_prepare_requires_both_paths_before_config_or_io():
    for args in ([], ['--output', 'out'], ['--fence', 'fence']):
        with patch.object(cli, 'load_config', side_effect=AssertionError('config opened')), \
             pytest.raises(ValueError, match='output_fence_required'):
            cli.main(['--prepare', '--pricing', 'missing', '--plan', 'missing',
                      '--max-run-vnd', '100', '--max-arm-vnd', '50', *args])
    assert entry.LIVE_ENTRYPOINT_ENABLED is True


def test_parent_live_closed_and_fixture_requires_all_fake_ports_before_file_io(fixture_run):
    f = fixture_run
    with patch.object(entry, 'LIVE_ENTRYPOINT_ENABLED', False), \
         patch.object(Path, 'read_bytes', side_effect=AssertionError('file read')):
        with pytest.raises(ValueError, match='live_entrypoint_closed'):
            asyncio.run(parent.parent_run(None, None, None, None, None, None, clean_before=True))
        with pytest.raises(ValueError, match='fixture_parent_requires_fake_ports'):
            asyncio.run(parent.parent_run(None, None, None, None, None, None, clean_before=True,
                                           pricing_transport=httpx.MockTransport(lambda request: pytest.fail('GET')),
                                           key_factory=lambda *a: None, process_factory=lambda *a: None,
                                           environment_factory=Environment))


from . import test_t570_entrypoint as entry_fixtures


class EntryPricingTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = entry_fixtures.EntryTests.asyncSetUp
    ports = entry_fixtures.EntryTests.ports
    run_exp = entry_fixtures.EntryTests.run_exp
    fake_readiness_wait = entry_fixtures.EntryTests.fake_readiness_wait

    async def test_direct_entry_live_drift_stops_before_voice_key_usage(self):
        ports = self.ports()
        def wire(request):
            self.calls.append('pricing')
            return httpx.Response(200, content=changed_price('cheaper'))
        ports.pricing_transport = httpx.MockTransport(wire)
        ports.key_reader = lambda: self.fail('key before price accepted')
        result = await self.run_exp(ports)
        self.assertEqual(self.calls, ['pricing'])
        self.assertEqual(result['state'], 'BLOCKED')
        self.assertEqual(result['startup']['error_phase'], 'pricing')
        self.assertEqual(result['startup']['pricing_gate']['state'], 'CHANGED')
        self.assertEqual(self.ledger.snapshot()['requests'], {})

    async def test_missing_pricing_fixture_port_rejected_before_get_startup(self):
        ports = self.ports(); ports.pricing_transport = None
        with self.assertRaisesRegex(ValueError, 'fixture_requires_all_external_ports_fake'):
            await self.run_exp(ports)
        self.assertEqual(self.calls, [])

    async def test_child_uses_parent_evidence_without_second_pricing_get(self):
        import os
        from .bench_t478 import exclusive_json
        pid = os.getpid() + 1000
        path = Path(self.plan['run_paths']['fence'])
        exclusive_json(path, dict(task='T5.70', plan_sha256=self.plan['sha256'],
                                  go_ref='OFFLINE-FIXTURE', pid=pid))
        slot = SimpleNamespace(record=dict(pid=pid, plan_sha256=self.plan['sha256'], go_ref='OFFLINE-FIXTURE'),
                               require=lambda: None)
        ports = self.ports(ready=False)
        ports.pricing_transport = httpx.MockTransport(lambda request: self.fail('second price GET'))
        evidence = dict(state='MATCH', **{k: self.plan['execution'][k] for k in
                                          ('pricing_sha256', 'pricing_binding_sha256')})
        self.exp = entry.WSExperiment(self.cfg, self.pricing, self.plan, self.catalogs, self.ledger,
                                       ports=ports, pricing_raw=self.pricing_raw)
        result = await self.exp.run(output=Path(self.tmp.name)/'result.json', go_ref='OFFLINE-FIXTURE',
                                    expected_plan=self.plan['sha256'], clean_before=True,
                                    inherited_slot=slot, inherited_pricing=evidence)
        self.assertEqual(self.calls, ['voice_startup', 'voice_close'])
        self.assertEqual(result['startup']['pricing_gate'],
                         {**evidence,'pricing_binding':self.plan['execution']['pricing_binding']})
        self.assertEqual(result['state'], 'BLOCKED')  # voice giả chưa ready, không mở lượt
