"""L-36: bỏ output, đọc nốt HTTP ở nền để lấy usage; chỉ đóng drain khi chạm trần."""
import asyncio
from collections import OrderedDict
from dataclasses import dataclass, field, asdict, replace
from decimal import Decimal
import time
from uuid import uuid4

from .costs import estimate
from .transport_trace import safe_phase
from .providers import ProviderError, termination_reason
from .usage_estimation import request_input_bound, interrupted_usage


@dataclass(frozen=True)
class Policy:
    light_model: str = 'claude-haiku-4-5-20251001'
    heavy_model: str = 'claude-haiku-4-5-20251001'
    light_hedge_model: str = 'claude-haiku-4-5-20251001'
    heavy_hedge_model: str = 'claude-haiku-4-5-20251001'
    light_hedge_after_s: float = 3.9
    heavy_hedge_after_s: float = 5
    attempt_first_text_timeout_s: float = 8
    total_turn_timeout_s: float = 12
    total_after_text_timeout_s: float = 30
    close_timeout_s: float = .5
    header_timeout_s: float = 8
    collect_late_headers: bool = False
    header_collect_timeout_s: float = 30
    header_collect_max_reserved_vnd: float = 40
    stream_idle_timeout_s: float = 30
    drain_timeout_s: float = 90
    max_draining: int = 4
    drain_notice_interval_s: float = 60
    hedge_enabled: bool = True
    max_output_tokens: int = 160


@dataclass
class Generation:
    text: str = ''
    model: str | None = None
    first_text_ms: float | None = None
    attempts: list = field(default_factory=list)
    hedged: bool = False


class Timers:
    sleep = staticmethod(asyncio.sleep)
    timeout = staticmethod(asyncio.timeout)

    @staticmethod
    def monotonic():
        # Absolute deadline phải cùng đồng hồ với asyncio.timeout.reschedule.
        return asyncio.get_running_loop().time()


class BrainEngine:
    def __init__(self, provider, budget, rates, policy=None, *, trace=None, credit_to_vnd=3250, reserve_estimator=None, timers=None,
                 fallback_target=None, fallback_circuit=None):
        self.provider, self.budget, self.rates = provider, budget, rates
        self.policy = policy or Policy()
        self.trace = trace or (lambda event: None)
        self.credit_to_vnd = credit_to_vnd
        self.reserve_estimator = reserve_estimator
        self.timers = timers or Timers()
        self.fallback_target, self.fallback_circuit = fallback_target, fallback_circuit
        if (fallback_target is None) != (fallback_circuit is None):
            raise ValueError('Fallback cần cả target và circuit')
        if fallback_circuit is not None and not fallback_circuit.policy.enabled:
            raise ValueError('Cờ fallback chưa bật')
        self.busy = self.poisoned = self.closing = False
        self.pending = set()
        self.draining = OrderedDict()
        self._close_task = None
        self._drain_lock = asyncio.Lock()

    async def _abort(self, attempt, reason, policy):
        if attempt['task'].done(): return
        attempt['force_unknown'] = reason
        attempt['task'].cancel()
        self.trace({'type': 'drain_warning', 'level': 'WARNING', 'model': attempt['row']['model'],
                    'attempt_id': attempt['row']['attempt_id'], 'request_id': attempt['row']['attempt_id'],
                    'reason': reason, 'outcome': reason, 'at_ms': time.time()*1000})

        try:
            await asyncio.wait_for(asyncio.shield(attempt['task']), policy.close_timeout_s * 2)
        except TimeoutError:
            self.poisoned = True  # Không mở HTTP mới khi cổng cũ không chịu đóng.

    async def _detach(self, attempt, reason, policy):
        if attempt['task'].done() or not attempt['deliver']: return
        attempt['deliver'] = False
        attempt['row']['discard_reason'] = reason
        if 'sent_mono' not in attempt:
            # Admission/chờ promote chưa có HTTP: không vào drain và không được
            # thức dậy gửi request muộn sau khi bản soạn đã bị bỏ.
            attempt['task'].cancel()
            return
        rid = attempt['row']['attempt_id']
        async with self._drain_lock:
            while len(self.draining) >= policy.max_draining:
                _, oldest = self.draining.popitem(last=False)
                await self._abort(oldest, 'pool_full', policy)
            if not attempt['task'].done(): self.draining[rid] = attempt
        if attempt['task'].done(): return
        async def expire():
            await self.timers.sleep(policy.drain_timeout_s)
            await self._abort(attempt, 'drain_90s', policy)
        attempt['drain_timer'] = asyncio.create_task(expire())

    async def wait_drained(self):
        """Dùng khi shutdown/test cần chờ settle; không truyền cancellation vào HTTP."""
        while self.pending:
            await asyncio.shield(asyncio.gather(*tuple(self.pending), return_exceptions=True))
            # gather các task đã xong có thể trả ngay, callback settled còn đang
            # chờ event loop. Nhường một bước để không quay kín trên pending cũ.
            await asyncio.sleep(0)

    async def aclose(self):
        self.closing = True
        async def finish():
            await self.wait_drained()
            await self.provider.aclose()
            if self.fallback_target is not None:
                await self.fallback_target.provider.aclose()
        if self._close_task is None:
            self._close_task = asyncio.create_task(finish())
        if not self.pending:
            await asyncio.shield(self._close_task)
        # Phiên đóng không chặn UI; task giữ provider sống tới khi mọi drain settle.

    async def generate(self, prompt, *, on_text, system='', image=None, history=(), heavy=False, budget=None, policy=None):
        if self.busy or self.poisoned or self.closing:
            raise ProviderError('engine_not_ready')
        self.busy = True
        gate = budget or self.budget
        policy = policy or self.policy
        fallback = self.fallback_target
        circuit = self.fallback_circuit
        if fallback is not None:
            policy = replace(policy, hedge_enabled=False)  # Hai attempt tuần tự, không hedge nguồn.
        ticket = circuit.acquire() if circuit is not None else None
        ticket_finished = False
        result = Generation()
        queue = asyncio.Queue()
        attempts = {}
        winner = None
        primary_model = policy.heavy_model if heavy else policy.light_model
        hedge_model = policy.heavy_hedge_model if heavy else policy.light_hedge_model
        hedge_delay = policy.heavy_hedge_after_s if heavy else policy.light_hedge_after_s
        started = self.timers.monotonic()

        async def pump(attempt):
            row = attempt['row']; model = row['model']; label = row['source']; rid = row['attempt_id']
            reserved = complete = False
            generator = None
            output_bytes = bytes_at_usage = 0
            usage_source = None
            input_bound = None
            error = None
            timer = None
            async def first_expired():
                await self.timers.sleep(policy.attempt_first_text_timeout_s)
                if attempt['deliver']:
                    if (fallback is not None and row['header_ms'] is None and
                            not attempt.get('collect_header') and
                            getattr(attempt['provider'], 'stream_with_deadlines', None) is not None):
                        # Provider sở hữu timeout trước header (đã chặn <= deadline chữ đầu).
                        # Hai timer cùng mốc 8 s: đợi nó đóng request và báo header_timeout,
                        # không đổi lỗi thành first_text_timeout rồi bỏ mất đường fallback.
                        return
                    queue.put_nowait(('error', label, 'first_text_timeout'))
                    await self._detach(attempt, 'first_text_timeout', policy)
            try:
                if fallback is None:
                    # Cờ tắt: giữ lookup cũ, KeyError được đổi thành missing_rate
                    # trước estimator/reservation/HTTP, không dùng bảng rỗng.
                    rate, exchange = self.rates[model], self.credit_to_vnd
                else:
                    rate = dict(attempt['rate']) if 'rate' in attempt else dict(self.rates[model])
                    exchange = attempt['exchange']
                    attempt['rate'] = rate
                upper = (self.reserve_estimator(rate, prompt, system, image, history, policy.max_output_tokens,
                                                exchange) if self.reserve_estimator else rate['reserve_vnd'])
                try:
                    input_bound = request_input_bound(prompt, system, image, history)
                except ProviderError:
                    input_bound = request_input_bound(prompt, system, None, history) + (1600 if image else 0)
                reserve_hedge = getattr(gate, 'reserve_hedge', None) if label == 'hedge' else None
                if fallback is not None:
                    self.budget.tag_provider(rid, row['provider'], model)
                if reserve_hedge is not None:
                    def deferred(): row['state'] = 'waiting_promote'
                    reserved = await reserve_hedge(rid, upper, on_deferred=deferred)
                else:
                    reserved = await gate.reserve(rid, upper)
                if not reserved: raise ProviderError('budget_denied')
                if not attempt['deliver']:
                    row['state'] = 'cancelled_before_send'
                    return
                provider = attempt['provider']
                stream = getattr(provider, 'stream_with_deadlines', None)
                header_limit = (min(policy.header_timeout_s, policy.attempt_first_text_timeout_s)
                                if fallback is not None else policy.header_timeout_s)
                options = ({'header_timeout_s': header_limit,
                            'read_idle_timeout_s': policy.stream_idle_timeout_s} if stream is not None else {})
                # T5.85: chỉ kéo dài thu hồi số tiền, không kéo dài giao chữ.
                # Provider không có capability thì giữ đường cũ. Mỗi request
                # eligible giữ <=40đ; tối đa4 drain => <=160đ no-header nền.
                attempt['collect_header'] = bool(policy.collect_late_headers and fallback is None and stream is not None
                    and getattr(provider, 'supports_header_collection', False)
                    and Decimal(str(upper)) <= Decimal(str(policy.header_collect_max_reserved_vnd)))
                if attempt['collect_header']:
                    options['header_collect_timeout_s'] = policy.header_collect_timeout_s
                row['collect_header'] = attempt['collect_header']
                row['effective_header_timeout_s'] = (policy.header_collect_timeout_s if attempt['collect_header']
                                                     else header_limit if stream is not None else None)
                row['state'] = 'running'
                # Mốc gửi của từng attempt, sau reserve; hedge có mốc riêng.
                attempt['sent_mono'] = self.timers.monotonic()
                row['mono'] = attempt['sent_mono']
                row['started_ms'] = time.time()*1000
                self.trace({'type': 'attempt_start', 'model': model, 'attempt_id': rid,
                            'source': label, 'provider': row['provider'],
                            'provider_pricing_version': row['provider_pricing_version'], 'at_ms': row['started_ms'],
                            'collect_header': row['collect_header'],
                            'effective_header_timeout_s': row['effective_header_timeout_s']})
                if row['provider'] != 'shopaikey':
                    self.trace({'type': 'provider_fallback', 'attempt_id': rid,
                                'provider': row['provider'], 'model': model,
                                'reason': attempt['route_reason'], 'at_ms': row['started_ms']})
                if getattr(provider, 'supports_transport_trace', False):
                    def transport_trace(event):
                        safe = safe_phase(event)
                        if safe is not None:
                            self.trace({'type': 'attempt_transport_phase', 'attempt_id': rid,
                                'model': model, 'source': label, 'provider': row['provider'],
                                'provider_pricing_version': row['provider_pricing_version'],
                                'at_ms': time.time()*1000, **safe})
                    options['transport_trace'] = transport_trace
                timer = asyncio.create_task(first_expired())
                generator = (stream or provider.stream)(model, prompt, system=system, image=image,
                    history=history, max_tokens=policy.max_output_tokens, **options)
                async for event in generator:
                    if event.kind == 'headers':
                        if row['header_ms'] is None: row['header_ms'] = event.elapsed_s * 1000
                        if ((fallback is not None or attempt.get('collect_header')) and attempt['deliver'] and
                                self.timers.monotonic() - attempt['sent_mono'] >= policy.attempt_first_text_timeout_s):
                            # Header thắng đúng cuộc đua timer: vẫn không gia hạn chữ đầu.
                            queue.put_nowait(('error', label, 'first_text_timeout'))
                            await self._detach(attempt, 'first_text_timeout', policy)
                    elif event.kind == 'text' and event.text:
                        output_bytes += len(event.text.encode('utf-8'))
                        timer.cancel()
                        if row['ttft_ms'] is None:
                            row['ttft_ms'] = (self.timers.monotonic()-row['mono'])*1000
                        if attempt['deliver']: queue.put_nowait(('text', label, event.text))
                    elif event.kind == 'usage':
                        row['usage'] = event.usage
                        usage_source = event.usage_source
                        bytes_at_usage = output_bytes
                    elif event.kind == 'finish':
                        # A provider reason is not physical EOF: keep draining usage.
                        if event.stop_reason is not None: row['stop_reason'] = termination_reason(event.stop_reason, 'anthropic')
                        if event.finish_reason is not None: row['finish_reason'] = termination_reason(event.finish_reason, 'openai')
                    elif event.kind == 'done': complete = True
                if not complete: raise ProviderError('truncated_stream')
                row['state'] = 'complete'
            except asyncio.CancelledError:
                row['state'] = (attempt.get('force_unknown') or
                                ('process_cancelled' if 'sent_mono' in attempt else 'cancelled_before_send'))
                error = row['state']
                # HTTP đã gửi chỉ bị cancel từ trần drain/thoát tiến trình.
            except (ProviderError, KeyError) as exc:
                error = str(exc) if isinstance(exc, ProviderError) else 'missing_rate'
                row['state'] = error
                if error == 'stream_idle_timeout':
                    self.trace({'type': 'drain_warning', 'level': 'WARNING', 'model': model,
                                'attempt_id': rid, 'request_id': rid, 'reason': 'idle_30s',
                                'outcome': 'idle_30s', 'at_ms': time.time()*1000})
            except Exception:
                error = row['state'] = 'attempt_error'
            finally:
                if timer: timer.cancel()
                drain_timer = attempt.get('drain_timer')
                if drain_timer: drain_timer.cancel()
                if generator is not None:
                    try:
                        async with self.timers.timeout(policy.close_timeout_s): await generator.aclose()
                    except (TimeoutError, Exception):
                        self.poisoned = True
                        row['close_failed'] = True
                if reserved:
                    if error in {'key_unavailable', 'invalid_key', 'invalid_key_path'} or row['state'] == 'cancelled_before_send':
                        # Lỗi key cục bộ xảy ra trước HTTP, không có tiền dịch vụ.
                        gate.settle(rid, 0, 'final')
                        row['cost'] = {'vnd': '0', 'credit_usd': '0', 'status': 'final'}
                        row['usage_basis'] = {'input': 'not_sent', 'output': 'not_sent'}
                    elif complete and row['usage'] is not None and not attempt.get('force_unknown'):
                        # Zero input/cache trên request không rỗng không phải bằng chứng miễn phí.
                        if usage_source == 'message_start' or sum((row['usage'].input_tokens, row['usage'].cache_read_tokens, row['usage'].cache_write_tokens)) == 0:
                            row['usage'], row['usage_basis'] = interrupted_usage(
                                row['usage'], usage_source, output_bytes, bytes_at_usage, input_bound)
                        settle_rate = self.rates[model] if fallback is None else attempt['rate']
                        settle_exchange = self.credit_to_vnd if fallback is None else attempt['exchange']
                        row['cost'] = estimate(row['usage'], settle_rate,
                            adjustment=settle_rate.get('adjustment', 1), credit_to_vnd=settle_exchange)
                        if row['cost'] is not None: gate.settle(rid, row['cost']['vnd'], 'estimated')
                        else: gate.mark_unknown(rid)
                    else:
                        # Stream bị ép đóng/lỗi/thiếu usage cuối: giữ nguyên reservation.
                        gate.mark_unknown(rid)
                self.trace({'type': 'attempt_end', 'attempt_id': rid, 'model': model, 'source': label, 'provider': row['provider'],
                    'provider_pricing_version': row['provider_pricing_version'],
                    'outcome': row['state'], 'discard_reason': row.get('discard_reason'), 'at_ms': time.time()*1000,
                    'cost': row['cost'], 'usage': asdict(row['usage']) if row['usage'] else None,
                    'usage_basis': row.get('usage_basis'), 'output_bytes': output_bytes,
                    'stop_reason': row['stop_reason'], 'finish_reason': row['finish_reason'],
                    'ttft_ms': row['ttft_ms'], 'header_ms': row['header_ms'],
                    'collect_header': row['collect_header'],
                    'effective_header_timeout_s': row['effective_header_timeout_s'],
                    'elapsed_ms': (self.timers.monotonic()-row['mono'])*1000})
                self.draining.pop(rid, None)
                if attempt['deliver']: queue.put_nowait(('error' if error else 'done', label, error))

        def launch(model, label, *, backup=False, route_reason=None):
            selected = fallback if backup else None
            if selected is not None: model = selected.model
            row = {'attempt_id': str(uuid4()), 'model': model, 'source': label, 'state': 'reserving',
                   'provider': selected.provider_id if selected else 'shopaikey',
                   'provider_pricing_version': selected.pricing_version if selected else None,
                   'usage': None, 'cost': None, 'stop_reason': None, 'finish_reason': None,
                   'started_ms': time.time()*1000, 'mono': self.timers.monotonic(),
                   'ttft_ms': None, 'header_ms': None, 'collect_header': False, 'effective_header_timeout_s': None}
            result.attempts.append(row)
            attempt = {'row': row, 'deliver': True,
                       'provider': selected.provider if selected else self.provider,
                       'exchange': selected.credit_to_vnd if selected else self.credit_to_vnd,
                       'route_reason': route_reason}
            if selected is not None: attempt['rate'] = dict(selected.rate)
            attempts[label] = attempt
            task = attempt['task'] = asyncio.create_task(pump(attempt))
            self.pending.add(task)
            def settled(task):
                self.pending.discard(task)
                if not task.cancelled() and task.exception() is not None: self.poisoned = True
            task.add_done_callback(settled)

        ended = set()
        reason = 'cancelled'
        try:
            async with self.timers.timeout(policy.total_turn_timeout_s) as deadline:
                launch(primary_model, 'primary', backup=fallback is not None and ticket is None,
                       route_reason='circuit_open')
                while True:
                    wait = max(0, hedge_delay-(self.timers.monotonic()-started)) if policy.hedge_enabled and not result.hedged and winner is None else None
                    try:
                        if wait is None: kind, label, payload = await queue.get()
                        else:
                            async with self.timers.timeout(wait):
                                kind, label, payload = await queue.get()
                    except TimeoutError:
                        try: kind, label, payload = queue.get_nowait()
                        except asyncio.QueueEmpty:
                            result.hedged = True; launch(hedge_model, 'hedge'); continue
                    if kind == 'text':
                        if winner is None:
                            winner = label
                            # L-44: chữ đầu của winner thay deadline chờ chữ bằng
                            # trần tuyệt đối từ lúc chính attempt đó gửi request.
                            deadline.reschedule(attempts[label]['sent_mono'] + policy.total_after_text_timeout_s)
                            result.model = attempts[label]['row']['model']
                            result.first_text_ms = time.time()*1000
                            self.trace({'type': 'attempt_selected', 'model': result.model,
                                'attempt_id': attempts[label]['row']['attempt_id'], 'source': label,
                                'provider': attempts[label]['row']['provider'],
                                'at_ms': result.first_text_ms, 'hedged': result.hedged})
                            for other, attempt in attempts.items():
                                if other != winner: await self._detach(attempt, 'hedge_lost', policy)
                        if label == winner:
                            result.text += payload
                            await on_text(payload)
                    else:
                        ended.add(label)
                        if label == winner:
                            if kind == 'error': raise ProviderError(payload)
                            if circuit is not None and attempts[label]['row']['provider'] == 'shopaikey':
                                circuit.finish(ticket, 'complete'); ticket_finished = True
                            reason = 'complete'
                            return result
                        if winner is None and circuit is not None and label == 'primary' and ticket is not None:
                            qualifying = circuit.finish(ticket, payload or 'empty_stream')
                            ticket_finished = True
                            # EOF/đóng trước header đã xác nhận; không chạy đua với pump đang drain.
                            if (kind == 'error' and qualifying and attempts[label]['task'].done()
                                    and not self.poisoned):
                                launch(primary_model, 'fallback', backup=True, route_reason=payload)
                                continue
                        if winner is None and kind == 'error' and (payload in {'http_401', 'http_403', 'missing_rate', 'key_unavailable', 'invalid_key', 'invalid_key_path'} or
                                                                  (payload == 'budget_denied' and label == 'primary')):
                            raise ProviderError(payload)
                        if winner is None and policy.hedge_enabled and not result.hedged:
                            result.hedged = True; launch(hedge_model, 'hedge')
                        elif winner is None and ended >= attempts.keys():
                            raise ProviderError(payload or 'empty_stream')
        except TimeoutError:
            reason = 'total_after_text_timeout' if winner is not None else 'total_turn_timeout'
            raise ProviderError(reason) from None
        finally:
            if circuit is not None and not ticket_finished:
                circuit.finish(ticket, reason)
            for attempt in attempts.values(): await self._detach(attempt, reason, policy)
            self.busy = False
