"""BrainLike cho AppSession: soạn trong RAM, promote sau final, lịch sử theo ACK."""
import asyncio
from dataclasses import dataclass, field
import re
import time
import unicodedata

from .ledger import TurnBudgetGate
from .providers import ProviderError


def normalized(text):
    return ' '.join(re.sub(r'[^\w\s]|_', ' ', unicodedata.normalize('NFC', text).lower()).split())


def is_deep_thought(text):
    """L-28: hai chính tả của tiền tố; không sửa lỗi nhận dạng STT thành lệnh."""
    words = normalized(text).split()
    return len(words) >= 2 and words[0] == 'nghĩ' and words[1] in {'kĩ', 'kỹ'}


@dataclass
class SessionPolicy:
    speculative: bool = True
    settle_ms: int = 700
    max_drafts: int = 4
    speculative_cap_vnd: float = 40
    max_frame_age_ms: int = 2000
    max_history_turns: int = 4
    max_context_chars: int = 12000
    final_audio_timeout_s: float = 12


@dataclass
class Draft:
    event: dict
    profile: object
    text: str
    image: bytes | None
    gate: object
    speech: object
    speculative: bool
    task: object = None
    audio_watchdog: object = None
    promoted: bool = False
    ready: asyncio.Event = field(default_factory=asyncio.Event)
    output_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    buffered: list = field(default_factory=list)
    result: object = None
    first_text_ms: float | None = None
    error: str | None = None
    finished: bool = False
    frame_checked: bool = False
    frame_unavailable: bool = False


class BrainSession:
    def __init__(self, ctx, voice, engine, catalog, *, policy=None, trace=None):
        self.ctx, self.voice, self.engine, self.catalog = ctx, voice, engine, catalog
        self.policy = policy or SessionPolicy()
        self.trace = trace or (lambda event: None)
        self.profile = catalog.get()
        epoch = voice.set_stt_prompt(self.profile.initial_prompt)
        self.epochs = {epoch: self.profile}
        self.history = []
        self.draft = None
        self.utterance = None
        self.drafts = 0
        self.last_partial = None
        self.final_turns = set()
        self.lock = asyncio.Lock()
        self.closed = False
        self.request_ids = set()
        self.tts_ids = set()
        upstream_trace = engine.trace
        def record(event):
            if event.get('attempt_id'):
                self.request_ids.add(event['attempt_id'])
            upstream_trace(event)
            self.trace(event)
        engine.trace = record

    def welcome_info(self):
        return {'profile': {'id': self.profile.id, 'name': self.profile.name},
                'profiles': [{'id': p.id, 'name': p.name} for p in self.catalog.profiles.values()]}

    def _cost(self):
        snapshot = self.engine.budget.snapshot()
        session = sum(row['vnd'] for key, row in snapshot['requests'].items() if key in self.request_ids)
        return {'type': 'cost', 'currency': 'VND', 'session': session, 'today': snapshot['total_vnd'],
                'day_cap': snapshot['cap_vnd'], 'hour_rate': None, 'last': None,
                'unknown_vnd': snapshot['unknown_vnd'], 'includes_reservations': True}

    def resume_messages(self):
        return [{'type': 'history', 'items': [{k: v for k, v in row.items() if k != 'profile'}
                                              for row in self.history[-40:]]}, self._cost()]

    async def _send_cost(self):
        await self.ctx.send(self._cost())
        snap = self.engine.budget.snapshot()
        if snap['warn']:
            await self.ctx.send({'type': 'notice', 'level': 'error' if snap['blocked'] else 'warn',
                                 'code': 'budget_100' if snap['blocked'] else 'budget_80',
                                 'message': 'Tiền API (gồm phần chưa đối soát) đã tới ngưỡng ngân sách.'})

    def _frame(self, *, check_age=True):
        if not self.ctx.active or self.ctx.controls.get('vision') != 'on':
            return None
        frame = self.ctx.latest_frame()
        if frame is None:
            return None
        confirmed = getattr(frame, 'last_confirmed_mono', frame.received_mono)
        if check_age and (time.monotonic() - confirmed) * 1000 > self.policy.max_frame_age_ms:
            return None
        return frame.jpeg

    def _context(self, profile):
        rows = [r for r in self.history if r['profile'] == profile.id][-self.policy.max_history_turns * 2:]
        result, length = [], 0
        for row in reversed(rows):
            if length + len(row['text']) > self.policy.max_context_chars:
                break
            result.insert(0, {'role': row['role'], 'content': row['text']})
            length += len(row['text'])
        return result

    async def on_voice_event(self, ev):
        ev = ev if isinstance(ev, dict) else vars(ev)
        kind = ev.get('type')
        # Voice emit có thể gọi lại trong speech.cancel(); không giữ lock ở nhánh này.
        if kind == 'voice.cost':
            rid = ev.get('tts_request_id')
            if rid and rid not in self.tts_ids:
                self.tts_ids.add(rid); self.request_ids.add(rid)
                await self._send_cost()  # Voice đã settle/mark_unknown, không settle lần hai.
            return
        if kind not in {'user.speech_start', 'user.speech_resume', 'user.utterance_partial',
                        'user.utterance', 'user.utterance_rejected'}:
            return
        async with self.lock:
            if self.closed or not self.ctx.active:
                return
            key = (ev.get('turn'), ev.get('utt_id'))
            if kind == 'user.speech_start':
                await self._cancel('barge_in')
                if key != self.utterance:
                    self.utterance, self.drafts, self.last_partial = key, 0, None
            elif kind in {'user.speech_resume', 'user.utterance_rejected'}:
                if self.draft and self.draft.event.get('turn') == ev.get('turn'):
                    await self._cancel('superseded')
            elif kind == 'user.utterance_partial':
                await self._partial(ev, key)
            else:
                await self._final(ev, key)

    async def _partial(self, ev, key):
        if not self.policy.speculative or ev.get('turn') in self.final_turns:
            return
        # Voice đã lọc 700 ms; kiểm tra lại bằng monotonic để không gọi sớm vì adapter sai.
        end = ev.get('speech_end_mono_ns')
        if not isinstance(end, (int, float)) or (time.monotonic_ns() - end) / 1e6 < self.policy.settle_ms:
            return
        text = ev.get('text', '').strip()
        norm = normalized(text)
        if not norm:
            return
        if key != self.utterance:
            await self._cancel('superseded')
            self.utterance, self.drafts, self.last_partial = key, 0, None
        if self.drafts >= self.policy.max_drafts or norm == self.last_partial:
            return
        await self._cancel('superseded')
        self.drafts += 1
        self.last_partial = norm
        self._start(ev, speculative=True)

    async def _final(self, ev, key):
        turn = ev.get('turn')
        if turn in self.final_turns or not normalized(ev.get('text', '')):
            return
        # Chỉ nhận final có mốc chốt; tuyệt đối không coi một partial là final.
        if not isinstance(ev.get('turn_final_ms'), (int, float)):
            return
        self.final_turns.add(turn)
        if len(self.final_turns) > 1000:
            self.final_turns = {turn}
        d = self.draft
        matches = (d is not None and not d.error and not d.finished and
                   (d.event.get('turn'), d.event.get('utt_id')) == key and
                   ev.get('from_partial_revision') == d.event.get('revision') and
                   ev.get('profile_epoch') == d.event.get('profile_epoch') and
                   normalized(ev['text']) == normalized(d.text) and
                   d.frame_checked and d.image == self._frame(check_age=False))
        if not matches:
            await self._cancel('superseded')
            d = self._start(ev, speculative=False)
        d.event.update(ev)
        self.history.append({'turn': turn, 'role': 'user', 'text': ev['text'], 'profile': d.profile.id})
        self.history = self.history[-40:]
        async with d.output_lock:
            d.promoted = True
            d.gate.promote()
            if is_deep_thought(d.text):
                await self.ctx.send({'type': 'notice', 'level': 'info', 'code': 'thinking_deep',
                                     'message': 'Đang nghĩ kỹ.'})
            if d.frame_unavailable:
                await self._frame_notice(d)
            for text in d.buffered:
                await self.ctx.send({'type': 'assistant_text', 'turn': turn, 'delta': text})
            d.buffered.clear()
            await d.speech.promote()
            d.ready.set()
            # Không đụng engine deadline đang chạy; mốc chặn sau final độc lập (L-25).
            elapsed = max(0, (time.time() * 1000 - ev['turn_final_ms']) / 1000)
            d.audio_watchdog = asyncio.create_task(self._watch_audio(d, max(0, self.policy.final_audio_timeout_s - elapsed)))
        self.trace({'type': 'speculative_promoted' if d.speculative else 'final_started', 'turn': turn,
                    'revision': d.event.get('revision'), 'at_ms': time.time() * 1000})

    async def _watch_audio(self, d, remaining):
        await asyncio.sleep(remaining)
        if d.speech.timing.get('tts_first_byte_ms') is not None or d.speech.timing.get('playback_start_ms') is not None:
            return
        async with self.lock:
            if self.draft is not d or d.finished:
                return
            self.trace({'type': 'final_audio_timeout', 'turn': d.event['turn'], 'at_ms': time.time() * 1000})
            d.audio_watchdog = None
            await self._cancel('final_audio_timeout')
            await self.ctx.send({'type': 'notice', 'level': 'error', 'code': 'provider_error',
                                 'message': 'Chưa phát được câu trả lời. Bạn vui lòng thử lại.'})

    def _start(self, ev, *, speculative):
        profile = self.epochs.get(ev.get('profile_epoch'), self.profile)
        gate = TurnBudgetGate(self.engine.budget, f'{self.ctx.id}:{ev.get("turn")}:{ev.get("utt_id")}',
                              self.policy.speculative_cap_vnd, speculative=speculative)
        speech = self.voice.speak(ev['turn'], prefetch=True, budget=gate)
        d = Draft(dict(ev), profile, ev['text'].strip(), None, gate, speech, speculative)
        self.draft = d
        # Snapshot trước khi _final thêm user hiện tại vào history: không gửi trùng lời hỏi.
        context = self._context(profile)
        d.task = asyncio.create_task(self._run(d, context))
        return d

    async def _frame_notice(self, d):
        await self.ctx.send({'type': 'notice', 'level': 'info', 'code': 'frame_unavailable',
                             'message': 'Không có ảnh hiện tại.'})

    async def _refresh_frame(self, d):
        if self.ctx.active and self.ctx.controls.get('vision') == 'on':
            # L-26: từng draft xin xác nhận riêng. Huỷ _run cũng huỷ wait; không chặn voice events.
            try:
                frame = await asyncio.wait_for(self.ctx.request_frame('user_spoke',
                    timeout=self.policy.max_frame_age_ms / 1000), self.policy.max_frame_age_ms / 1000)
            except TimeoutError:
                frame = None
            d.image = self._frame() if frame is not None else None
            d.frame_unavailable = d.image is None
        d.frame_checked = True
        if d.frame_unavailable and d.promoted:
            await self._frame_notice(d)

    async def _run(self, d, context):
        async def text(delta):
            async with d.output_lock:
                if d.first_text_ms is None:
                    d.first_text_ms = time.time() * 1000
                d.speech.feed(delta)
                if d.promoted:
                    await self.ctx.send({'type': 'assistant_text', 'turn': d.event['turn'], 'delta': delta})
                else:
                    d.buffered.append(delta)
        try:
            await self._refresh_frame(d)
            prompt = ('Không có ảnh hiện tại.\n' + d.text) if d.frame_unavailable else d.text
            d.result = await self.engine.generate(prompt, on_text=text, system=d.profile.system_prompt,
                                                  image=d.image, history=context,
                                                  heavy=is_deep_thought(d.text), budget=d.gate)
            d.speech.end()
            await d.ready.wait()
            await d.speech.done()
        except asyncio.CancelledError:
            d.error = 'cancelled'
            raise
        except Exception as exc:
            d.error = str(exc) if isinstance(exc, ProviderError) else 'runtime_error'
            if d.promoted:
                await self.ctx.send({'type': 'notice', 'level': 'error', 'code': 'provider_error',
                                     'message': 'Không hoàn tất được câu trả lời; bạn có thể hỏi lại.'})
        finally:
            if d.error:
                await d.speech.cancel('error' if d.error != 'cancelled' else 'superseded')
            await self._finish(d)

    async def _finish(self, d):
        if d.finished:
            return
        d.finished = True
        if d.audio_watchdog and d.audio_watchdog is not asyncio.current_task():
            d.audio_watchdog.cancel()
        if d.promoted:
            result = await d.speech.done()
            spoken = result.spoken_text
            interrupted = not result.completed or d.error is not None
            if spoken:
                self.history.append({'turn': d.event['turn'], 'role': 'assistant', 'text': spoken,
                                     'interrupted': interrupted, 'profile': d.profile.id})
                self.history = self.history[-40:]
            timing = dict(getattr(d.speech, 'timing', {}))
            timing.update({k: d.event.get(k) for k in ('speech_end_ms', 'turn_final_ms', 'stt_done_ms')})
            timing['llm_first_text_ms'] = d.first_text_ms
            await self.ctx.send({'type': 'assistant_done', 'turn': d.event['turn'], 'text': spoken,
                                 'model': d.result.model if d.result else None, 'with_frame': d.image is not None,
                                 'interrupted': interrupted, 'timing': timing,
                                 'sentences_total': getattr(result, 'sentences_total', None),
                                 'sentences_played': getattr(result, 'sentences_played', None),
                                 'deferred': getattr(result, 'deferred', None),
                                 'failed_segs': getattr(result, 'failed_segs', None)})
        else:
            self.trace({'type': 'speculative_discarded', 'turn': d.event['turn'],
                        'revision': d.event.get('revision'), 'outcome': d.error, 'at_ms': time.time() * 1000})
        d.image = None
        d.buffered.clear()
        await self._send_cost()

    async def _cancel(self, reason):
        d, self.draft = self.draft, None
        if d is None:
            return
        if d.task and not d.task.done():
            d.task.cancel()
            await asyncio.gather(d.task, return_exceptions=True)
        await d.speech.cancel(reason)
        await self._finish(d)

    async def on_client(self, msg):
        async with self.lock:
            kind = msg.get('type')
            if kind in {'interrupt', 'session_stop', 'vision_paused', 'vision_off'} or (
                    kind == 'controls' and msg.get('vision') in {'paused', 'off'}):
                await self._cancel('user_stop')
            elif kind == 'profile_set':
                try:
                    profile = self.catalog.get(msg.get('id'))
                except ValueError:
                    await self.ctx.send({'type': 'notice', 'level': 'warn', 'code': 'bad_packet',
                                         'message': 'Hồ sơ không hợp lệ.'})
                    return
                self.profile = profile
                epoch = self.voice.set_stt_prompt(profile.initial_prompt)
                self.epochs[epoch] = profile
                await self.ctx.send({'type': 'profile', 'id': profile.id, 'name': profile.name, 'by': 'page'})
            elif kind == 'text_in' and self.ctx.active and not self.closed:
                turn = self.ctx.next_turn()
                ev = {'turn': turn, 'utt_id': f'text-{turn}', 'text': msg.get('text', '')[:self.policy.max_context_chars],
                      'turn_final_ms': time.time() * 1000, 'profile_epoch': None, 'from_partial_revision': None}
                await self.ctx.send({'type': 'user_text', 'turn': turn, 'text': ev['text']})
                await self._final(ev, (turn, ev['utt_id']))

    async def on_disconnect(self):
        async with self.lock:
            await self._cancel('disconnect')

    async def close(self):
        async with self.lock:
            self.closed = True
            await self._cancel('session_close')
        await self.engine.provider.aclose()
