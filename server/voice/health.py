"""Nạp sẵn, làm nóng và báo tình trạng module voice (GĐ2).

- warmup(cfg): nạp Whisper (GPU), Silero (CPU) và Piper (CPU, nếu có trong chuỗi TTS) một lần cho cả process,
  rồi chạy một câu giả qua từng model để lượt đầu tiên của người dùng không bị chậm. Trả số đo (ms).
- health(): dict cho tầng /ws báo "sẵn sàng" trên trang: GPU, model đã nạp, VRAM còn trống, lỗi.

Không gọi API ngoài. Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

from .config import REPO_ROOT, TtsConfig, VoiceConfig

WARM_AUDIO = REPO_ROOT / 'tests/fixtures/tts/gemini-2.5-flash-preview-tts__Kore__s0.mp3'
MIN_FREE_VRAM_MIB = 500        # dưới mức này báo 'degraded' (Whisper cần thêm ~150 MiB khi chạy)
GPU_CACHE_S = 5.0

_lock = threading.Lock()
_state: dict = {'status': 'cold', 'models': {}, 'warmup': None, 'errors': []}
_gpu_cache: tuple[float, dict | None] = (0.0, None)


def gpu_info(force: bool = False) -> dict | None:
    """Thông tin GPU 0 qua nvidia-smi (cache 5 s). None nếu không có GPU/driver."""
    global _gpu_cache
    now = time.monotonic()
    if not force and now - _gpu_cache[0] < GPU_CACHE_S:
        return _gpu_cache[1]
    info = None
    if shutil.which('nvidia-smi'):
        r = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,memory.used,memory.free,driver_version',
                            '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            name, total, used, free, drv = [x.strip() for x in r.stdout.strip().splitlines()[0].split(',')]
            info = {'name': name, 'total_mib': int(total), 'used_mib': int(used), 'free_mib': int(free),
                    'driver': drv, 'process_mib': process_vram_mib()}
    _gpu_cache = (now, info)
    return info


def process_vram_mib(pid: int | None = None) -> int | None:
    """VRAM mà process này đang giữ (nvidia-smi --query-compute-apps)."""
    pid = pid or os.getpid()
    r = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True, timeout=5)
    for line in r.stdout.splitlines():
        parts = [x.strip() for x in line.split(',')]
        if len(parts) == 2 and parts[0] == str(pid):
            return int(parts[1])
    return 0 if r.returncode == 0 else None


def rss_mib() -> float:
    with open('/proc/self/status') as f:
        for line in f:
            if line.startswith('VmRSS:'):
                return int(line.split()[1]) / 1024
    return 0.0


def _tts_chain(cfg: TtsConfig | None) -> list[TtsConfig]:
    out = []
    while cfg is not None:
        out.append(cfg)
        cfg = cfg.fallback
    return out


def _warm_audio() -> np.ndarray:
    if WARM_AUDIO.exists():
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(WARM_AUDIO), '-f', 'f32le', '-ac', '1', '-ar', '16000',
                              '-'], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    return np.zeros(16000, np.float32)


def warmup(cfg: VoiceConfig | None = None) -> dict:
    """Nạp và làm nóng mọi model (gọi lặp không nạp lại). Trả số đo ms; lỗi ghi vào health()['errors']."""
    from .stt import Stt, get_model
    from .vad import StreamingVad, _session
    from .config import check_tts_chain
    cfg = cfg or VoiceConfig()
    chain_warnings = check_tts_chain(cfg)   # T4.20: chuỗi có Gemini thì dừng ngay lúc khởi động
    with _lock:
        if _state['status'] == 'ready':
            return _state['warmup']
        _state['status'] = 'loading'
        rep: dict = {}
        errors: list[str] = []
        t_all = time.monotonic()
        try:
            t = time.monotonic(); model = get_model(cfg.stt); rep['whisper_load_ms'] = _ms(t)
            _state['models']['whisper'] = 'loaded'
            audio = _warm_audio()
            stt = Stt(cfg.stt, model=model)
            t = time.monotonic(); stt.transcribe_sync(audio, None); rep['whisper_warm_ms'] = _ms(t)
            t = time.monotonic(); r = stt.transcribe_sync(audio, None); rep['whisper_after_warm_ms'] = _ms(t)
            rep['whisper_text_ok'] = bool(r.text)
            stt.close()
        except Exception as e:  # noqa: BLE001 - báo lên health, không làm sập server
            _state['models']['whisper'] = 'error'
            errors.append(f'whisper: {type(e).__name__}: {str(e)[:200]}')
        try:
            t = time.monotonic(); _session(); rep['silero_load_ms'] = _ms(t)
            v = StreamingVad(cfg.vad)
            t = time.monotonic(); v.push(np.zeros(16000, '<i2').tobytes()); rep['silero_warm_ms'] = _ms(t)
            _state['models']['silero'] = 'loaded'
        except Exception as e:  # noqa: BLE001
            _state['models']['silero'] = 'error'
            errors.append(f'silero: {type(e).__name__}: {str(e)[:200]}')
        piper = next((c for c in _tts_chain(cfg.tts) if c.engine == 'piper'), None)
        if piper is None:
            _state['models']['piper'] = 'not_used'
        else:
            try:
                from .tts.piper import PiperTts
                eng = PiperTts(piper)
                if not os.path.exists(eng.path):
                    raise FileNotFoundError(eng.path)
                t = time.monotonic(); eng._synth_sync('Xin chào.'); rep['piper_load_warm_ms'] = _ms(t)
                t = time.monotonic(); eng._synth_sync('Xin chào.'); rep['piper_after_warm_ms'] = _ms(t)
                _state['models']['piper'] = 'loaded'
            except Exception as e:  # noqa: BLE001 - Piper chỉ là tầng dự phòng cuối: báo degraded
                _state['models']['piper'] = 'error'
                errors.append(f'piper: {type(e).__name__}: {str(e)[:200]}')
        vieneu = next((c for c in _tts_chain(cfg.tts) if c.engine == 'vieneu_local'), None)
        if vieneu is None:
            _state['models']['vieneu'] = 'not_used'
        else:
            # T4.40: khởi động worker VieNeu (tiến trình riêng) và chờ sẵn sàng; lỗi thì chuỗi dùng tầng sau.
            from .tts.vieneu_local import supervisor_for
            sup = supervisor_for(vieneu)
            _state['vieneu_sup'] = sup
            t = time.monotonic()
            sup.start()
            ok = sup.wait_ready(180)
            rep['vieneu_ready_ms'] = _ms(t)
            _state['models']['vieneu'] = 'loaded' if ok else 'error'
            if not ok:
                errors.append(f'vieneu: {sup.state} {sup.last_error or ""}'.strip())
        errors += chain_warnings
        rep['total_ms'] = _ms(t_all)
        g = gpu_info(force=True)
        rep['vram_process_mib'] = g and g.get('process_mib')
        rep['rss_mib'] = round(rss_mib(), 1)
        _state['warmup'] = rep
        _state['errors'] = errors
        core_ok = _state['models'].get('whisper') == 'loaded' and _state['models'].get('silero') == 'loaded'
        _state['status'] = 'ready' if core_ok else 'error'
        return rep


def health() -> dict:
    """Cho tầng /ws: ready=True khi Whisper và Silero đã nạp, đã làm nóng, có GPU.
    status: 'cold' | 'loading' | 'ready' | 'degraded' (thiếu Piper hoặc VRAM còn < 500 MiB) | 'error'."""
    g = gpu_info()
    status = _state['status']
    reasons = list(_state['errors'])
    if g is None:
        reasons.append('không thấy GPU (nvidia-smi)')
        if status == 'ready':
            status = 'error'
    elif g['free_mib'] < MIN_FREE_VRAM_MIB:
        reasons.append(f'VRAM còn {g["free_mib"]} MiB < {MIN_FREE_VRAM_MIB} MiB')
        if status == 'ready':
            status = 'degraded'
    if status == 'ready' and _state['models'].get('piper') == 'error':
        status = 'degraded'
    sup = _state.get('vieneu_sup')
    vieneu = sup.health() if sup is not None else None
    if vieneu is not None and vieneu['state'] != 'ready':
        reasons.append(f"vieneu worker: {vieneu['state']}")
        if status == 'ready':
            status = 'degraded'   # vẫn nói được bằng tầng sau (shop, Piper)
    return {'ready': status in ('ready', 'degraded'), 'status': status, 'gpu': g,
            'models': dict(_state['models']), 'warmup': _state['warmup'], 'problems': reasons, 'vieneu': vieneu,
            'min_free_vram_mib': MIN_FREE_VRAM_MIB}


def measure_ready(h: dict) -> tuple[bool, list[str]]:
    """Điều kiện CHẶT cho phép đo/A-B (T5.70, voice.md mục 18): khác `ready` của /ready (cho cả 'degraded'). Đo chỉ
    hợp lệ khi đường nói là VieNeu trong máy đã sẵn sàng, không phải tầng dự phòng shop/Piper. Fail-closed: thiếu
    trường hoặc sai kiểu cũng là chưa sẵn sàng. Trả (ok, mã lý do)."""
    why: list[str] = []
    if not isinstance(h, dict):
        return False, ['health_invalid']
    if h.get('status') != 'ready':
        why.append(f"status_{h.get('status')}")
    models = h.get('models') if isinstance(h.get('models'), dict) else {}
    for m in ('whisper', 'silero', 'vieneu'):
        if models.get(m) != 'loaded':
            why.append(f'{m}_{models.get(m)}')
    w = h.get('warmup') if isinstance(h.get('warmup'), dict) else {}
    if w.get('whisper_text_ok') is not True:
        why.append('whisper_not_warmed')
    v = h.get('vieneu') if isinstance(h.get('vieneu'), dict) else {}
    pid = v.get('pid')
    if v.get('state') != 'ready':
        why.append(f"vieneu_worker_{v.get('state')}")
    if type(pid) is not int or pid <= 0:
        why.append('vieneu_pid_invalid')
    g = h.get('gpu') if isinstance(h.get('gpu'), dict) else None
    if g is None:
        why.append('no_gpu')
    elif not isinstance(g.get('free_mib'), int) or g['free_mib'] < MIN_FREE_VRAM_MIB:
        why.append('low_vram')
    problems = h.get('problems')
    if not isinstance(problems, list) or problems:
        why.append('problems')
    return not why, why


def _reset_for_test() -> None:
    _state.update(status='cold', models={}, warmup=None, errors=[])
    _state.pop('vieneu_sup', None)


def _ms(t: float) -> int:
    return int((time.monotonic() - t) * 1000)
