"""Ghim đầu vào và hai catalog bất biến; chỉ đọc tệp, không mạng/model."""
from dataclasses import replace
import hashlib
import inspect
import json
from pathlib import Path
import subprocess
from types import MappingProxyType
from io import BytesIO

from PIL import Image

from .config import load_config
from .profiles import load_profiles, ProfileCatalog
from .t570_provider_policy import POLICY as PROVIDER_ERROR_POLICY

HERE = Path(__file__).parent
B_SHA = '77030c07f7fc267f1132bae900187ce0411f1d48de73043308ead1e92c6843be'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def source_code_pins(root):
    """Ghim code import động/cổng tiền/app; không khóa status/handoff/data/artifact."""
    root=Path(root).resolve()
    roots=('server','bin','config','web','bench','profiles')
    names=subprocess.check_output(['git','-C',str(root),'ls-files','-z','--cached',
        '--others','--exclude-standard','--',*roots]).decode().split('\0')
    suffixes={'.py','.js','.mjs','.cjs','.ts','.tsx','.toml','.sh','.html','.css'}
    result={}
    for name in sorted(set(names)-{''}):
        path=root/name
        if Path(name).suffix not in suffixes and not name.startswith('bin/'):continue
        if not path.resolve().is_relative_to(root) or path.is_symlink():
            raise ValueError('source_code_path_invalid')
        try:result[name]=digest(path.read_bytes())
        except OSError:raise ValueError('source_code_missing') from None
    return result


def catalogs(root, spec):
    a = load_profiles(Path(root) / 'profiles')
    old, new = spec['prompt_A_replace_exact'], spec['prompt_B_replacement']
    if digest(new.encode()) != B_SHA:
        raise ValueError('prompt_B_not_PO_pin')
    shared = (Path(root) / 'profiles/system.md').read_text().strip()
    if shared.count(old) != 1:
        raise ValueError('prompt_A_changed')
    changed = shared.replace(old, new, 1)
    profiles = {}
    for key, profile in a.profiles.items():
        prefix = shared + '\n\n'
        if not profile.system_prompt.startswith(prefix):
            raise ValueError('profile_prefix_changed')
        profiles[key] = replace(profile, system_prompt=changed + '\n\n' + profile.system_prompt[len(prefix):])
    return {'A': a, 'B': ProfileCatalog(a.default_profile, MappingProxyType(profiles))}


def build_plan(root, *, study=None):
    root = Path(root).resolve()
    spec = json.loads((HERE / 't5.70-plan.json').read_text())
    cfg = load_config(root / 'config/config.toml')
    if (spec.get('harness_hedge_enabled') is not False or spec.get('history_policy')!='product_unchanged' or
            spec.get('proposed_run_cap_vnd')!=2000 or spec.get('proposed_arm_cap_vnd')!=1000):
        raise ValueError('harness_policy_changed')
    if (cfg.policy.light_model != spec['model'] or cfg.policy.light_hedge_model != spec['model'] or
            cfg.policy.max_output_tokens != 240 or cfg.policy.light_hedge_after_s != 3.9 or
            cfg.session_policy.speculative_cap_vnd != 40 or cfg.brain.get('cache_system_prompt', False) or
            cfg.brain.get('fallback_provider', {}).get('enabled', False) or
            cfg.tts.get('first_clause_min_chars', 25) != 25 or
            cfg.tts.get('first_clause_any_comma', False) is not False):
        raise ValueError('measurement_policy_changed')
    cats = catalogs(root, spec)
    cases = json.loads((root / 'tests/fixtures/g2/cases.json').read_text())
    indexed = {c['id']: c for group in ('guidance', 'observation_limits') for c in cases[group]}
    if digest((root / 'tests/fixtures/g2/cases.json').read_bytes()) != spec['source_pins_sha256']['tests/fixtures/g2/cases.json']:
        raise ValueError('cases_changed_needs_review')
    pairs = spec['pairs']
    if len(pairs) != 30 or len({p['case_id'] for p in pairs}) != 30:
        raise ValueError('invalid_pairs')
    files = {'config/config.toml', 'profiles/manifest.toml', 'profiles/system.md',
             'docs/spec/t4.101-i-review.md', 'tests/fixtures/g2/cases.json',
             'server/voice/speaker.py', 'server/voice/textnorm.py', 'server/voice/session.py',
             'server/voice/spike/first_clause_replay.py',
             'server/voice/health.py', 'server/voice/bridge.py', 'server/voice/config.py',
             'bench/live_selftest.py', 'bench/limits_selftest.py',
             'tests/fixtures/tts/g2-questions/manifest.json'}
    for path in (root / 'profiles').glob('*.md'):
        files.add(str(path.relative_to(root)))
    for pair in pairs:
        c = indexed[pair['case_id']]
        if any(pair[k] != c[k] for k in ('profile', 'image', 'question')):
            raise ValueError('case_payload_changed')
        for name in (c.get('image'), c.get('previous_image')):
            if name:
                files.add('tests/fixtures/g2/' + name)
    files.add('tests/fixtures/g2/general-01.png')  # L02 prelude A
    audio = json.loads((root / 'tests/fixtures/tts/g2-questions/manifest.json').read_text())
    needed = {p['case_id'] for p in pairs} | {'previous-image'}
    for cid in sorted(needed):
        rows = [r for r in audio['items'] if r['id'] == cid]
        if len(rows) != 1:
            raise ValueError('missing_audio_fixture')
        r = rows[0]
        rel = 'tests/fixtures/tts/g2-questions/' + r['file']
        path = root / rel
        if path.is_symlink() or path.resolve().parent != (root / 'tests/fixtures/tts/g2-questions').resolve():
            raise ValueError('audio_path')
        if digest(path.read_bytes()) != r['sha256']:
            raise ValueError('audio_hash')
        files.add(rel)
    pins = {p: digest((root / p).read_bytes()) for p in sorted(files)}
    jpeg_pins = {}
    for relative in sorted(p for p in files if p.startswith('tests/fixtures/g2/') and p.endswith('.png')):
        with Image.open(root / relative) as image:
            if image.size != (1280, 720):
                raise ValueError('fixture_dimensions_changed')
            out = BytesIO(); image.convert('RGB').save(out, 'JPEG', quality=90)
            jpeg_pins[relative] = digest(out.getvalue())
    rubric_blob = subprocess.check_output(['git', '-C', str(root), 'hash-object',
        'docs/spec/t4.101-i-review.md'], text=True).strip()
    if rubric_blob != spec['rubric']['git_blob']:
        raise ValueError('rubric_changed_needs_review')
    from .t570_startup import HARNESS_TTS_OVERRIDE, HARNESS_FEATURE_OVERRIDE, HARNESS_LLM_OVERRIDE
    warmup = {**next(p for p in pairs if p['case_id']=='D02'),
              'pair':-1,'mode':'key','prelude':False,'arm':'A','scored':False}
    plan = {'schema_version': 1, 'task': 'T5.70', 'status': 'offline_preparation_not_GO',
            'measurement_revision': subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip(),
            'pins': pins, 'jpeg_pins': jpeg_pins,
            'source_plan_sha256': digest((HERE / 't5.70-plan.json').read_bytes()),
            'prompt_B_sha256': B_SHA, 'pairs': pairs, 'max_run_vnd': 2000, 'max_arm_vnd': 1000,
            'first_clause_min_chars': 25, 'first_clause_any_comma': False,
            'harness_tts_override':dict(HARNESS_TTS_OVERRIDE),
            'harness_feature_override':dict(HARNESS_FEATURE_OVERRIDE),
            'harness_llm_override':dict(HARNESS_LLM_OVERRIDE),
            'history_policy':{'mode':'product_unchanged','max_history_turns':cfg.session_policy.max_history_turns,
                              'max_context_chars':cfg.session_policy.max_context_chars},
            'provider_error_policy':dict(PROVIDER_ERROR_POLICY),
            'warmup':warmup, 'readiness_policy':{'ready_timeout_s':180,'restart_timeout_s':30,'poll_s':1},
            'jpeg_quality': 90, 'audio_source': 'coral',
            'catalogs': {arm: {key: digest(p.system_prompt.encode()) for key, p in cat.profiles.items()}
                         for arm, cat in cats.items()},
            'runner_pins': {name: digest((HERE / name).read_bytes()) for name in
                            ('t570_plan.py', 't570_study.py', 't570_provider_policy.py', 't570_budget.py', 't570_binding.py', 't570_tts_guard.py', 't570_analysis.py',
                             't570_finalize.py', 't570_slot.py', 't570_usage.py',
                             't570_controller.py', 't570_startup.py', 't570_entrypoint.py',
                             't570_readiness.py', 't570_environment.py',
                             't570_approval.py', 't570_parent.py', 't570_cli.py', 't570_stop.py',
                             't570_pricing.py', 't570_preflight.py', 't540_guards.py', 't540_pricing.py',
                             'runner_t570.py')},
            'source_code_pins': source_code_pins(root), 'live_binding_reviewed': False}
    if study is not None:
        from .t570_study import apply_study
        cats=apply_study(plan,cats,study,root=root)
        if study=='q11':
            name='server/brain/t581-b2.json'
            plan['pins'][name]=digest((root/name).read_bytes())
    plan['sha256'] = digest(canonical(plan))
    return plan, cats


def verify_pins(root, plan):
    root = Path(root)
    revision = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != plan['measurement_revision']:
        raise ValueError('revision_changed_since_plan')
    for relative, expected in plan['pins'].items():
        if digest((root / relative).read_bytes()) != expected:
            raise ValueError('source_changed_since_plan')
    for name, expected in plan['runner_pins'].items():
        if digest((HERE / name).read_bytes()) != expected:
            raise ValueError('runner_changed_since_plan')
    if plan.get('source_code_pins')!=source_code_pins(root):
        raise ValueError('source_code_changed_since_plan')


def require_voice_hooks(splitter_type, stream_type, voice):
    if ('on_cut' not in inspect.signature(splitter_type).parameters or
            not hasattr(splitter_type(), 'on_cut') or
            'telemetry' not in inspect.signature(stream_type).parameters or
            not hasattr(voice, 'speech_telemetry')):
        raise ValueError('voice_fixture_telemetry_missing')
