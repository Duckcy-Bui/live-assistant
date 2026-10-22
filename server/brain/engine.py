"""Hedge có một winner; cancel/timeout giữ tiền loser, không trộn text."""
import asyncio
from dataclasses import dataclass, field
import time
from uuid import uuid4

from .costs import estimate
from .providers import ProviderError


@dataclass(frozen=True)
class Policy:
    light_model: str = "claude-haiku-4-5-20251001"
    heavy_model: str = "claude-sonnet-5-5"
    light_hedge_model: str = "claude-haiku-4-5-20251001"
    heavy_hedge_model: str = "claude-haiku-4-5-20251001"
    light_hedge_after_s: float = 3.9
    heavy_hedge_after_s: float = 5
    attempt_first_text_timeout_s: float = 8
    total_turn_timeout_s: float = 12
    close_timeout_s: float = .5
    hedge_enabled: bool = True
    max_output_tokens: int = 160


@dataclass
class Generation:
    text: str = ""
    model: str | None = None
    first_text_ms: float | None = None
    attempts: list = field(default_factory=list)
    hedged: bool = False


class BrainEngine:
    def __init__(self, provider, budget, rates, policy=None, *, trace=None, credit_to_vnd=3250, reserve_estimator=None):
        self.provider, self.budget, self.rates = provider, budget, rates
        self.policy = policy or Policy()
        self.trace = trace or (lambda event: None)
        self.credit_to_vnd = credit_to_vnd
        self.reserve_estimator = reserve_estimator
        self.busy = False
        self.poisoned = False
        self.pending = set()

    async def generate(self, prompt, *, on_text, system="", image=None, history=(), heavy=False, budget=None, policy=None):
        if self.busy or self.poisoned:
            raise ProviderError("engine_not_ready")
        self.busy = True
        gate = budget or self.budget
        result = Generation()
        queue = asyncio.Queue(maxsize=64)
        tasks = {}
        winner = None
        policy = policy or self.policy
        primary_model = policy.heavy_model if heavy else policy.light_model
        hedge_model = policy.heavy_hedge_model if heavy else policy.light_hedge_model
        hedge_delay = policy.heavy_hedge_after_s if heavy else policy.light_hedge_after_s
        start = time.monotonic()

        async def pump(model, label):
            attempt_id = str(uuid4())
            attempt_started = time.monotonic()
            row = {"attempt_id": attempt_id, "model": model, "source": label, "state": "reserving",
                   "usage": None, "cost": None, "started_ms": time.time() * 1000, "ttft_ms": None}
            result.attempts.append(row)
            reserved = False
            complete = False
            generator = None
            try:
                rate = self.rates[model]
                upper = (self.reserve_estimator(rate, prompt, system, image, history, policy.max_output_tokens,
                                                 self.credit_to_vnd) if self.reserve_estimator else rate["reserve_vnd"])
                reserved = await gate.reserve(attempt_id, upper)
                if not reserved:
                    raise ProviderError("budget_denied")
                row["state"] = "running"
                self.trace({"type": "attempt_start", "model": model, "attempt_id": attempt_id,
                            "source": label, "at_ms": row["started_ms"]})
                generator = self.provider.stream(model, prompt, system=system, image=image,
                                                  history=history, max_tokens=policy.max_output_tokens)
                async with asyncio.timeout(policy.attempt_first_text_timeout_s) as first_deadline:
                    async for event in generator:
                        if event.kind == "text" and event.text:
                            first_deadline.reschedule(None)
                            if row["ttft_ms"] is None:
                                row["ttft_ms"] = (time.monotonic() - attempt_started) * 1000
                            await queue.put(("text", label, event.text))
                        elif event.kind == "usage":
                            row["usage"] = event.usage
                        elif event.kind == "done":
                            complete = True
                if not complete:
                    raise ProviderError("truncated_stream")
                row["state"] = "complete"
                await queue.put(("done", label, None))
            except asyncio.CancelledError:
                row["state"] = "cancelled"
                raise
            except TimeoutError:
                row["state"] = "first_text_timeout"
                await queue.put(("error", label, "first_text_timeout"))
            except (ProviderError, KeyError) as error:
                code = str(error) if isinstance(error, ProviderError) else "missing_rate"
                row["state"] = code
                await queue.put(("error", label, code))
            except Exception:
                row["state"] = "attempt_error"
                await queue.put(("error", label, "attempt_error"))
            finally:
                try:
                    if generator is not None:
                        async with asyncio.timeout(policy.close_timeout_s):
                            await generator.aclose()
                except (TimeoutError, Exception):
                    self.poisoned = True
                    row["close_failed"] = True
                if reserved:
                    if complete and row["usage"] is not None:
                        cost = estimate(row["usage"], self.rates[model],
                                        adjustment=self.rates[model].get("adjustment", 1), credit_to_vnd=self.credit_to_vnd)
                        row["cost"] = cost
                        if cost is not None:
                            gate.settle(attempt_id, cost["vnd"], "estimated")
                        else:
                            gate.mark_unknown(attempt_id)
                    else:
                        gate.mark_unknown(attempt_id)
                self.trace({"type": "attempt_end", "attempt_id": attempt_id, "model": model,
                            "source": label, "outcome": row["state"], "at_ms": time.time() * 1000,
                            "cost": row["cost"], "ttft_ms": row["ttft_ms"], "elapsed_ms": (time.monotonic() - attempt_started) * 1000})

        def launch(model, label):
            tasks[label] = asyncio.create_task(pump(model, label))

        ended = set()
        try:
            async with asyncio.timeout(policy.total_turn_timeout_s):
                launch(primary_model, "primary")
                while True:
                    wait = max(0, hedge_delay - (time.monotonic() - start)) if policy.hedge_enabled and not result.hedged and winner is None else None
                    try:
                        if wait is None:
                            kind, label, payload = await queue.get()
                        else:
                            kind, label, payload = await asyncio.wait_for(queue.get(), wait)
                    except TimeoutError:
                        try:
                            kind, label, payload = queue.get_nowait()
                        except asyncio.QueueEmpty:
                            result.hedged = True
                            launch(hedge_model, "hedge")
                            continue
                    if kind == "text":
                        if winner is None:
                            winner = label
                            result.model = primary_model if label == "primary" else hedge_model
                            result.first_text_ms = time.time() * 1000
                            self.trace({"type": "attempt_selected", "model": result.model,
                                        "source": label, "at_ms": result.first_text_ms, "hedged": result.hedged})
                            for other, task in tasks.items():
                                if other != winner:
                                    task.cancel()
                        if label == winner:
                            result.text += payload
                            await on_text(payload)
                    else:
                        ended.add(label)
                        if label == winner:
                            if kind == "error":
                                raise ProviderError(payload)
                            return result
                        if winner is None and kind == "error" and (payload in {"http_401", "http_403", "missing_rate"} or
                                                                  (payload == "budget_denied" and label == "primary")):
                            raise ProviderError(payload)
                        if winner is None and policy.hedge_enabled and not result.hedged:
                            result.hedged = True
                            launch(hedge_model, "hedge")
                        elif winner is None and ended >= tasks.keys():
                            raise ProviderError(payload or "empty_stream")
        except TimeoutError:
            raise ProviderError("total_turn_timeout") from None
        finally:
            for task in tasks.values():
                if not task.done() and not task.cancelling():
                    task.cancel()
            if tasks:
                done, pending = await asyncio.wait(tasks.values(), timeout=policy.close_timeout_s * 2)
                for task in done:
                    if not task.cancelled():
                        error = task.exception()
                        if error is not None:
                            self.poisoned = True
                if pending:
                    self.poisoned = True
                    self.pending.update(pending)
                    for task in pending:
                        task.add_done_callback(self.pending.discard)
            self.busy = False
