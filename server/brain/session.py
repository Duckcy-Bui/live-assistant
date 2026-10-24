"""BrainLike cho AppSession: soạn trong RAM, promote sau final, lịch sử theo ACK."""
import asyncio
from dataclasses import dataclass, field, replace
from contextlib import asynccontextmanager
import re
import time
import unicodedata

from .ledger import TurnBudgetGate
from .cost_tracker import CostTracker, TrackedGate
from .commands import parse_command
from .command_runtime import CommandRuntime
from .observe import Observer
from .memory import MemoryController
from .providers import ProviderError
from .model_catalog import fallback_catalog_row
from .drain_summary import DrainSummary
from .stt_metadata import stt_metadata


def normalized(text):
    return ' '.join(re.sub(r'[^\w\s]|_', ' ', unicodedata.normalize('NFC', text).lower()).split())


def is_deep_thought(text):
    """L-28: hai chính tả của tiền tố; không sửa lỗi nhận dạng STT thành lệnh."""
    words = normalized(text).split()
    return len(words) >= 2 and words[0] == 'nghĩ' and words[1] in {'kĩ', 'kỹ'}


@dataclass
class SessionPolicy:
    memory: bool = False
    observe: bool = False
    voice_commands: bool = False
    frame_change_hint: bool = False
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
    heavy: bool = False
    local_reply: str | None = None
    wait_for_frame: bool = False
    task: object = None
    audio_watchdog: object = None
    promoted: bool = False
    ready: asyncio.Event = field(default_factory=asyncio.Event)
    output_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    buffered: list = field(default_factory=list)
    result: object = None
    first_text_ms: float | None = None
    error: str | None = None
    cancel_reason: str | None = None
    finished: bool = False
    frame_checked: bool = False
    frame_unavailable: bool = False
    vision_state: str | None = None
    frame_key: tuple | None = None
    previous_frame_key: tuple | None = None
    cost_run: object = None
    engine_policy: object = None


class BrainSession(CommandRuntime):
    def __init__(self, ctx, voice, engine, catalog, *, policy=None, trace=None, observe_policy=None, memory_store=None, memory_policy=None, models=None):
        self.ctx, self.voice, self.engine, self.catalog = ctx, voice, engine, catalog
        self.policy = replace(policy) if policy is not None else SessionPolicy()
        self._settings_turn = None
        self._pending_voice_commands = None
        self.models = models
        self._default_engine_policy = engine.policy
        self._turn_engine_policy = engine.policy
        self._pending_model_policy = None
        self._selected_model_policy = None
        self.trace = trace or (lambda event: None)
        self.profile = catalog.get()
        epoch = voice.set_stt_prompt(self.profile.initial_prompt)
        self.epochs = {epoch: self.profile}
        self.history = []
        self.draft = None
        self.utterance = None
        self.drafts = 0
        self.last_partial = None
        self._last_question_frame = None
        self.final_turns = set()
        self.lock = asyncio.Lock()
        self._lock_owner = None
        self.next_heavy = False
        self.playback_at_start = None
        self.control_task = None
        self.closed = False
        self.request_ids = set()
        self.tts_ids = set()
        self.drain_notice_at = None
        self.fallback_notice_at = None
        self.drain_summary = DrainSummary(engine, getattr(ctx, 'id', None))
        self.costs = CostTracker(engine.budget, self.request_ids, engine.credit_to_vnd,
                                 provider_metadata=getattr(engine, 'fallback_circuit', None) is not None)
        upstream_trace = engine.trace
        def record(event):
            self.drain_summary.record(event)
            if event.get('attempt_id'):
                self.request_ids.add(event['attempt_id'])
            self.costs.trace(event)
            upstream_trace(event)
            self.trace(event)
            if event.get('type') == 'attempt_end' and event.get('discard_reason'):
                info = self.costs.requests.get(event.get('attempt_id'))
                update = asyncio.create_task(self._send_cost(info['run'].turn if info else None))
                update.add_done_callback(lambda t: None if t.cancelled() else t.exception())
            now = self.engine.budget.clock.mono()
            circuit = getattr(self.engine, 'fallback_circuit', None)
            info = self.costs.requests.get(event.get('attempt_id'))
            notice_turn = info['run'].turn if info is not None else None
            if event.get('type') == 'provider_fallback' and circuit is not None and type(notice_turn) is int and (
                    self.fallback_notice_at is None or now - self.fallback_notice_at >= circuit.policy.notice_interval_s):
                self.fallback_notice_at = now
                task = asyncio.create_task(self.ctx.send({'type': 'notice', 'level': 'warn',
                    'code': 'llm_provider_fallback', 'turn': notice_turn, 'provider': event['provider'],
                    'message': 'Nguồn trả lời chính đang lỗi. Đang thử nguồn dự phòng; tiền vẫn tính trong trần ngày chung.'}))
                task.add_done_callback(lambda t: None if t.cancelled() else t.exception())
            if event.get('type') == 'drain_warning' and (self.drain_notice_at is None or
                    now - self.drain_notice_at >= self.engine.policy.drain_notice_interval_s):
                self.drain_notice_at = now
                task = asyncio.create_task(self.ctx.send({'type': 'notice', 'level': 'warn',
                    'code': 'llm_drain_incomplete',
                    'message': 'Chi phí chưa được xác nhận đủ. Đang tạm tính cả khoản dự phòng; cần đối soát với shop.'}))
                task.add_done_callback(lambda t: None if t.cancelled() else t.exception())
        engine.trace = record
        self.observer = Observer(self, observe_policy)
        self.memory = MemoryController(self, memory_store, memory_policy)

    @asynccontextmanager
    async def _serial(self):
        # AppContext đổi controls/stop gọi lại on_client cùng task.
        task = asyncio.current_task()
        if self._lock_owner is task:
            yield
            return
        async with self.lock:
            self._lock_owner = task
            try:
                yield
            finally:
                self._lock_owner = None

    def apply_settings(self, changes=None, **kwargs):
        """Cổng T5.24: cờ có hiệu lực từ lượt mới, không đổi draft đang xử lý."""
        changes = kwargs if changes is None else changes
        if not isinstance(changes, dict): return set()
        applied = set()
        if type(changes.get('voice_commands')) is bool:
            self._pending_voice_commands = changes['voice_commands']
            applied.add('voice_commands')
        if 'light_model' in changes and self.models is not None:
            selected = changes['light_model']
            model = self._default_engine_policy.light_model if selected is None else selected
            if isinstance(model, str) and self.models.available(model):
                self._pending_model_policy = (self._default_engine_policy if selected is None else
                    replace(self._default_engine_policy, light_model=model, light_hedge_model=model))
                applied.add('light_model')
        return applied

    def model_catalog(self):
        rows = self.models.rows() if self.models is not None else []
        target = getattr(self.engine, 'fallback_target', None)
        if target is not None and self.engine.fallback_circuit is not None and not any(r['id'] == target.model for r in rows):
            rows.append(fallback_catalog_row(target, self.engine.policy.max_output_tokens))
        return rows

    def _begin_settings_turn(self, key):
        if key == self._settings_turn: return
        self._settings_turn = key
        if self._pending_model_policy is not None:
            self._selected_model_policy = self._pending_model_policy
            self._pending_model_policy = None
        self._turn_engine_policy = self._selected_model_policy or self.engine.policy
        if self._pending_voice_commands is not None:
            self.policy.voice_commands = self._pending_voice_commands
            self._pending_voice_commands = None
            if not self.policy.voice_commands: self.next_heavy = False

    def welcome_info(self):
        return {'memory': self.memory.info(), 'observe': self.observer.config(), 'profile': {'id': self.profile.id, 'name': self.profile.name},
                'profiles': [{'id': p.id, 'name': p.name} for p in self.catalog.profiles.values()]}

    def _cost(self, turn=None, *, include_rows=False):
        return self.costs.snapshot(turn=turn, include_rows=include_rows)

    def resume_messages(self):
        return [{'type': 'history', 'items': [{k: v for k, v in row.items() if k not in {'profile', 'kind'}}
                                              for row in self.history[-40:]]},
                {'type':'memory_state', **self.memory.info()}, self._cost(include_rows=True)]

    async def _send_cost(self, turn=None):
        await self.ctx.send(self._cost(turn))
        snap = self.engine.budget.snapshot()
        if snap['warn']:
            await self.ctx.send({'type': 'notice', 'level': 'error' if snap['blocked'] else 'warn',
                                 'code': 'budget_100' if snap['blocked'] else 'budget_80',
                                 'message': ('Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời.' if snap['blocked']
                                             else 'Đã tới mức cảnh báo chi phí. Phiên vẫn bật.')})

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
        rows = [r for r in self.history if r['profile'] == profile.id and r.get('kind') not in {'control','memory'}][-self.policy.max_history_turns * 2:]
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
        if kind == 'voice.notice' and ev.get('code') == 'tts_text_sent':
            turn = self.costs.text_sent(ev)
            if turn is not None: await self._send_cost(turn)
            return
        if kind == 'voice.cost':
            rid = ev.get('tts_request_id')
            if rid and rid not in self.tts_ids:
                self.tts_ids.add(rid); self.request_ids.add(rid)
                turn = self.costs.voice(ev)
                await self._send_cost(turn)  # Voice đã settle; cập nhật cả lượt cũ khi event đến muộn.
            return
        if kind in {'user.speech_start', 'user.speech_resume'}:
            await self.memory.cancel('barge_in')
        await self.observer.voice_event(ev)
        if kind not in {'user.speech_start', 'user.speech_resume', 'user.utterance_partial',
                        'user.utterance', 'user.utterance_rejected'}:
            await self.observer.tick()
            return
        async with self._serial():
            if self.closed or not self.ctx.active or self.ctx.controls.get('listen') in {'paused', 'off'}:
                return
            key = (ev.get('turn'), ev.get('utt_id'))
            if kind == 'user.speech_start':
                self._begin_settings_turn(key)
                self.playback_at_start = (key, ev.get('was_speaking', False))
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
            await self.observer.tick()

    async def _partial(self, ev, key):
        self._begin_settings_turn(key)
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
        command = parse_command(text) if self.policy.voice_commands else None
        if command and command.action != 'deep_content':
            await self._cancel('superseded')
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
        ev = dict(ev)
        turn = ev.get('turn')
        if turn in self.final_turns or not normalized(ev.get('text', '')):
            return
        # Chỉ nhận final có mốc chốt; tuyệt đối không coi một partial là final.
        if not isinstance(ev.get('turn_final_ms'), (int, float)):
            return
        self._begin_settings_turn(key)
        self.final_turns.add(turn)
        if len(self.final_turns) > 1000:
            self.final_turns = {turn}
        command = parse_command(ev['text']) if self.policy.voice_commands else None
        if command:
            try:
                if await self._command(ev, command):
                    return
            except Exception:
                # Không rơi sang LLM để đoán hoặc xác nhận một control bị lỗi.
                await self._cancel('control_error')
                await self._control_text(ev, 'Chưa thực hiện được lệnh. Hãy kiểm tra trạng thái và dùng nút điều khiển.')
                return
        heavy = ev.get('_heavy', self._heavy(ev['text']))
        self.next_heavy = False
        d = self.draft
        matches = (d is not None and not d.error and not d.finished and d.heavy == heavy and
                   (d.event.get('turn'), d.event.get('utt_id')) == key and
                   ev.get('from_partial_revision') == d.event.get('revision') and
                   ev.get('profile_epoch') == d.event.get('profile_epoch') and
                   normalized(ev['text']) == normalized(d.text) and
                   d.frame_checked and d.vision_state == self.ctx.controls.get('vision') and
                   d.image == self._frame(check_age=False) and
                   (not self.policy.frame_change_hint or
                    d.frame_key == self._frame_key(self.ctx.latest_frame(), d.profile)))
        if not matches:
            await self._cancel('superseded')
            d = self._start(ev, speculative=False, heavy=heavy)
        d.event.update(ev)
        self.history.append({'turn': turn, 'role': 'user', 'text': ev['text'], 'profile': d.profile.id})
        self.history = self.history[-40:]
        self.memory.capture(self.history[-1], at_ms=ev['turn_final_ms'])
        await self._promote(d, ev)

    async def _promote(self, d, ev):
        turn = ev['turn']
        async with d.output_lock:
            d.promoted = True
            self.costs.promote(d.cost_run)
            if d.local_reply is None:
                self._last_question_frame = d.frame_key
            d.gate.promote()
            if d.heavy:
                await self.ctx.send({'type': 'notice', 'level': 'info', 'code': 'thinking_deep',
                                     'message': ('Đang xử lý bằng model nhanh (Haiku). Sonnet đang tạm ngừng.'
                                                 if self.engine.policy.heavy_model.startswith('claude-haiku-')
                                                 else 'Đang nghĩ kỹ…')})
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
        await self.engine.timers.sleep(remaining)
        if d.speech.timing.get('tts_first_byte_ms') is not None or d.speech.timing.get('playback_start_ms') is not None:
            return
        async with self._serial():
            if self.draft is not d or d.finished:
                return
            self.trace({'type': 'final_audio_timeout', 'turn': d.event['turn'], 'at_ms': time.time() * 1000})
            d.audio_watchdog = None
            await self._cancel('final_audio_timeout')
            await self.ctx.send({'type': 'notice', 'level': 'error', 'code': 'provider_error',
                                 'message': 'Chưa phát được câu trả lời. Bạn vui lòng thử lại.'})

    def _heavy(self, text):
        if not self.policy.voice_commands:
            return is_deep_thought(text)
        command = parse_command(text)
        return self.next_heavy or bool(command and command.action == 'deep_content')

    def _start(self, ev, *, speculative, heavy=None, local_reply=None, wait_for_frame=False):
        profile = self.epochs.get(ev.get('profile_epoch'), self.profile)
        gate = TurnBudgetGate(self.engine.budget, f'{self.ctx.id}:{ev.get("turn")}:{ev.get("utt_id")}',
                              self.policy.speculative_cap_vnd, speculative=speculative)
        cost_run = self.costs.run(ev['turn'], ev.get('revision'))
        speech = self.voice.speak(ev['turn'], prefetch=True,
                                  budget=TrackedGate(gate, self.costs, cost_run, 'tts'))
        gate = TrackedGate(gate, self.costs, cost_run, 'llm')
        d = Draft(dict(ev), profile, ev['text'].strip(), None, gate, speech, speculative,
                  heavy=self._heavy(ev['text']) if heavy is None else heavy,
                  local_reply=local_reply, wait_for_frame=wait_for_frame, cost_run=cost_run,
                  previous_frame_key=self._last_question_frame, engine_policy=self._turn_engine_policy)
        self.draft = d
        # Snapshot trước khi _final thêm user hiện tại vào history: không gửi trùng lời hỏi.
        context = self._context(profile)
        d.task = asyncio.create_task(self._run(d, context))
        return d

    async def _frame_notice(self, d):
        await self.ctx.send({'type': 'notice', 'level': 'info', 'code': 'frame_unavailable',
                             'message': 'Chưa có hình mới. Trợ lý chưa thể xác nhận nội dung hiện tại.'})

    @staticmethod
    def _frame_key(frame, profile):
        epoch, seq = getattr(frame, 'epoch', None), getattr(frame, 'seq', None)
        if type(epoch) is not int or type(seq) is not int or epoch < 0 or seq < 0:
            return None
        return profile.id, epoch, seq

    def _frame_hint(self, d):
        previous, current = d.previous_frame_key, d.frame_key
        if (not self.policy.frame_change_hint or d.image is None or
                previous is None or current is None or previous[0] != current[0]):
            return ''
        return 'Ảnh giống lượt trước' if current == previous else 'Ảnh hiện tại khác ảnh lượt trước'

    @staticmethod
    def _frame_status(d):
        if not d.frame_unavailable:
            return ''
        state = {'paused': 'Nhìn đang tạm dừng. ', 'off': 'Nhìn đang tắt. '}.get(d.vision_state, '')
        return state + 'Không có ảnh hiện tại.'

    async def _refresh_frame(self, d):
        # Fail closed cả khi paused/off: ảnh và xác nhận của lượt trước không phải nguồn hiện tại.
        d.image, d.frame_key = None, None
        d.frame_unavailable = True
        if self.ctx.active and self.ctx.controls.get('vision') == 'on':
            # L-26: từng draft xin xác nhận riêng. Huỷ _run cũng huỷ wait; không chặn voice events.
            try:
                frame = await asyncio.wait_for(self.ctx.request_frame('user_spoke',
                    timeout=self.policy.max_frame_age_ms / 1000), self.policy.max_frame_age_ms / 1000)
            except TimeoutError:
                frame = None
            d.image = self._frame() if frame is not None else None
            if d.image is not None:
                d.frame_key = self._frame_key(self.ctx.latest_frame(), d.profile)
            if d.image is not None and d.local_reply is None:
                self.observer.mark_question_frame(frame, d.profile)
            d.frame_unavailable = d.image is None
        d.vision_state = self.ctx.controls.get('vision')
        d.frame_checked = True
        if d.promoted and d.local_reply is None:
            self._last_question_frame = d.frame_key
        if d.frame_unavailable and d.promoted and d.local_reply is None:
            await self._frame_notice(d)

    async def _run(self, d, context):
        async def text(delta):
            async with d.output_lock:
                if d.first_text_ms is None and d.local_reply is None:
                    d.first_text_ms = time.time() * 1000
                d.speech.feed(delta)
                if d.promoted:
                    await self.ctx.send({'type': 'assistant_text', 'turn': d.event['turn'], 'delta': delta})
                else:
                    d.buffered.append(delta)
        try:
            if d.local_reply is not None:
                reply = d.local_reply
                if d.wait_for_frame:
                    await self._refresh_frame(d)
                    reply = ('Đã tiếp tục nhìn cửa sổ đang chia sẻ.' if d.image is not None
                             else 'Đang chờ hình mới.')
                    d.image = None  # Không gửi ảnh cho LLM trong lệnh điều khiển.
                await text(reply)
            else:
                await self._refresh_frame(d)
                status = self._frame_status(d)
                prompt = status + '\n' + d.text if status else d.text
                system = d.profile.system_prompt
                if d.frame_unavailable:
                    system += ('\n\n' + status + ' Mô tả màn hình trong lịch sử chỉ thuộc lượt trước, '
                               'không xác nhận màn hình hiện tại. Nếu câu hỏi cần nhìn màn hình, '
                               'hãy nói rõ chưa thể xác nhận và đề nghị người dùng tiếp tục nhìn '
                               'hoặc mô tả nội dung; không suy đoán từ màn hình cũ.')
                hint = self._frame_hint(d)
                if hint:
                    prompt = hint + '\n' + prompt
                d.result = await self.engine.generate(prompt, on_text=text, system=system,
                                                      image=d.image, history=context,
                                                      heavy=d.heavy, budget=d.gate, policy=d.engine_policy)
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
                                     'message': ('Thiếu khóa truy cập cho model đã chọn. Vui lòng kiểm tra tệp khóa hoặc chọn model khác.'
                                                 if d.error in {'key_unavailable', 'invalid_key', 'invalid_key_path'} else
                                                 'Không hoàn tất được câu trả lời; bạn có thể hỏi lại.')})
        finally:
            if d.error:
                await d.speech.cancel(d.cancel_reason or ('error' if d.error != 'cancelled' else 'superseded'))
            await self._finish(d)

    async def _finish(self, d):
        if d.finished:
            return
        d.finished = True
        self.costs.finish(d.cost_run, promoted=d.promoted)
        if d.audio_watchdog and d.audio_watchdog is not asyncio.current_task():
            d.audio_watchdog.cancel()
        if d.promoted:
            result = await d.speech.done()
            spoken = result.spoken_text
            self.memory.capture({'turn': d.event['turn'], 'role':'assistant', 'text':spoken,
                'profile':d.profile.id, 'kind':'control' if d.local_reply is not None else 'content',
                'interrupted':not result.completed,
                'missing_ack_count':sum(s=='unacked' for s in getattr(result,'seg_status',[]) or [])})
            interrupted = not result.completed or d.error is not None
            if spoken:
                self.observer.assistant_last = self.observer.clock.mono()
                self.history.append({'turn': d.event['turn'], 'role': 'assistant', 'text': spoken,
                                     'interrupted': interrupted, 'profile': d.profile.id,
                                     'kind': 'control' if d.local_reply is not None else 'content'})
                self.history = self.history[-40:]
            timing = dict(getattr(d.speech, 'timing', {}))
            timing.update({k: d.event.get(k) for k in ('speech_end_ms', 'turn_final_ms', 'stt_done_ms')})
            timing['llm_first_text_ms'] = d.first_text_ms
            timing.update(stt_metadata(d.event))
            await self.ctx.send({'type': 'assistant_done', 'turn': d.event['turn'], 'text': spoken,
                                 'model': d.result.model if d.result else None, 'with_frame': d.image is not None,
                                 'interrupted': interrupted, 'timing': timing,
                                 **self.costs.assistant_metadata(d.cost_run),
                                 'sentences_total': getattr(result, 'sentences_total', None),
                                 'sentences_played': getattr(result, 'sentences_played', None),
                                 'deferred': getattr(result, 'deferred', None),
                                 'failed_segs': getattr(result, 'failed_segs', None),
                                 'seg_status': getattr(result, 'seg_status', None),
                                 'unplayed_segs': getattr(result, 'unplayed_segs', None),
                                 'reason': getattr(result, 'reason', None)})
        else:
            self.trace({'type': 'speculative_discarded', 'turn': d.event['turn'],
                        'revision': d.event.get('revision'), 'outcome': d.error, 'at_ms': time.time() * 1000})
        d.image = None
        d.buffered.clear()
        await self._send_cost(d.event['turn'])
        await self.observer.tick()

    async def _cancel(self, reason):
        await self.memory.cancel(reason)
        control, self.control_task = self.control_task, None
        if control and not control.done():
            control.cancel()
            await asyncio.gather(control, return_exceptions=True)
        d, self.draft = self.draft, None
        if d is None:
            return
        d.cancel_reason = reason
        if d.task and not d.task.done():
            d.task.cancel()
            await asyncio.gather(d.task, return_exceptions=True)
        await d.speech.cancel(reason)
        await self._finish(d)

    async def on_client(self, msg):
        async with self._serial():
            kind = msg.get('type')
            if kind == 'memory_request':
                await self.memory.on_client(msg)
                return
            if kind in {'observe_set', 'observe_candidate', 'observe_invalidate'}:
                await self.observer.on_client(msg)
                return
            if kind in {'text_in', 'interrupt'}:
                self.observer.user_last = self.observer.clock.mono()
                await self.observer.cancel('user_request')
            if kind == 'controls':
                await self.observer.reset('controls')
            if kind == 'session_stop':
                self._last_question_frame = None
                await self.observer.reset('session_stop', disable=True)
                self.next_heavy = False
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
                await self._change_profile(profile.id, by=msg.get('by', 'page'))
            elif kind == 'text_in' and self.ctx.active and not self.closed:
                turn = self.ctx.next_turn()
                ev = {'turn': turn, 'utt_id': f'text-{turn}', 'text': msg.get('text', '')[:self.policy.max_context_chars],
                      'turn_final_ms': time.time() * 1000, 'profile_epoch': None, 'from_partial_revision': None}
                await self.ctx.send({'type': 'user_text', 'turn': turn, 'text': ev['text']})
                await self._final(ev, (turn, ev['utt_id']))
            if kind == 'session_stop':
                self._summarize_drain('session_stop')

    def _summarize_drain(self, reason):
        ids = {rid for rid, row in self.costs.requests.items() if row['kind'] == 'llm'}
        return self.drain_summary.finish(ids, reason)

    async def on_disconnect(self):
        async with self._serial():
            self._last_question_frame = None
            self.next_heavy = False
            await self.observer.reset('disconnect', disable=True)
            await self._cancel('disconnect')

    async def close(self):
        async with self._serial():
            self.closed = True
            await self.observer.reset('close', disable=True)
            self.next_heavy = False
            await self._cancel('session_close')
        await self.memory.close()
        await self.engine.aclose()
        self._summarize_drain('session_close')
