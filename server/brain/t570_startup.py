"""Startup voice dành riêng process harness; không nạp model khi import."""
import asyncio
from dataclasses import dataclass, replace
from pathlib import Path


@dataclass
class VoiceReady:
    factory: object
    health: object
    close: object
    readiness: dict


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
    node = cfg.tts
    while node:
        if node.engine == 'vieneu_local': supervisors.append(supervisor_for(node))
        node = node.fallback
    # Không wait_for(to_thread): timeout đó không dừng được worker đang nạp.
    # Lead có thể xem startup journal; không được khởi động lần thứ hai.
    await asyncio.to_thread(preload, cfg)
    state = await asyncio.to_thread(voice_health)
    factory = make_voice_factory(cfg, load_models=False,
        engine=lambda: make_engine(cfg.tts, key_provider=key_reader))
    async def close():
        for supervisor in supervisors:
            await asyncio.to_thread(supervisor.stop)
        return {'stopped':True}
    return VoiceReady(factory, voice_health, close,
                      measurement_readiness(state))
