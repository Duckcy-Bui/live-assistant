"""Startup voice dành riêng process harness; không nạp model khi import."""
import asyncio
from dataclasses import dataclass, replace
from pathlib import Path

HARNESS_LLM_OVERRIDE = {'hedge_enabled':False}

HARNESS_FEATURE_OVERRIDE = {'observe':False,'memory':False,'voice_commands':False}

HARNESS_TTS_OVERRIDE = {'engine':'vieneu_local','fallback':None,
                        'hedge_first_s':[],'hedge_rest_s':[]}


def harness_config(config):
    """Override lead21:22 chỉ trong harness; giữ đúng giọng/cấu hình node VieNeu đã ghim."""
    import copy
    chain = config.tts.get('chain', [])
    local = [node for node in chain if node.get('engine') == 'vieneu_local']
    if len(local) != 1:
        raise ValueError('harness_requires_one_vieneu_node')
    tts = copy.deepcopy(config.tts)
    tts.update(hedge_first_s=[],hedge_rest_s=[],chain=[copy.deepcopy(local[0])])
    tts['chain'][0].update(fallback=None,hedge_first_s=[],hedge_rest_s=[])
    brain = copy.deepcopy(config.brain)
    brain['policy'] = {**brain.get('policy', {}), **HARNESS_FEATURE_OVERRIDE, **HARNESS_LLM_OVERRIDE}
    return replace(config,tts=tts,brain=brain,policy=replace(config.policy,**HARNESS_LLM_OVERRIDE),
                   session_policy=replace(config.session_policy,**HARNESS_FEATURE_OVERRIDE))


@dataclass
class VoiceReady:
    factory: object
    health: object
    close: object
    readiness: dict
    condition_factory: object = None


def measurement_readiness(state):
    """Chỉ ghi kết luận/mã lý do, không ghi problems hay thông báo lỗi thô."""
    from server.voice.health import measure_ready
    ok, why = measure_ready(state)
    return {'ok': ok, 'why': why}


def tts_privacy_fields(config):
    """Dùng cùng luật T5.74 của app, xét cả tầng shop dự phòng."""
    from server.app.wiring import tts_privacy
    from server.voice.config import VoiceConfig, tts_chain
    text, mode = tts_privacy(tts_chain(VoiceConfig.from_toml(config.as_dict()).tts))
    return {'tts': text, 'tts_mode': mode}


class VoiceStartupError(RuntimeError):
    def __init__(self, cause, cleanup):
        super().__init__('voice_startup_failed')
        self.error_type = type(cause).__name__
        self.cleanup = cleanup


async def close_owned_supervisors(supervisors):
    def stop_and_verify(supervisor):
        missing = object()
        before = getattr(supervisor, 'proc', missing)
        result = {'stopped':False}
        try:
            supervisor.stop()
            thread = getattr(supervisor, '_thread', None)
            if thread is not None:
                thread.join(timeout=.5)
            after = getattr(supervisor, 'proc', missing)
            # stop() có thể trả về dù kill/wait hết hạn, hoặc đã xoá self.proc.
            # Kiểm cả handle cũ và mới, không tin state='stopped'.
            exited = all(p is None or (p is not missing and p.poll() is not None)
                         for p in (before, after))
            thread_stopped = thread is None or not thread.is_alive()
            result.update(stopped=exited and thread_stopped,
                          process_exited=exited, thread_stopped=thread_stopped)
        except Exception as exc:
            result['error_type'] = type(exc).__name__
        return result
    rows = []
    for supervisor in supervisors:
        rows.append(await asyncio.to_thread(stop_and_verify, supervisor))
    return {'stopped':all(row['stopped'] for row in rows), 'supervisors':rows}


async def prepare_real_voice(config, key_reader, runtime_dir):
    """Chỉ caller đã có GO/slot mới gọi; test patch toàn bộ preload/factory.

    Không dùng stop_all(): chỉ dừng supervisor do lần startup này sở hữu.
    Không tái sử dụng process đã nạp voice của phiên khác.
    """
    from server.voice.config import VoiceConfig
    from server.voice.bridge import preload, voice_health, make_voice_factory
    from server.voice.health import _state
    from server.voice.tts import make_engine
    from server.voice.tts.vieneu_local import supervisor_for
    if _state['status'] != 'cold':
        raise ValueError('voice_process_already_used')
    cfg = VoiceConfig.from_toml(config.as_dict())
    socket = Path(runtime_dir) / 'vieneu.sock'
    if socket.exists() or socket.is_symlink() or len(str(socket).encode()) >= 104:
        raise ValueError('voice_socket_not_private_or_too_long')
    def isolate(node):
        return replace(node, worker_socket=str(socket) if node.engine == 'vieneu_local' else node.worker_socket,
                       fallback=isolate(node.fallback) if node.fallback else None)
    cfg.tts = isolate(cfg.tts)
    supervisors = []
    async def close():
        return await close_owned_supervisors(supervisors)
    try:
        node = cfg.tts
        while node:
            if node.engine == 'vieneu_local':
                supervisor = supervisor_for(node)
                if not any(s is supervisor for s in supervisors):
                    supervisors.append(supervisor)
            node = node.fallback
        # Không wait_for(to_thread): timeout không dừng thread đang nạp model.
        await asyncio.to_thread(preload, cfg)
        state = await asyncio.to_thread(voice_health)
        factory = make_voice_factory(cfg, load_models=False,
            engine=lambda: make_engine(cfg.tts, key_provider=key_reader))
        def condition_factory(hint_ms):
            if type(hint_ms) is not int or hint_ms not in (0,250):
                raise ValueError('condition_hint_invalid')
            # New immutable-per-session config, same loaded models and owned socket.
            from copy import deepcopy
            selected=deepcopy(cfg)
            selected.vad=replace(selected.vad,stt_hint_ms=hint_ms)
            selected.stt=replace(selected.stt,shared_lock=False)
            return make_voice_factory(selected,load_models=False,
                engine=lambda:make_engine(selected.tts,key_provider=key_reader))
        return VoiceReady(factory, voice_health, close, measurement_readiness(state),condition_factory)
    except Exception as exc:
        # Chưa trả VoiceReady, caller chưa có handle để đóng: dọn tại chủ sở hữu.
        cleanup = await close()
        raise VoiceStartupError(exc, cleanup) from None
