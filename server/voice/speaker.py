"""Đọc từng câu: brain đẩy chữ theo dòng chảy → cắt câu → TTS → gói PCM ~100 ms xuống trang.

Theo docs/contracts/voice.md mục 3.4 và websocket.md mục 4.4 (tts_start / TTS_OUT / tts_end / tts_stop / tts_state).
- Giữ ngân sách trước MỖI request TTS (BudgetGate của brain); đối soát đúng một lần mỗi tts_request_id.
- Tối đa max_inflight câu tổng hợp cùng lúc; gửi theo đúng thứ tự câu.
- Engine dự phòng là một request khác, có tts_request_id riêng; chỉ chuyển khi chưa có byte đầu.
- spoken_text chỉ gồm phần trang báo đã phát (tts_state end/stopped).

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
import itertools
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass, field
from typing import Literal, Protocol

from .config import TtsConfig
from .textnorm import SentenceSplitter, for_tts
from .tts import FallbackTts, TtsEngine, TtsError
from .tts.base import credit_to_vnd

log = logging.getLogger('server.voice.tts')
_STREAM_IDS = itertools.count(1)   # T5.70: stream_id ổn định trong tiến trình (phân biệt bản soạn/revision cùng lượt)

UPPER_MS_PER_CHAR = 120 * 1.5   # trần ước tính thời lượng audio để giữ ngân sách (đo: ~66 ms/ký tự)
# T4.100: engine có `reports_start` (worker VieNeu chạy từng câu một) tính timeout byte đầu từ lúc worker thật sự bắt đầu
# câu; thời gian xếp hàng sau câu trước có trần riêng này (lần đo I: câu trước 12–15 s audio làm câu sau chờ >6 s).
QUEUE_MAX_S = 30.0
STOP_ACK_TIMEOUT_S = 0.3
ACK_GRACE_S = 2.0


class BudgetGate(Protocol):
    async def reserve(self, request_id: str, upper_vnd: float) -> bool: ...
    def settle(self, request_id: str, vnd: float, status: Literal['estimated', 'final']) -> None: ...
    def mark_unknown(self, request_id: str) -> None: ...


class NoBudget:
    """Dùng cho test hoặc khi brain chưa nối sổ ngân sách: luôn cho phép."""

    async def reserve(self, request_id, upper_vnd):
        return True

    def settle(self, request_id, vnd, status):
        pass

    def mark_unknown(self, request_id):
        pass


@dataclass
class AudioOut:
    turn: int
    seg: int
    rate: int
    pcm: bytes


@dataclass
class SpeechResult:
    turn_id: int
    completed: bool
    spoken_text: str
    sentences_total: int
    sentences_played: int
    cost_vnd: float
    cost_unknown: int = 0
    reason: str | None = None
    timing: dict = field(default_factory=dict)   # mốc L-14 (giờ Unix ms, đồng hồ máy chủ)
    deferred: int = 0                             # L-27: câu soạn sẵn bị trần lượt từ chối, đã hoãn tới promote
    failed_segs: list = field(default_factory=list)   # câu không phát được chút audio nào vì TTS lỗi / hết tiền
    # Trạng thái từng câu: 'played' (trang báo phát hết) | 'partial' (dừng giữa câu) | 'unacked' (đã gửi audio,
    # trang chưa báo) | 'failed' (TTS lỗi / hết tiền) | 'cancelled' (lượt bị huỷ trước khi câu có audio) |
    # 'pending' (chưa xong khi kết thúc). Lý do huỷ cả lượt nằm ở `reason`.
    seg_status: list = field(default_factory=list)
    unplayed_segs: list = field(default_factory=list)  # mọi câu không phải 'played'


class _Race:
    """Trạng thái cuộc đua giữa các tầng TTS của một câu (L-29)."""

    def __init__(self):
        self.tasks: dict[int, asyncio.Task] = {}
        self.winner: int | None = None
        self.no_remote = False            # T4.93: shop từ chối key/quyền (401/403): bỏ tầng shop, vẫn thử tầng trong máy
        self.changed = asyncio.Event()
        self.started: dict[int, float] = {}   # T4.40: lúc engine thật sự bắt đầu câu (hết xếp hàng), giờ loop
        self.budget_denied: set[int] = set()  # L-47: tầng bị từ chối ngân sách (chưa gọi engine)

    def mark_started(self, attempt: int) -> None:
        if attempt not in self.started:
            self.started[attempt] = asyncio.get_running_loop().time()
            self.changed.set()

    def claim(self, attempt: int) -> bool:
        if self.winner is not None:
            return self.winner == attempt
        self.winner = attempt
        for k, t in self.tasks.items():
            if k != attempt:
                t.cancel()
        self.changed.set()
        return True


@dataclass
class _Seg:
    idx: int
    text: str                    # câu brain viết (dùng cho spoken_text và tts_start.text)
    say: str                     # câu đã chuẩn hoá để đọc
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    task: asyncio.Task | None = None
    samples: int = 0
    error: str | None = None
    client: str | None = None    # 'start' | 'end' | 'stopped'
    played_ms: int | None = None
    gen_samples: int = 0         # T4.40: số mẫu bản thắng đã sinh (kể cả chưa gửi xuống trang)
    sent_t: float | None = None  # giờ loop lúc gửi tts_start
    play_t: float | None = None  # giờ loop lúc trang báo bắt đầu phát
    end_t: float | None = None   # giờ loop lúc trang báo phát xong / dừng


Emit = Callable[[dict], Awaitable[None]]


class SpeechStream:
    def __init__(self, turn_id: int, engine: TtsEngine, cfg: TtsConfig, *,
                 send_audio: Callable[[AudioOut], Awaitable[None]], send_control: Emit, emit: Emit,
                 budget: BudgetGate | None = None, on_first_audio: Callable[[], None] | None = None,
                 prefetch: bool = False, telemetry: Callable[[dict], None] | None = None):
        """prefetch=True (L-17): soạn sẵn tối đa cfg.prefetch_segments câu, đệm PCM trong RAM, không gửi gì xuống
        trang cho tới khi `await promote()`. Hủy trước khi promote thì không gửi tts_stop.
        telemetry (T5.70, chỉ cho harness đo bằng fixture; production None): gọi telemetry(dict) với các sự kiện
        stream_start / delta (có CHỮ nguyên văn) / cut / segment (có raw/say) / promote / end / cancel; mỗi dict có
        ev, turn_id, stream_id, t_ms (cùng đồng hồ với timing), t_mono_ns. Lỗi trong callback bị bỏ qua."""
        self.turn_id = turn_id
        self.cfg = cfg
        self.engines = _flatten(engine)
        self.rate = self.engines[0].sample_rate
        self.send_audio, self.send_control = send_audio, send_control
        self._emit_raw = emit
        self.budget = budget or NoBudget()
        self.on_first_audio = on_first_audio
        self.telemetry = telemetry
        self.stream_id = next(_STREAM_IDS)
        self._fed = 0                    # số ký tự đã nhận qua feed() (offset Unicode của delta kế tiếp)
        self._pieces = 0                 # số đoạn splitter/feed_sentence đã trả (khớp cut.piece với segment.piece)
        self.splitter = SentenceSplitter(cfg.first_clause_min_chars, first_max_chars=cfg.first_segment_max_chars,
                                         on_cut=self._on_cut if telemetry else None,
                                         any_comma=cfg.first_clause_any_comma)
        self.segs: list[_Seg] = []
        self.cursor = 0
        self.ended = False
        self.cancelled: str | None = None
        self.any_audio = False
        self.cost_vnd = 0.0
        self.cost_unknown = 0
        self.deferred = 0        # L-27: số câu soạn sẵn bị trần lượt từ chối và được hoãn tới promote
        self.timing: dict[str, float] = {}
        self.promoted = not prefetch
        self._promote_loop_t: float | None = None
        self._promote_ev = asyncio.Event()
        if self.promoted:
            self._promote_ev.set()
        self._new = asyncio.Event()
        self._acked = asyncio.Event()
        self._stop_ack = asyncio.Event()
        self._result: asyncio.Future[SpeechResult] = asyncio.get_running_loop().create_future()
        self._pump = asyncio.create_task(self._run())
        self._tele('stream_start', prefetch=prefetch)

    async def emit(self, ev: dict) -> None:
        if ev.get('type') == 'voice.cost' and ev.get('vnd') is not None:
            ev = {**ev, 'credit_usd': round(ev['vnd'] / credit_to_vnd(), 6)}   # L-35: bảng tiền credit và đồng
        await self._emit_raw(ev)

    # ---------- phía brain ----------

    def feed(self, text_delta: str) -> None:
        if self.ended or self.cancelled:
            return
        if self.telemetry:
            self._tele('delta', text=text_delta, offset=self._fed, len=len(text_delta))
        self._fed += len(text_delta)
        for s in self.splitter.feed(text_delta):
            self._add(s)

    def feed_sentence(self, text: str) -> None:
        """Một câu đã hoàn chỉnh (vd câu quan sát của brain): đọc nguyên một đoạn TTS, không qua SentenceSplitter
        (không cắt ở ; , hay giới hạn 60 ký tự). Vẫn chuẩn hoá chữ, xin ngân sách, hedge L-29, cancel/promote như cũ.
        Không trộn với feed() trong cùng một stream."""
        if self.ended or self.cancelled:
            return
        if self.telemetry:
            self._tele('cut', piece=self._pieces, reason='feed_sentence', raw_len=len(text.strip()))
        self._add(text.strip())

    def end(self) -> None:
        if self.ended or self.cancelled:
            return
        for s in self.splitter.flush():
            self._add(s)
        self.ended = True
        self._tele('end')
        self._new.set()

    async def cancel(self, reason: str) -> None:
        """reason: 'barge_in' | 'user_stop' | 'superseded' | 'error'. Dừng ngay, chờ trang xác nhận tối đa 0,3 s."""
        if self.cancelled or self._result.done():
            return
        self.cancelled = reason
        self.timing['cancel_ms'] = _now_ms()
        self._tele('cancel', reason=reason)
        tasks = [self._pump] + [s.task for s in self.segs if s.task]
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if self.promoted:   # chưa promote thì trang chưa nhận gì, không cần tts_stop
            try:
                await self.send_control({'type': 'tts_stop', 'turn': self.turn_id, 'reason': reason, 't_ms': _now_ms()})
            except Exception as e:  # noqa: BLE001 - mất kết nối: vẫn phải kết thúc stream
                log.warning('gửi tts_stop lỗi: %s', type(e).__name__)
        if self.any_audio:
            try:
                await asyncio.wait_for(self._stop_ack.wait(), STOP_ACK_TIMEOUT_S)
            except asyncio.TimeoutError:
                pass
        await self._finish(completed=False)

    async def done(self) -> SpeechResult:
        return await asyncio.shield(self._result)

    # ---------- phía trang ----------

    def on_client(self, msg: dict) -> None:
        """tts_state {turn, seg, state: start|end|stopped, played_ms}."""
        if msg.get('type') != 'tts_state' or msg.get('turn') != self.turn_id:
            return
        k = msg.get('seg')
        if not isinstance(k, int) or not 0 <= k < len(self.segs):
            return
        seg = self.segs[k]
        st = msg.get('state')
        now = asyncio.get_running_loop().time()
        if st == 'start':
            seg.client = seg.client or 'start'
            seg.play_t = seg.play_t or now
            if k == 0 and msg.get('t_ms') is not None:
                self.timing.setdefault('playback_start_ms', msg['t_ms'])
        elif st == 'end':
            seg.client, seg.played_ms = 'end', msg.get('played_ms')
            seg.end_t = seg.end_t or now
            asyncio.get_running_loop().create_task(self.emit(
                {'type': 'assistant.speech_progress', 'turn_id': self.turn_id, 'sentence': k, 'text': seg.text}))
            self._acked.set()
        elif st == 'stopped':
            seg.client, seg.played_ms = 'stopped', msg.get('played_ms')
            seg.end_t = seg.end_t or now
            if msg.get('t_ms') is not None:
                self.timing.setdefault('client_stopped_ms', msg['t_ms'])
            self._stop_ack.set()

    STOP_TIMING_KEYS = {'rx_ms': 'client_stop_rx_ms', 'stopped_sent_ms': 'client_stopped_sent_ms',
                        'silent_ms': 'client_silent_ms', 'audible_silent_ms': 'client_audible_silent_ms',
                        'output_latency_ms': 'client_output_latency_ms', 'clock_rtt_ms': 'client_clock_rtt_ms',
                        'playing_nodes_at_stop': 'client_playing_nodes_at_stop'}   # tên chốt với la-frontend (43d7a10)

    def on_stop_timing(self, msg: dict) -> None:
        """T5.48 (chỉ khi trang bật đo nói chen): các mốc *_ms đã là giờ máy chủ. Lấy lần đầu, chỉ nhận số hữu hạn."""
        import math
        for src, key in self.STOP_TIMING_KEYS.items():
            v = msg.get(src)
            if type(v) in (int, float) and math.isfinite(v):
                self.timing.setdefault(key, float(v))
        if isinstance(msg.get('silent_method'), str) and msg['silent_method'] in ('onended', 'not_playing', 'timeout'):
            self.timing.setdefault('client_silent_method', msg['silent_method'])

    # ---------- bên trong ----------

    def _tele(self, ev: str, *, t_ms: float | None = None, **kw) -> None:
        """T5.70: một sự kiện đo cho harness; không có telemetry thì không làm gì."""
        if not self.telemetry:
            return
        try:
            self.telemetry({'ev': ev, 'turn_id': self.turn_id, 'stream_id': self.stream_id,
                            't_ms': _now_ms() if t_ms is None else t_ms, 't_mono_ns': time.monotonic_ns(), **kw})
        except Exception as e:  # noqa: BLE001 - đo không bao giờ làm hỏng stream
            log.debug('telemetry lỗi: %s', type(e).__name__)

    def _on_cut(self, seg: str, reason: str, info: dict) -> None:
        # splitter.feed() gọi on_cut cho MỌI đoạn của một delta trước khi vòng _add chạy, nên self._pieces còn cũ (review
        # la-qa 18:38). Mỗi đoạn splitter trả ra đều vào _add đúng thứ tự, nên piece của đoạn = emitted_index của splitter
        # (feed_sentence không trộn với feed trong cùng stream).
        piece = info.get('emitted_index')
        self._tele('cut', piece=piece if isinstance(piece, int) else self._pieces, reason=reason, raw_len=len(seg), **info)

    def _add(self, sentence: str) -> None:
        piece, self._pieces = self._pieces, self._pieces + 1
        say = for_tts(sentence)
        now = _now_ms()
        if self.telemetry:
            # t_ms của đoạn có chữ đầu tiên = đúng first_sentence_ready_ms
            self._tele('segment', t_ms=now, piece=piece, seg=len(self.segs) if say else None, raw=sentence, say=say,
                       skipped_empty=not say)
        if not say:
            return
        seg = _Seg(len(self.segs), sentence, say)
        self.timing.setdefault('first_sentence_ready_ms', now)
        self.segs.append(seg)
        if seg.idx < self.cursor + self.cfg.max_inflight and self._may_synth(seg.idx):
            self._start(seg)
        self._new.set()

    def _may_synth(self, idx: int) -> bool:
        return self.promoted or idx < self.cfg.prefetch_segments

    async def promote(self) -> None:
        """Bắt đầu gửi phần đã soạn sẵn xuống trang, rồi tổng hợp tiếp. Trả về ngay, không chờ phát xong."""
        if self.promoted or self.cancelled or self._result.done():
            return
        self.promoted = True
        self.timing['promote_ms'] = _now_ms()
        self._tele('promote', t_ms=self.timing['promote_ms'])
        self._promote_loop_t = asyncio.get_running_loop().time()
        for j in range(self.cursor, min(len(self.segs), self.cursor + self.cfg.max_inflight)):
            self._start(self.segs[j])
        self._promote_ev.set()

    def _start(self, seg: _Seg) -> None:
        if seg.task is None:
            seg.task = asyncio.create_task(self._synth(seg))

    async def _run(self) -> None:
        """T5.18: lỗi bất kỳ trong vòng gửi (vd trang mất kết nối giữa chừng) phải kết thúc stream, không treo done()."""
        try:
            await self._run_inner()
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001
            log.warning('speech stream lỗi: %s turn=%s; kết thúc lượt nói', type(e).__name__, self.turn_id)
            self.cancelled = self.cancelled or 'error'
            for s in self.segs:
                if s.task:
                    s.task.cancel()
            await self._finish(completed=False)

    async def _run_inner(self) -> None:
        while True:
            while self.cursor >= len(self.segs):
                if self.ended:
                    await self._wait_acks()
                    await self._finish(completed=True)
                    return
                await self._new.wait()
                self._new.clear()
            for j in range(self.cursor, min(len(self.segs), self.cursor + self.cfg.max_inflight)):
                if self._may_synth(j):
                    self._start(self.segs[j])
            await self._promote_ev.wait()
            await self._send(self.segs[self.cursor])
            self.cursor += 1

    async def _send(self, seg: _Seg) -> None:
        step = self.rate // 10 * 2   # ~100 ms
        buf = b''
        started = False
        while (chunk := await seg.queue.get()) is not None:
            if not started:
                started = True
                seg.sent_t = asyncio.get_running_loop().time()
                await self.send_control({'type': 'tts_start', 'turn': self.turn_id, 'seg': seg.idx, 'rate': self.rate,
                                         'format': 's16le', 'text': seg.text})
                if not self.any_audio:
                    self.any_audio = True
                    self.timing['tts_first_byte_ms'] = _now_ms()   # gói TTS_OUT đầu tiên xuống trang
                    if self.on_first_audio:
                        self.on_first_audio()
            buf += chunk
            while len(buf) >= step:
                await self.send_audio(AudioOut(self.turn_id, seg.idx, self.rate, buf[:step]))
                seg.samples += step // 2
                buf = buf[step:]
        if buf:
            await self.send_audio(AudioOut(self.turn_id, seg.idx, self.rate, buf))
            seg.samples += len(buf) // 2
        if started:
            await self.send_control({'type': 'tts_end', 'turn': self.turn_id, 'seg': seg.idx, 'samples': seg.samples})

    def _play_end(self, k: int, now: float) -> float | None:
        """T4.40: giờ loop dự kiến trang phát xong câu k: câu đã phát xong lấy giờ trang báo; câu đang/sắp phát lấy
        lúc bắt đầu phát (trang báo, không thì lúc gửi tts_start, không thì ngay khi câu trước xong) + thời lượng.
        Một câu nào đó còn đang sinh thì chưa biết (None): câu k+1 chưa thể đến lượt phát, và nếu có hụt tiếng thì
        là ở câu đang sinh, mở shop cho câu sau không giúp gì. Câu đã lỗi hẳn tính thời lượng 0."""
        t: float | None = None                    # lúc câu trước phát xong
        for s in self.segs[:k + 1]:
            if s.end_t is not None:
                t = s.end_t
                continue
            if s.task is None or not s.task.done():
                return None
            began = s.play_t or s.sent_t or now   # chưa gửi xuống trang: sớm nhất là bây giờ
            start = began if t is None else max(t, began)
            t = start + s.gen_samples / self.rate
        return now if t is None else t

    async def _synth(self, seg: _Seg) -> None:
        """L-29: chạy đua so le giữa các tầng của chuỗi L-12, hoặc sang tầng sau ngay khi mọi request đang chạy đều
        đã lỗi. Request ra byte đầu trước thắng; các request còn lại bị huỷ (vẫn tính tiền).
        Mốc mở tầng i+1 (T4.40):
        - seg 0: cfg.hedge_first_s[i], tính từ lúc tầng 0 thật sự bắt đầu câu (engine có `reports_start`, vd worker
          VieNeu báo hết xếp hàng; engine khác: lúc gửi) hoặc lúc promote.
        - seg ≥1: muộn hơn trong hai mốc: mốc của seg 0 ở trên, và lúc câu trước dự kiến phát xong +
          cfg.hedge_rest_s[i] (số âm = mở sớm hơn). Tức là chỉ mở shop khi tầng 0 đã chạy câu này đủ lâu mà chưa
          có tiếng VÀ sắp tới lúc cần phát. Câu sau xếp hàng trong worker khi câu trước còn đang phát thì không mở."""
        race = _Race()
        loop = asyncio.get_running_loop()
        first = seg.idx == 0
        fd, rd = list(self.cfg.hedge_first_s), list(self.cfg.hedge_rest_s)

        def start(i: int) -> None:
            if i:
                log.info('tts hedge: thêm engine=%s turn=%s seg=%d', self.engines[i].name, self.turn_id, seg.idx)
            race.tasks[i] = asyncio.create_task(self._attempt(seg, self.engines[i], i, race))
            race.tasks[i].add_done_callback(lambda _t: race.changed.set())

        try:
            start(0)
            t0 = loop.time()
            wait_start = getattr(self.engines[0], 'reports_start', False)
            for i in range(1, len(self.engines)):
                while True:
                    race.changed.clear()
                    if race.winner is not None:
                        break
                    if race.no_remote and getattr(self.engines[i], 'sends_text_out', False):
                        break
                    if not self.promoted:   # đang soạn sẵn: chưa hedge; đồng hồ tính lại từ lúc promote
                        waiters = [asyncio.ensure_future(self._promote_ev.wait()),
                                   asyncio.ensure_future(race.changed.wait())]
                        await asyncio.wait(waiters, return_when=asyncio.FIRST_COMPLETED)
                        for w in waiters:
                            w.cancel()
                        t0 = max(t0, self._promote_loop_t or t0)
                        continue
                    if all(t.done() for t in race.tasks.values()):
                        break                                   # mọi tầng đang chạy đều lỗi: sang tầng sau ngay
                    if i - 1 >= len(fd) or (not first and i - 1 >= len(rd)):
                        await race.changed.wait()               # hết mốc: chỉ sang tầng sau khi tầng trước lỗi
                        continue
                    if wait_start and 0 not in race.started:
                        await race.changed.wait()               # còn xếp hàng trong worker: chưa tính giờ
                        continue                                # (treo thì timeout byte đầu của tầng 0 lo)
                    now = loop.time()
                    left = max(t0, race.started.get(0, t0)) + fd[i - 1] - now
                    tick = left
                    if not first:
                        end = self._play_end(seg.idx - 1, now)
                        if end is None:                         # câu trước còn đang sinh: chưa tính giờ
                            left, tick = max(left, 0.1), 0.1
                        else:
                            left = max(left, end + rd[i - 1] - now)
                            tick = min(left, 0.1)               # trang báo phát chậm/nhanh thì mốc đổi theo
                    if left <= 0:
                        break
                    try:
                        await asyncio.wait_for(race.changed.wait(), tick)
                    except asyncio.TimeoutError:
                        pass
                if race.winner is not None:
                    break
                if race.no_remote and getattr(self.engines[i], 'sends_text_out', False):
                    continue                                    # T4.93: tầng shop cùng key bị từ chối: bỏ qua
                start(i)
            await asyncio.gather(*race.tasks.values(), return_exceptions=True)
            if race.winner is None:
                if race.tasks and set(race.tasks) <= race.budget_denied:   # mọi tầng đã thử đều bị từ chối ngân sách
                    seg.error = 'budget'
                    log.warning('tts bỏ câu vì hết ngân sách: turn=%s seg=%d', self.turn_id, seg.idx)
                    await self.emit({'type': 'voice.error', 'stage': 'tts', 'code': 'budget', 'turn_id': self.turn_id,
                                     'seg': seg.idx, 'message': 'Hết ngân sách cho TTS, bỏ câu này'})
                else:
                    seg.error = seg.error or 'TTS lỗi'
                    await self.emit({'type': 'voice.error', 'stage': 'tts', 'code': 'tts_failed',
                                     'turn_id': self.turn_id, 'seg': seg.idx, 'message': seg.error})
            elif race.winner > 0:
                log.warning('tts chuyển dự phòng: %s -> %s turn=%s seg=%d', self.engines[0].name,
                            self.engines[race.winner].name, self.turn_id, seg.idx)
                await self.emit({'type': 'voice.notice', 'code': 'provider_fallback', 'turn_id': self.turn_id,
                                 'seg': seg.idx, 'engine': self.engines[race.winner].name})
        finally:
            for t in race.tasks.values():
                t.cancel()
            if race.tasks:
                await asyncio.gather(*race.tasks.values(), return_exceptions=True)
            seg.queue.put_nowait(None)

    async def _first_chunk(self, it, eng: TtsEngine, attempt: int, race: '_Race') -> bytes:
        """Chờ chunk đầu. Mốc cfg.timeout_s tính từ lúc gửi, hoặc với engine `reports_start` thì từ lúc engine báo đã
        bắt đầu câu (không tính xếp hàng, xếp hàng có trần QUEUE_MAX_S). Ném StopAsyncIteration nếu không có audio."""
        loop = asyncio.get_running_loop()
        t0 = loop.time()
        queued = getattr(eng, 'reports_start', False)
        nxt = asyncio.ensure_future(anext(it))
        try:
            while True:
                started = race.started.get(attempt) if queued else t0
                limit = (started + self.cfg.timeout_s) if started is not None else (t0 + QUEUE_MAX_S)
                left = limit - loop.time()
                if left <= 0:
                    what = 'chưa có byte đầu' if started is not None else 'vẫn xếp hàng'
                    raise TtsError(f'quá {self.cfg.timeout_s if started is not None else QUEUE_MAX_S}s {what}',
                                   kind='timeout_first_byte')
                done, _ = await asyncio.wait({nxt}, timeout=left if started is not None else min(left, 0.1))
                if nxt in done:
                    return nxt.result()
        finally:
            if not nxt.done():
                nxt.cancel()
                await asyncio.gather(nxt, return_exceptions=True)

    async def _attempt(self, seg: _Seg, eng: TtsEngine, attempt: int, race: '_Race') -> None:
        """Một request TTS trong cuộc đua của câu. Chỉ request thắng mới đẩy audio vào hàng đợi của câu."""
        req = uuid.uuid4().hex
        upper = eng.cost_vnd(seg.say, int(len(seg.say) * UPPER_MS_PER_CHAR))
        ok = await self.budget.reserve(req, upper)
        if not ok and not self.promoted:
            # L-27: bản soạn sẵn bị trần lượt từ chối -> hoãn câu tới lúc promote rồi xin lại (ngân sách ngày),
            # không bao giờ bỏ câu vì trần soạn sẵn. Thử lại vài lần phòng brain đổi gate chậm hơn promote().
            self.deferred += 1
            log.info('tts hoãn câu tới promote (trần soạn sẵn): engine=%s turn=%s seg=%d', eng.name, self.turn_id,
                     seg.idx)
            await self._promote_ev.wait()
            for delay in (0.0, 0.05, 0.2):
                if delay:
                    await asyncio.sleep(delay)
                req = uuid.uuid4().hex
                if await self.budget.reserve(req, upper):
                    ok = True
                    break
        if not ok:
            # L-47: chỉ tầng này không được chạy; cuộc đua sang tầng sau (vd Piper 0đ vẫn qua ngân sách khi đã hết
            # trần ngày). Không dừng các tầng khác, không báo lỗi cho tới khi không tầng nào phát được.
            race.budget_denied.add(attempt)
            log.warning('tts tầng bị từ chối ngân sách: engine=%s turn=%s seg=%d attempt=%d', eng.name,
                        self.turn_id, seg.idx, attempt)
            return
        meta: dict = {'on_start': lambda: race.mark_started(attempt)}
        nbytes = 0
        sent = False
        base = {'type': 'voice.cost', 'turn_id': self.turn_id, 'tts_request_id': req, 'seg': seg.idx,
                'attempt': attempt, 'engine': eng.name, 'chars': len(seg.say)}
        if getattr(eng, 'sends_text_out', False):
            # T5.23: chữ câu trả lời sắp rời máy (dịch vụ đọc của shop), kể cả khi tầng khác thắng sau đó
            base['text_sent'] = True
            await self.emit({'type': 'voice.notice', 'code': 'tts_text_sent', 'turn_id': self.turn_id,
                             'seg': seg.idx, 'attempt': attempt, 'engine': eng.name, 'tts_request_id': req,
                             'model': getattr(getattr(eng, 'cfg', None), 'model', None)})
        it = eng.synth(seg.say, meta).__aiter__()
        if seg.idx == 0:
            self.timing.setdefault('tts_request_ms', _now_ms())
        try:
            try:
                sent = True
                first = await self._first_chunk(it, eng, attempt, race)
            except StopAsyncIteration:
                first = None
            if first is None:
                raise TtsError('không có audio', kind='no_audio')
            if not race.claim(attempt):
                raise asyncio.CancelledError   # tầng khác đã thắng trong lúc chờ
            if seg.idx == 0:
                self.timing.setdefault('tts_api_first_byte_ms', _now_ms())
            nbytes += len(first)
            seg.gen_samples += len(first) // 2
            seg.queue.put_nowait(first)
            async for chunk in it:
                nbytes += len(chunk)
                seg.gen_samples += len(chunk) // 2
                seg.queue.put_nowait(chunk)
        except asyncio.CancelledError:
            await it.aclose()
            if sent:
                self._unknown(req, base, meta, nbytes, eng, seg.say)
                if race.winner is not None and race.winner != attempt:
                    log.info('tts huỷ bản thua: engine=%s turn=%s seg=%d attempt=%d', eng.name, self.turn_id,
                             seg.idx, attempt)
            else:
                self.budget.settle(req, 0.0, 'final')   # chưa gửi request: chắc chắn không tốn tiền
            raise
        except TtsError as e:
            await it.aclose()
            if not nbytes and (e.status is not None or e.kind == 'not_audio'):
                # T4.93: shop trả lỗi HTTP hoặc JSON thay vì audio (vd model không có trong nhóm của key): chưa tạo
                # audio nên không tính tiền -> 0đ final, không giữ giá đủ như khi huỷ giữa chừng.
                self.budget.settle(req, 0.0, 'final')
                await self.emit({**base, 'model': meta.get('model'), 'vnd': 0.0, 'cost_status': 'final',
                                 'audio_ms': 0, 'rejected': True, 'status': e.status})
            else:
                self._unknown(req, base, meta, nbytes, eng, seg.say)
            log.warning('tts lỗi: engine=%s model=%s turn=%s seg=%d attempt=%d kind=%s status=%s after_first_byte=%s',
                        eng.name, meta.get('model') or getattr(getattr(eng, 'cfg', None), 'model', None), self.turn_id,
                        seg.idx, attempt, getattr(e, 'kind', 'other'), getattr(e, 'status', None), bool(nbytes))
            if nbytes:
                seg.error = 'after_first_byte'
                await self.emit({'type': 'voice.error', 'stage': 'tts', 'code': 'tts_failed', 'turn_id': self.turn_id,
                                 'seg': seg.idx, 'message': 'TTS lỗi giữa câu'})
                return
            seg.error = str(e)[:200]
            if not e.retryable:
                race.no_remote = True
            return
        audio_ms = nbytes // 2 * 1000 // eng.sample_rate
        vnd = eng.cost_vnd(seg.say, audio_ms, meta.get('usage'))
        status = 'final' if meta.get('usage') or meta.get('cost_final') else 'estimated'
        self.budget.settle(req, vnd, status)
        self.cost_vnd += vnd
        await self.emit({**base, 'model': meta.get('model'), 'vnd': round(vnd, 3), 'cost_status': status,
                         'audio_ms': audio_ms})

    def _unknown(self, req: str, base: dict, meta: dict, nbytes: int, eng: TtsEngine | None = None,
                 text: str = '') -> None:
        policy = getattr(eng, 'cancel_billing', None) if eng is not None else None
        if policy == 'free':
            self.budget.settle(req, 0.0, 'final')
            ev = {**base, 'model': meta.get('model'), 'vnd': 0.0, 'cost_status': 'final',
                  'audio_ms': nbytes // 2 * 1000 // self.rate}
            try:
                asyncio.get_running_loop().create_task(self.emit(ev))
            except RuntimeError:
                pass
            return
        if policy == 'full':
            # T4.22: shop tính đủ tiền cả khi huỷ (2/3 lần đo) -> settle theo giá đủ ước tính, không giữ ở mức trần.
            vnd = eng.full_cost_vnd(text)
            self.budget.settle(req, vnd, 'estimated')
            self.cost_vnd += vnd
            ev = {**base, 'model': meta.get('model'), 'vnd': round(vnd, 3), 'cost_status': 'estimated',
                  'billing_assumed': 'full_on_cancel', 'audio_ms': nbytes // 2 * 1000 // self.rate}
            try:
                asyncio.get_running_loop().create_task(self.emit(ev))
            except RuntimeError:
                pass
            return
        self.budget.mark_unknown(req)
        self.cost_unknown += 1
        ev = {**base, 'model': meta.get('model'), 'vnd': None, 'cost_status': 'unknown',
              'audio_ms': nbytes // 2 * 1000 // self.rate}
        try:
            asyncio.get_running_loop().create_task(self.emit(ev))
        except RuntimeError:
            pass

    async def _wait_acks(self) -> None:
        """Chờ trang báo phát hết câu cuối; không có ack thì chờ thêm thời lượng audio còn lại + 2 s rồi thôi."""
        sent = [s for s in self.segs if s.samples]
        if not sent:
            return
        deadline = time.monotonic() + sum(s.samples for s in sent) / self.rate + ACK_GRACE_S
        while not all(s.client in ('end', 'stopped') for s in sent):
            left = deadline - time.monotonic()
            if left <= 0:
                return
            self._acked.clear()
            try:
                await asyncio.wait_for(self._acked.wait(), left)
            except asyncio.TimeoutError:
                return

    def _seg_status(self, s: _Seg) -> str:
        if s.client == 'end':
            return 'played'
        if s.client == 'stopped' or (s.client == 'start' and self.cancelled):
            return 'partial'
        if s.samples:
            return 'unacked'
        if s.error:
            return 'failed'
        return 'cancelled' if self.cancelled else 'pending'

    def _spoken(self) -> tuple[str, int]:
        parts, played = [], 0
        for s in self.segs:
            if s.client == 'end':
                parts.append(s.text)
                played += 1
            elif s.client == 'stopped' and s.samples and s.played_ms:
                words = s.text.split()
                n = int(len(words) * min(1.0, s.played_ms / (s.samples * 1000 / self.rate)))
                if n:
                    parts.append(' '.join(words[:n]) + '…')
                break
            elif s.client in ('start', 'stopped'):
                break
        return ' '.join(parts), played

    async def _finish(self, completed: bool) -> None:
        if self._result.done():
            return
        spoken, played = self._spoken()
        res = SpeechResult(self.turn_id, completed and not self.cancelled, spoken, len(self.segs), played,
                           round(self.cost_vnd, 3), self.cost_unknown, self.cancelled, dict(self.timing),
                           self.deferred, [s.idx for s in self.segs if s.error and not s.samples],
                           st := [self._seg_status(s) for s in self.segs],
                           [i for i, x in enumerate(st) if x != 'played'])
        self._result.set_result(res)
        await self.emit({'type': 'assistant.speech_done', **asdict(res)})


def _flatten(engine: TtsEngine) -> list[TtsEngine]:
    """FallbackTts(a, FallbackTts(b, c)) -> [a, b, c]: chuỗi dự phòng L-12, mỗi tầng một request riêng."""
    if isinstance(engine, FallbackTts):
        return _flatten(engine.primary) + _flatten(engine.fallback)
    return [engine]


def _now_ms() -> float:
    return time.time() * 1000
