import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import httpx

from server.brain.async_provider import AsyncProvider
from server.brain.engine import BrainEngine, Policy
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError, StreamEvent, Usage

# Watchdog fixture; không phải deadline engine.
FIXTURE_TIMEOUT_S = 10

MODEL = "claude-haiku-4-5-20251001"
RATES = {MODEL: {"quotaType": 0, "input": 1, "completion": 5, "cacheRead": .1,
                 "cacheWrite": 1.25, "reserve_vnd": 20}}


class FakeProvider:
    def __init__(self, delays, *, fail_after_text=False, timers=None):
        self.delays = delays
        self.timers = timers
        self.fail_after_text = fail_after_text
        self.calls = 0; self.active = 0; self.peak = 0; self.closed = 0
        self.release = asyncio.Event()
        self.two_active = asyncio.Event()
    async def stream(self, model, prompt, **kwargs):
        index = self.calls; self.calls += 1
        self.active += 1; self.peak = max(self.peak, self.active)
        if self.active >= 2: self.two_active.set()
        try:
            try:
                if self.timers is None:
                    await asyncio.wait_for(self.release.wait(), self.delays[index])
                else:
                    async with self.timers.timeout(self.delays[index]):
                        await self.release.wait()
            except TimeoutError: pass
            yield StreamEvent("text", text=f"reply-{index}")
            if self.fail_after_text:
                raise ProviderError("network_error")
            yield StreamEvent("usage", usage=Usage(100, 10))
            yield StreamEvent("done")
        finally:
            self.active -= 1; self.closed += 1
    async def aclose(self): pass


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.ledger = BudgetLedger(Path(self.tmp.name) / "ledger.sqlite3", cap_vnd=100)
        self.policy = Policy(light_hedge_after_s=.04, attempt_first_text_timeout_s=.2,
                             total_turn_timeout_s=.4, close_timeout_s=.05, hedge_enabled=True)
        self.output = []
        self.engines = []
    def engine(self, provider, policy=None):
        engine=BrainEngine(provider,self.ledger,RATES,policy or self.policy)
        self.engines.append(engine)
        return engine
    async def asyncTearDown(self):
        for engine in self.engines:
            engine.provider.release.set()
            await engine.wait_drained()
    async def emit(self, text): self.output.append(text)

    async def test_fast_primary_no_hedge(self):
        p = FakeProvider([.001]); engine = self.engine(p)
        result = await engine.generate("fixture", on_text=self.emit)
        self.assertEqual(result.text, "reply-0")
        self.assertEqual(p.calls, 1); self.assertEqual(p.closed, 1)
        self.assertAlmostEqual(self.ledger.snapshot()["total_vnd"], .4875)

    async def test_hedge_winner_loser_closed_and_estimated(self):
        from server.brain.testing_timers import ManualTimers
        clock = ManualTimers()
        p = FakeProvider([.3, .001], timers=clock); engine = self.engine(p)
        engine.timers = clock
        task = asyncio.create_task(engine.generate("fixture", on_text=self.emit))
        try:
            # Giữ .04/.2/.4 và delay .3/.001; chỉ giờ giả mới đi tới hạn.
            # Chờ cả alarm provider và engine đăng ký, không đoán số vòng loop.
            async with asyncio.timeout(10):  # chống fixture treo, không phải policy
                while not all(any(abs(at-t) < 1e-9 for at, _ in clock.waiters)
                              for t in (.04, .2, .3, .4)):
                    await asyncio.sleep(.001)
                clock.advance(.041)
                await p.two_active.wait()
                while not any(abs(at-.042) < 1e-9 for at, _ in clock.waiters):
                    await asyncio.sleep(.001)
                clock.advance(.002)
                result = await task
        finally:
            if not task.done():
                task.cancel(); p.release.set()
            await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(result.text, "reply-1")
        self.assertEqual(p.active,1)
        p.release.set(); await engine.wait_drained()
        self.assertEqual(self.output, ["reply-1"])
        self.assertEqual(p.peak, 2); self.assertEqual(p.closed, 2); self.assertEqual(p.active, 0)
        snapshot = self.ledger.snapshot()
        self.assertAlmostEqual(snapshot["total_vnd"], .975)
        self.assertEqual(snapshot["unknown_vnd"], 0)

    async def test_cancel_drains_requests_and_uses_final_usage(self):
        p = FakeProvider([10, 10]); engine = self.engine(p)
        from server.brain.testing_timers import ManualTimers
        engine.timers = clock = ManualTimers()
        task = asyncio.create_task(engine.generate("fixture", on_text=self.emit))
        try:
            async with asyncio.timeout(FIXTURE_TIMEOUT_S):
                # Barrier admission + timer hedge đã đăng ký; không tự hết .4s dưới tải.
                while p.active != 1 or not any(at == .04 for at, _ in clock.waiters):
                    await asyncio.sleep(.001)
                clock.advance(.041)
                await p.two_active.wait()
        except BaseException:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            raise
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(p.active, 2)
        self.assertEqual(self.ledger.snapshot()["unknown_vnd"],40)
        p.release.set(); await engine.wait_drained()
        self.assertEqual(p.active, 0); self.assertEqual(p.closed, 2)
        self.assertEqual(self.ledger.snapshot()["unknown_vnd"], 0)
        self.assertFalse(self.output)
        self.assertAlmostEqual(self.ledger.snapshot()["total_vnd"],.975)

    async def test_first_text_timeout_without_hedge(self):
        from server.brain.testing_timers import ManualTimers
        clock = ManualTimers()
        p = FakeProvider([10], timers=clock); policy = replace(self.policy, hedge_enabled=False, attempt_first_text_timeout_s=.02)
        engine = self.engine(p, policy); engine.timers = clock
        task = asyncio.create_task(engine.generate("fixture", on_text=self.emit))
        try:
            async with asyncio.timeout(10):  # không nới hạn chữ đầu .02
                while not all(any(abs(at-t) < 1e-9 for at, _ in clock.waiters)
                              for t in (.02, .4, 10)):
                    await asyncio.sleep(.001)
                clock.advance(.021)
                with self.assertRaisesRegex(ProviderError, "first_text_timeout"):
                    await task
        finally:
            if not task.done():
                task.cancel(); p.release.set()
            await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(p.closed, 0)
        p.release.set(); await self.engines[-1].wait_drained()
        self.assertEqual(p.closed, 1)

    async def test_total_deadline_detaches_both(self):
        from server.brain.testing_timers import ManualTimers
        p = FakeProvider([float('inf'), float('inf')])
        policy = replace(self.policy, total_turn_timeout_s=.08)
        engine = self.engine(p,policy); engine.timers = clock = ManualTimers()
        task = asyncio.create_task(engine.generate("fixture", on_text=self.emit))
        try:
            # Chờ admission/hedge timer thật sự sẵn; giờ nghiệp vụ không tự chạy
            # khi SQLite/thread bị tranh CPU. 30s chỉ chống test treo.
            async with asyncio.timeout(30):
                while p.active != 1 or not any(at == .04 for at, _ in clock.waiters):
                    await asyncio.sleep(.001)
                clock.advance(.041)
                await p.two_active.wait()
                clock.advance(.04)
                with self.assertRaisesRegex(ProviderError, "total_turn_timeout"):
                    await task
            self.assertEqual(p.active, 2)
            p.release.set(); await engine.wait_drained()
            self.assertEqual(p.active, 0); self.assertEqual(p.closed, 2)
        finally:
            if not task.done(): task.cancel()
            p.release.set()
            await asyncio.gather(task, return_exceptions=True)

    async def test_after_text_error_never_hedges_or_splices(self):
        from server.brain.testing_timers import ManualTimers
        p = FakeProvider([.001], fail_after_text=True)
        p.release.set()  # Có chữ ngay theo tín hiệu, không đua sleep1ms với hedge40ms.
        engine = self.engine(p)
        engine.timers = ManualTimers()
        with self.assertRaisesRegex(ProviderError, "network_error"):
            await engine.generate("fixture", on_text=self.emit)
        self.assertEqual(p.calls, 1); self.assertEqual(self.output, ["reply-0"])
        self.assertEqual(self.ledger.snapshot()["unknown_vnd"], 20)

    async def test_shared_budget_concurrent_reservations(self):
        other = BudgetLedger(self.ledger.path, cap_vnd=100)
        accepted = await asyncio.gather(*( (self.ledger if i % 2 else other).reserve(str(i), 30) for i in range(8)))
        self.assertEqual(sum(accepted), 3)
        self.assertEqual(self.ledger.snapshot()["total_vnd"], 90)

    async def test_idempotent_settle_and_original_day(self):
        self.ledger.day = lambda: "2026-10-22"
        self.assertTrue(await self.ledger.reserve("x", 30))
        self.assertFalse(await self.ledger.reserve("x", 30))
        self.ledger.day = lambda: "2026-10-23"
        self.ledger.mark_unknown("x")
        self.ledger.settle("x", 5, "estimated")
        self.ledger.settle("x", 5, "estimated")
        self.ledger.mark_unknown("x")
        self.assertEqual(self.ledger.snapshot()["total_vnd"], 0)
        self.assertEqual(self.ledger.snapshot("2026-10-22")["total_vnd"], 5)

    async def test_budget_denial_sends_no_request(self):
        self.ledger.cap = 1
        p = FakeProvider([0])
        with self.assertRaisesRegex(ProviderError, "budget_denied"):
            await self.engine(p).generate("fixture", on_text=self.emit)
        self.assertEqual(p.calls, 0)


class HangingStream(httpx.AsyncByteStream):
    closed = False
    def __init__(self): self.reading = asyncio.Event()
    async def __aiter__(self):
        yield b'data: {"type":"ping"}\n\n'
        self.reading.set()
        await asyncio.sleep(10)
    async def aclose(self): self.closed = True


class AsyncHttpTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_really_closes_http_stream(self):
        body = HangingStream()
        async def handler(request):
            self.assertEqual(request.url.host, "api.shopaikey.com")
            return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=body)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = AsyncProvider(client=client, key_reader=lambda: "fake-key")
            generator = provider.stream(MODEL, "fixture")
            self.assertEqual((await anext(generator)).kind, 'headers')
            task = asyncio.create_task(anext(generator))
            try:
                await asyncio.wait_for(body.reading.wait(), FIXTURE_TIMEOUT_S)
                task.cancel()
                # __aiter__ đã đọc ping và đang chờ byte, không đoán bằng sleep10ms.
                with self.assertRaises(asyncio.CancelledError): await task
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                await generator.aclose()
        self.assertTrue(body.closed)

    async def test_http_errors_never_echo_body(self):
        async def handler(request): return httpx.Response(401, text="SECRET_RESPONSE")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = AsyncProvider(client=client, key_reader=lambda: "fake-key")
            with self.assertRaisesRegex(ProviderError, "^http_401$"):
                async for _ in provider.stream(MODEL, "fixture"): pass


if __name__ == "__main__": unittest.main()
