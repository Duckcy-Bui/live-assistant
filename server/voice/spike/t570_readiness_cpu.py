"""Preflight CPU T5.70: metadata + fake tests; không có chế độ nạp GPU/model."""
import argparse
import hashlib
import importlib.abc
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
MAIN = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
BLOCKED = []
PRIVATE = (Path.home()/'.config/shopaikey', MAIN/'data', MAIN/'server/brain/runtime-data')


def audit(event, args):
    forbidden = event in {'socket.connect', 'socket.bind', 'socket.getaddrinfo',
                          'socket.sendto', 'socket.sendmsg'}
    if event in {'open', 'sqlite3.connect'} and args and isinstance(args[0], (str, bytes, os.PathLike)):
        raw = os.fsdecode(args[0])
        path = Path(raw.removeprefix('file:').split('?', 1)[0]).resolve()
        forbidden |= any(path == p or p in path.parents for p in PRIVATE)
    if event == 'subprocess.Popen':
        # build_plan/source pins dùng git. Cấm cả nvidia-smi/worker/ffmpeg.
        forbidden |= Path(os.fsdecode(args[0])).name != 'git'
    if forbidden:
        BLOCKED.append(event)
        raise AssertionError('t570_cpu_io_forbidden:' + event)


class NoModelImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'torch', 'ctranslate2', 'faster_whisper',
                                      'onnxruntime', 'vieneu', 'transformers'}:
            BLOCKED.append('model_import:' + fullname.split('.')[0])
            raise AssertionError('t570_cpu_model_import_forbidden')


def metadata(path):
    path = Path(path).expanduser()
    return dict(path=str(path), exists=path.exists(), file=path.is_file(), directory=path.is_dir())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='JSON mới trong checkout này, ngoài data')
    args = parser.parse_args()
    out = args.out.absolute()
    if not out.resolve().is_relative_to(ROOT) or out.exists() or out.is_symlink():
        parser.error('--out phải là file mới trong checkout; không ghi đè evidence')
    os.environ['CUDA_VISIBLE_DEVICES'] = ''
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    sys.dont_write_bytecode = True
    sys.addaudithook(audit)
    sys.meta_path.insert(0, NoModelImports())
    sys.path.insert(0, str(ROOT))
    from server.brain.config import load_config
    from server.brain.t570_startup import harness_config, HARNESS_FEATURE_OVERRIDE, HARNESS_TTS_OVERRIDE
    from server.brain.t570_entrypoint import LIVE_ENTRYPOINT_ENABLED
    from server.brain.t570_plan import build_plan
    from server.voice.config import VoiceConfig

    config_path = ROOT/'config/config.toml'
    before = config_path.read_bytes()
    config = load_config(config_path)
    effective = harness_config(config)
    voice = VoiceConfig.from_toml(effective.as_dict())
    assert len(effective.tts['chain']) == 1 and voice.tts.engine == 'vieneu_local'
    assert voice.tts.fallback is None
    assert effective.tts['hedge_first_s'] == effective.tts['hedge_rest_s'] == []
    assert all(getattr(effective.session_policy, key) is False and
               effective.brain['policy'][key] is False for key in HARNESS_FEATURE_OVERRIDE)
    plan, _ = build_plan(ROOT)  # không lưu execution plan hoặc GO
    assert len(plan['pairs']) == 30
    assert plan['harness_feature_override'] == HARNESS_FEATURE_OVERRIDE
    assert plan['harness_tts_override'] == HARNESS_TTS_OVERRIDE
    assert config_path.read_bytes() == before
    site = Path(voice.tts.worker_python).expanduser().parent.parent
    hub = Path.home()/'.cache/huggingface/hub'
    inventory = [metadata(voice.tts.worker_python), metadata(voice.stt.models_path()),
        metadata(hub/'models--pnnbao-ump--VieNeu-TTS-v3-Turbo')]
    versions = sorted(p.name for pattern in ('vieneu-*.dist-info', 'torch-*.dist-info',
                                             'transformers-*.dist-info')
                      for p in site.glob('lib/python*/site-packages/' + pattern))
    source_files = ('server/voice/health.py', 'server/voice/tts/vieneu_local.py',
        'server/brain/t570_startup.py', 'server/brain/t570_readiness.py',
        'server/brain/t570_binding.py', 'server/brain/t570_environment.py',
        'server/brain/t570_entrypoint.py', 'server/voice/spike/t570_readiness_cpu.py',
        'server/voice/spike/t570_readiness_gpu.py', 'server/voice/spike/t570_ready_guard.py',
        'server/voice/spike/t570_ready_site/sitecustomize.py',
        'server/voice/tests/test_t570_readiness_smoke.py')
    evidence = dict(revision=subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
        scope='CPU metadata and fake tests; runtime readiness UNRUN', runtime_ready=None,
        gpu_compute_pids=None, live_entrypoint_enabled=LIVE_ENTRYPOINT_ENABLED,
        tts_override=plan['harness_tts_override'], feature_override=plan['harness_feature_override'],
        pairs=len(plan['pairs']), scored_turns=60, prelude_turns=8, warmup_turns=1,
        local_tts=dict(engine=voice.tts.engine, voice=voice.tts.voice, device=voice.tts.worker_device),
        metadata_inventory=inventory, distribution_directory_names=versions,
        config_sha256=hashlib.sha256(before).hexdigest(), config_unchanged=True,
        source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in source_files})
    import pytest
    start = time.monotonic()
    code = pytest.main(['-q', '-p', 'no:cacheprovider', '-m', 'not gpu',
        'server/voice/tests/test_health.py', 'server/brain/test_t570_readiness.py',
        'server/brain/test_t570_guards.py', 'server/brain/test_t570_entrypoint.py',
        'server/voice/tests/test_t570_readiness_smoke.py'])
    assert config_path.read_bytes() == before
    evidence.update(pytest_exit_code=int(code), elapsed_s=round(time.monotonic()-start, 3),
                    blocked_attempts=BLOCKED)
    with out.open('x') as f:
        json.dump(evidence, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(dict(evidence=str(out), exit_code=int(code), blocked_attempts=BLOCKED,
                         runtime_ready=None), ensure_ascii=False))
    return int(code) or bool(BLOCKED)


if __name__ == '__main__':
    raise SystemExit(main())
