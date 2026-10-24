"""Readiness 0đ riêng. Chỉ --run-readiness + GO/ref/revision rõ mới nạp model.

Không CLI T5.70 trả tiền, không ledger/key/HTTP/TCP; worker Unix riêng được audit.
Sau khi process này thoát phải kiểm GPU/cổng bằng lệnh trong docs.
"""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def gpu_pids():
    result = subprocess.run(['nvidia-smi', '--query-compute-apps=pid',
        '--format=csv,noheader,nounits'], capture_output=True, text=True, check=True, timeout=5)
    rows = [r.strip() for r in result.stdout.splitlines() if r.strip()]
    if any(not r.isdigit() or int(r) <= 0 for r in rows):
        raise ValueError('gpu_query_invalid')
    return sorted(set(map(int, rows)))


def ports_clear(port):
    result = subprocess.run(['ss', '-H', '-ltn', f'( sport = :8770 or sport = :{port} )'],
        capture_output=True, text=True, check=True, timeout=5)
    return not result.stdout.strip()


def save(path, state):
    # Helper chỉ chạm runtime riêng mkdtemp700; report600, không có text/audio/key.
    raw = json.dumps(state, ensure_ascii=False, indent=2).encode()+b'\n'
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW, 0o600)
    try:
        os.write(fd, raw)
        os.fsync(fd)
    finally:
        os.close(fd)


async def readiness(config, runtime, state, *, prepare=None, probe=None):
    from server.brain.t570_startup import prepare_real_voice, harness_config, measurement_readiness
    from server.voice.cap_audio import await_task_settled
    effective = harness_config(config)
    assert len(effective.tts['chain']) == 1
    assert effective.tts['chain'][0]['engine'] == 'vieneu_local'
    assert all(getattr(effective.session_policy, k) is False and effective.brain['policy'][k] is False
               for k in ('observe', 'memory', 'voice_commands'))
    prepare = prepare or prepare_real_voice
    probe = probe or gpu_pids
    voice = None
    def reject_key():
        raise AssertionError('readiness_key_forbidden')
    try:
        state['state'] = 'VOICE_STARTUP'; save(runtime/'report.json', state)
        # Không cancel to_thread preload. Mọi cancel caller chờ startup xong rồi close.
        task = asyncio.create_task(prepare(effective, reject_key, runtime))
        voice, cancelled = await await_task_settled(task)
        state['cancelled'] = cancelled
        if cancelled:
            state['state'] = 'CANCELLED'
        else:
            state['checks'] = []
            for arm in ('A', 'B'):
                h = await asyncio.to_thread(voice.health)
                ready = measurement_readiness(h)
                pids = await asyncio.to_thread(probe)
                worker = (h.get('vieneu') or {}).get('pid')
                allowed = [os.getpid(), worker] if type(worker) is int and worker > 0 else [os.getpid()]
                row = dict(arm=arm, **ready, compute_pids=pids, allowed_pids=allowed)
                state['checks'].append(row); save(runtime/'report.json', state)
                if not ready['ok'] or not set(pids) <= set(allowed):
                    raise ValueError('readiness_or_gpu_failed')
            state['state'] = 'READY_SMOKE_ONLY'
    except Exception as exc:
        state.update(state='BLOCKED', error_type=type(exc).__name__)
        cleanup = getattr(exc, 'cleanup', None)
        if isinstance(cleanup, dict): state['startup_cleanup'] = cleanup
    finally:
        if voice is not None:
            close_task = asyncio.create_task(voice.close())
            try:
                closed, cancelled = await await_task_settled(close_task)
                state['close'] = closed
                state['cancelled'] = state.get('cancelled', False) or cancelled
                if cancelled or not isinstance(closed, dict) or closed.get('stopped') is not True:
                    state['state'] = 'BLOCKED_CLOSE_OR_CANCEL'
            except Exception as exc:
                state.update(state='BLOCKED_CLOSE_ERROR', close_error_type=type(exc).__name__)
        state['socket_gone'] = not (runtime/'vieneu.sock').exists() and not (runtime/'vieneu.sock').is_symlink()
        state['denied_events'] = sum(len(p.read_text().splitlines()) for p in runtime.glob('denied-*.log'))
        if state['denied_events'] or not state['socket_gone']:
            state['state'] = 'BLOCKED_AUDIT_OR_SOCKET'
        save(runtime/'report.json', state)
    return state


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-readiness', action='store_true')
    p.add_argument('--verify-clean', action='store_true', help='chỉ kiểm GPU/cổng sau process readiness thoát')
    p.add_argument('--go-ref', required=True)
    p.add_argument('--expected-revision', required=True)
    p.add_argument('--port', type=int, default=18770)
    args = p.parse_args(argv)
    revision = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    if (args.run_readiness == args.verify_clean or not args.go_ref.strip() or args.expected_revision != revision or
            not 1024 <= args.port <= 65535 or args.port == 8770):
        raise ValueError('readiness_GO_revision_or_port_missing')
    if args.verify_clean:
        pids = gpu_pids()
        clear = ports_clear(args.port)
        print(json.dumps(dict(state='CLEAN' if not pids and clear else 'BLOCKED_CLEANUP',
                              compute_pids=pids, ports_clear=clear, revision=revision)))
        return 0 if not pids and clear else 2
    if any(os.environ.get(k) for k in ('LA_VIENEU_LEADIN_FRAMES', 'LA_VIENEU_DECODE_FRAMES')):
        raise ValueError('scheduler_override_forbidden')
    # GO/ref là ràng buộc vận hành theo lead, không phải cơ chế tự cấp GO.
    runtime = Path(tempfile.mkdtemp(prefix='la-t570-ready-'))
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
        XDG_RUNTIME_DIR=str(runtime), LA_T570_READY_RUNTIME=str(runtime))
    site = ROOT/'server/voice/spike/t570_ready_site'
    os.environ['PYTHONPATH'] = str(site)+os.pathsep+str(ROOT)
    from server.voice.spike.t570_ready_guard import install
    install(runtime)
    from server.brain.config import load_config
    state = dict(state='PREFLIGHT', revision=revision, go_ref=args.go_ref, runtime=str(runtime),
                 pid=os.getpid(), API_calls=0, slot_released=False, GPU_after_exit='UNVERIFIED')
    save(runtime/'report.json', state)
    print(json.dumps(dict(runtime=str(runtime), report=str(runtime/'report.json'))), flush=True)
    try:
        if gpu_pids() or not ports_clear(args.port):
            raise ValueError('gpu_or_port_busy')
        config = load_config(ROOT/'config/config.toml')
        state['config_sha256'] = hashlib.sha256(config.path.read_bytes()).hexdigest()
        asyncio.run(readiness(config, runtime, state))
    except Exception as exc:
        state.update(state='BLOCKED', error_type=type(exc).__name__)
        save(runtime/'report.json', state)
    print(json.dumps(dict(state=state['state'], report=str(runtime/'report.json')), ensure_ascii=False))
    return 0 if state['state'] == 'READY_SMOKE_ONLY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
