"""Cầu nối module voice với tầng /ws (server/app của la-frontend, L-02).

server/app tạo voice bằng `voice_factory(VoiceHooks)` rồi gọi theo `VoiceLike` (server/app/session.py).
Dùng:
    from server.voice.bridge import make_voice_factory
    voice_factory = make_voice_factory(VoiceConfig.from_dict(toml['voice']))   # nạp Whisper/VAD ngay lúc này
    app = create_app(conf, voice_factory, brain_factory)

Bridge làm thêm ba việc so với VoiceSession:
- lấy số lượt bằng hooks.next_turn() lúc speech_start (dùng chung bộ đếm với brain);
- gửi `user_text` xuống trang (final:false khi có chữ tạm, final:true khi chốt, dropped:true khi bị loại),
  theo websocket.md mục 4.4;
- cho brain gắn sổ ngân sách sau khi tạo (`set_budget`), vì AppSession tạo voice trước brain.

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from typing import Any

from .config import VoiceConfig
from .session import VoiceSession
from .speaker import BudgetGate, SpeechStream, _flatten
from .health import health, warmup
from .stt import Stt
from .tts import TtsEngine
from .tts import vieneu_local


# T5.18: thông báo khi bộ nhận giọng nói gặp lỗi và tự hồi phục (câu chữ cuối cùng do la-po chốt ở ui-copy).
STT_NOTICES = {   # chữ theo ui-copy mục 12 (la-po, T5.19)
    'stt_recovering': ('warn', 'Nhận giọng nói gặp lỗi. Đang khôi phục; phiên vẫn bật. Chờ thông báo sẵn sàng rồi nói lại.'),
    'stt_recovered': ('info', 'Nhận giọng nói đã hoạt động lại. Bạn có thể nói lại câu vừa bị bỏ.'),
    'stt_unavailable': ('error', 'Chưa khôi phục được nhận giọng nói. Phiên vẫn bật, đang tự thử lại.'),
    # T5.23: worker VieNeu tự dậy lại. Chữ tạm, la-po chốt ở ui-copy mục 13.
    'tts_local_recovering': ('warn', 'Giọng đọc trong máy gặp lỗi, đang khởi động lại. Trong lúc chờ có thể dùng giọng dự phòng.'),
    'tts_local_ready': ('info', 'Giọng đọc trong máy đã sẵn sàng lại.'),
}


def _get(ev: Any, key: str, default=None):
    return ev.get(key, default) if isinstance(ev, dict) else getattr(ev, key, default)


PREVIEW_MIN_INTERVAL_S = 3.0   # T5.93: tối đa 1 lần 'Nghe thử' mỗi 3 s (mỗi phiên)
PREVIEW_MAX_CHARS = 200        # câu nghe thử cố định (ui-copy); dài hơn là gói sai


class VoiceBridge:
    def __init__(self, hooks: Any, cfg: VoiceConfig | None = None, *, stt: Stt | None = None,
                 engine: TtsEngine | None = None, budget: BudgetGate | None = None):
        self.hooks = hooks
        self.cfg = cfg or VoiceConfig()
        self.session = VoiceSession(self.cfg, self._emit, hooks.send_audio, hooks.send_control,
                                    stt=stt, engine=engine, budget=budget,
                                    next_turn=getattr(hooks, 'next_turn', None))
        self._local_listener = None
        self._preview_at: float | None = None   # time.monotonic() lần 'Nghe thử' được nhận gần nhất
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop is not None:   # T5.23: báo trang khi worker VieNeu chết/dậy lại (gọi từ thread supervisor)
            def on_local(code: str, info: dict) -> None:
                ev = {'type': 'voice.notice', 'code': code, 'engine': 'vieneu_local', **info}
                loop.call_soon_threadsafe(lambda: loop.create_task(self._emit(ev)))
            self._local_listener = on_local
            vieneu_local.add_listener(on_local)

    # ---------- VoiceLike ----------

    async def feed_mic(self, pcm16: bytes, t_ms: float | None = None) -> None:
        """t_ms: t_ms của gói AUDIO_IN (CUỐI gói, L-30), đã quy về đồng hồ máy chủ (L-14). Không có thì dùng giờ nhận gói."""
        await self.session.feed_mic(pcm16, t_ms)

    def set_listening(self, on: bool) -> None:
        self.session.set_listening(on)          # False cũng hủy 'Nghe thử' đang chờ/phát

    def cancel_preview(self, reason: str = 'user_stop') -> bool:
        """Hủy 'Nghe thử' đang chờ/phát (app gọi khi Dừng phiên hoặc trang mất kết nối). True nếu có preview bị hủy."""
        return self.session.cancel_preview(reason)

    def set_stt_prompt(self, prompt: str | None) -> int:
        return self.session.set_stt_prompt(prompt)

    def speak(self, turn_id: int, prefetch: bool = False, budget: BudgetGate | None = None) -> SpeechStream:
        return self.session.speak(turn_id, prefetch=prefetch, budget=budget)

    async def commit(self, by: str = 'key') -> bool:
        return await self.session.commit(by)

    async def on_client(self, msg: dict) -> None:
        await self.session.on_client(msg)

    async def close(self) -> None:
        if self._local_listener:
            vieneu_local.remove_listener(self._local_listener)
            self._local_listener = None
        await self.session.close()

    # ---------- thêm cho brain ----------

    def finish_control(self, turn_id: int) -> bool:
        return self.session.finish_control(turn_id)

    def trace_session_start(self, session_id: str, by: str | None = None) -> None:
        """App gọi khi phiên thật bật (AppSession.mark_active): ghi mốc session_start {session_id} vào trace đo."""
        self.session.trace_session_start(session_id, by)

    def set_half_duplex(self, on: bool) -> None:
        self.session.set_half_duplex(on)

    # ---------- cài đặt chạy (T5.24, websocket.md 11.1) ----------

    def _local_engines(self) -> list:
        return [e for e in _flatten(self.session.engine) if isinstance(e, vieneu_local.VieneuLocalTts)]

    def capture_level(self) -> dict | None:
        """T5.49 (tên chốt với la-frontend): mức thu micro nguồn mặc định của PipeWire, CHỈ ĐỌC, đồng bộ, ≤2 s.
        {'volume': 1.0, 'muted': False, 'target': '@DEFAULT_AUDIO_SOURCE@', 'expected': 0.5, 'ok': False};
        đọc không được thì None (không ném lỗi). App gọi trong asyncio.to_thread lúc session_start."""
        from .mic_level import read_capture_level
        try:
            lv = read_capture_level()
        except Exception:  # noqa: BLE001
            return None
        if lv['volume'] is None:
            return None
        return {'volume': lv['volume'], 'muted': bool(lv['muted']), 'target': lv['node'],
                'expected': lv['expected'], 'ok': lv['ok']}

    def voice_catalog(self) -> list[dict]:
        """Giọng VieNeu chọn được: [{'id', 'name'}], ID = tên đúng của gói (dùng được trong config). Chuỗi TTS
        không có vieneu_local thì rỗng."""
        if not self._local_engines():
            return []
        return [{'id': v, 'name': v} for v in vieneu_local.VOICES]

    def apply_settings(self, values: dict) -> set[str]:
        """{'tts_voice': id | None}: đổi giọng VieNeu của phiên này, áp từ câu bắt đầu tổng hợp sau lúc gọi (câu đang
        đọc giữ giọng cũ). None = giọng trong config. ID lạ hoặc chuỗi không có VieNeu thì không áp. Trả các khoá đã áp."""
        applied: set[str] = set()
        if 'tts_voice' in values:
            v = values['tts_voice']
            engines = self._local_engines()
            if engines and (v is None or v in vieneu_local.VOICES):
                for e in engines:
                    e.voice = v
                applied.add('tts_voice')
        return applied

    async def preview_voice(self, voice: Any, text: Any) -> dict:
        """T5.93 'Nghe thử' (L-53): đọc `text` (câu cố định trong ui-copy, app gửi) bằng giọng VieNeu `voice`, chỉ VieNeu
        trong máy, 0đ: KHÔNG có tầng shop/Piper dự phòng, không xin ngân sách, không gửi sự kiện tiền. Chỉ khi phiên
        đang idle (không nói, không chờ trả lời, người dùng không đang nói), tối đa 1 lần mỗi 3 s. Không đổi giọng đã
        chọn của phiên. Audio đi như lượt thường (TTS_OUT theo turn), mọi tin điều khiển của lượt này có `preview: true`.
        Trả {'ok': True, 'turn', 'voice'} hoặc {'ok': False, 'code'}; code: bad_voice | bad_text | no_local_tts |
        busy | rate_limited | tts_local_unavailable | no_turn."""
        def loi(code: str) -> dict:
            return {'ok': False, 'code': code}
        if voice is not None and (not isinstance(voice, str) or voice not in vieneu_local.VOICES):
            return loi('bad_voice')          # None = giọng hiện tại của phiên ("Theo cấu hình" ở trang)
        if not isinstance(text, str) or not text.strip() or len(text) > PREVIEW_MAX_CHARS:
            return loi('bad_text')
        engines = self._local_engines()
        if not engines:
            return loi('no_local_tts')
        st = self.session.stream
        if self.session.state != 'idle' or (st is not None and not st._result.done()):
            return loi('busy')
        now = time.monotonic()
        if self._preview_at is not None and now - self._preview_at < PREVIEW_MIN_INTERVAL_S:
            return loi('rate_limited')
        base = engines[0]
        if base.sup.state != 'ready':
            return loi('tts_local_unavailable')      # không rơi sang shop/Piper: báo để trang nói rõ
        next_turn = getattr(self.hooks, 'next_turn', None)
        if not callable(next_turn):
            return loi('no_turn')
        turn = next_turn()
        voice = voice if voice is not None else base.current_voice
        engine = vieneu_local.VieneuLocalTts(base.cfg)  # bản riêng: giọng nghe thử không đổi giọng của phiên
        engine.voice = voice
        send = self.hooks.send_control

        async def ctl(m: dict) -> None:
            await send({**m, 'preview': True})
        self._preview_at = now
        self.session.preview(turn, engine, text.strip(), send_control=ctl)
        return {'ok': True, 'turn': turn, 'voice': voice}

    def set_budget(self, budget: BudgetGate | None) -> None:
        """Brain gọi sau khi tạo: mọi request TTS từ lượt sau sẽ xin ngân sách qua sổ này."""
        self.session.budget = budget

    @property
    def state(self) -> str:
        return self.session.state

    # ---------- bên trong ----------

    async def _emit(self, ev: dict) -> None:
        t = _get(ev, 'type')
        turn = _get(ev, 'turn')
        if t == 'user.transcript_preview':
            await self.hooks.send_control({'type': 'user_text', 'turn': turn, 'text': ev['text'], 'final': False})
        elif t == 'user.utterance':
            await self.hooks.send_control({'type': 'user_text', 'turn': turn, 'text': ev['text'], 'final': True})
        elif t == 'user.turn_pending':
            await self.hooks.send_control({'type': 'turn_pending', 'turn': turn, 'remaining_ms': ev['remaining_ms'],
                                           'deadline_ms': ev['deadline_ms']})
        elif t == 'user.speech_resume':
            await self.hooks.send_control({'type': 'turn_pending', 'turn': turn, 'remaining_ms': None,
                                           'deadline_ms': None})
        elif t == 'voice.notice' and ev.get('code') in STT_NOTICES:
            level, msg = STT_NOTICES[ev['code']]
            await self.hooks.send_control({'type': 'notice', 'level': level, 'code': ev['code'], 'message': msg})
        elif t == 'voice.error' and ev.get('code') == 'stt_unavailable' and ev.get('attempt') in (1, 3):
            level, msg = STT_NOTICES['stt_unavailable']
            await self.hooks.send_control({'type': 'notice', 'level': level, 'code': 'stt_unavailable', 'message': msg})
        elif t == 'user.utterance_rejected':
            await self.hooks.send_control({'type': 'user_text', 'turn': turn, 'text': '', 'final': True,
                                           'dropped': True})
        await self.hooks.emit(ev)


def preload(cfg: VoiceConfig) -> dict:
    """Nạp và làm nóng Whisper, Silero, Piper một lần cho cả process, trước khi nhận kết nối (chặn vài giây).
    Trả số đo ms. Tình trạng xem bằng voice_health()."""
    return warmup(cfg)


def voice_health() -> dict:
    """Cho tầng /ws: {'ready', 'status', 'gpu', 'models', 'warmup', 'problems', ...}. Xem server/voice/health.py."""
    return health()


def make_voice_factory(cfg: VoiceConfig | None = None, *, load_models: bool = True,
                       **kw) -> Callable[[Any], VoiceBridge]:
    """Trả voice_factory cho create_app(). kw (stt, engine, budget) chủ yếu để test."""
    from .config import check_tts_chain
    cfg = cfg or VoiceConfig()
    check_tts_chain(cfg)   # T4.20: từ chối chuỗi TTS có Gemini (kể cả khi không nạp model)
    if load_models and 'stt' not in kw:
        preload(cfg)

    def factory(hooks: Any) -> VoiceBridge:
        return VoiceBridge(hooks, cfg, **{k: (v() if callable(v) and k in ('stt', 'engine') else v)
                                          for k, v in kw.items()})
    return factory
