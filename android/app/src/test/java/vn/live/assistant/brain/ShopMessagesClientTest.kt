package vn.live.assistant.brain

import org.junit.After
import org.junit.Assert.*
import org.junit.Test
import java.util.concurrent.CompletionStage
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class ShopMessagesClientTest {
    private val shops = mutableListOf<FakeShop>()
    private val clients = mutableListOf<ShopMessagesClient>()
    private val releases = mutableListOf<CountDownLatch>()
    private fun release() = CountDownLatch(1).also { releases += it }
    private fun shop(handler: (FixtureExchange) -> Unit) = FakeShop(handler).also { shops += it }
    private fun client(shop: FakeShop, timer: StreamTimer = ManualStreamTimer(), trace: TraceRows = TraceRows(),
                       policy: StreamPolicy = StreamPolicy(), notices: (String) -> Unit = {},
                       key: () -> String = { "fixture-only-not-a-key" }) =
        ShopMessagesClient(key, policy, timer, shop.url, trace::add, notices).also { clients += it }
    private fun <T> CompletionStage<T>.done(): T = toCompletableFuture().get(5, TimeUnit.SECONDS)
    private fun ledger() = BudgetLedger(TestLedgerStore(), TestClock())
    @After fun cleanup() {
        val waits = clients.map { it.shutdown() }
        releases.forEach { it.countDown() }
        shops.forEach { it.close() }
        waits.forEach { it.done() }
    }
    private fun assertPrice(result: SettlementResult) {
        assertEquals("complete", result.outcome)
        assertEquals(CostStatus.ESTIMATED, result.status)
        assertEquals(TokenUsage(200, 6, 5, 7), result.usage)
        assertEquals(Money.text(Pricing.estimate(result.usage!!, fixtureRate)!!.vnd), result.vnd)
    }

    @Test fun postStreamingBodyAndWaitForEofAfterMessageStop() {
        val finish = release(); val events = TraceRows()
        val s = shop { e -> e.headers(); e.emit(START + textDelta("Mẫu 3 lượt.") + END); finish.awaitFixture() }
        val l = ledger(); val c = client(s, trace = events); val text = CopyOnWriteArrayList<String>()
        val h = c.start(call(), gate(l)) { text += it }
        events.await("stream_message_stop", "r")
        assertFalse(h.settlement.toCompletableFuture().isDone)
        assertEquals(CostStatus.RESERVED, l.snapshot().requests.single().status)
        assertFalse(h.delivery.toCompletableFuture().isDone)
        finish.countDown()
        assertPrice(h.settlement.done()); assertTrue(h.delivery.done().completed)
        assertEquals(listOf("Mẫu 3 lượt."), text.toList())
        assertEquals(1, s.bodies.size); assertEquals(listOf("Bearer fixture-only-not-a-key"), s.auth.toList())
        val body = StreamJson.parse(s.bodies.single()) as Map<*, *>
        assertEquals(true, body["stream"]); assertEquals(mapOf("type" to "disabled"), body["thinking"])
        assertFalse(s.bodies.single().contains("STT_ONLY"))
        assertFalse(events.all().toString().contains("Mẫu"))
        assertFalse(events.all().toString().contains("fixture-only-not-a-key"))
    }

    @Test fun stopDeliveryAndSessionStopStillReadAllUsage() {
        for (reason in listOf("hedge_lost", "barge_in", "superseded", "huy", "dung_phien", "final_audio_timeout")) {
            val rest = release(); val first = CountDownLatch(1)
            val s = shop { e -> e.headers(); e.emit(START + textDelta("Đầu.")); rest.awaitFixture(); e.emit(textDelta("Bỏ.") + END) }
            val l = ledger(); val text = CopyOnWriteArrayList<String>(); val c = client(s)
            val h = c.start(call(reason), gate(l, reason)) { text += it; first.countDown() }
            first.awaitFixture(); h.stopDelivery(reason)
            assertEquals(DeliveryResult(false, reason), h.delivery.done())
            assertFalse(h.settlement.toCompletableFuture().isDone)
            assertEquals(CostStatus.RESERVED, l.snapshot().requests.single().status)
            if (reason == "dung_phien") assertFalse(c.shutdown().toCompletableFuture().isDone)
            rest.countDown(); assertPrice(h.settlement.done())
            assertEquals(listOf("Đầu."), text.toList())
            assertEquals(1, s.bodies.size)
        }
    }

    @Test fun lateHeaderAfterFirstTextDeadlineRecoversUsageWithoutText() {
        val header = release(); val finish = release(); val events = TraceRows(); val clock = ManualStreamTimer()
        val s = shop { e -> header.awaitFixture(); e.headers(); e.emit(START + textDelta("Chữ muộn.") + END); finish.awaitFixture() }
        val l = ledger(); val texts = CopyOnWriteArrayList<String>()
        val h = client(s, clock, events).start(call(), gate(l)) { texts += it }
        s.arrived.awaitFixture(); clock.advance(8000)
        assertEquals("first_text_timeout", h.delivery.done().reason)
        assertFalse(h.settlement.toCompletableFuture().isDone)
        header.countDown(); events.await("stream_message_stop", "r")
        assertEquals(emptyList<String>(), texts.toList())
        finish.countDown(); val result = h.settlement.done(); assertPrice(result)
        assertEquals(8000L, result.headerMs); assertEquals(30000L, result.effectiveHeaderMs)
    }

    @Test fun noHeaderAtEffectiveDeadlineUnknownAndLargeReserveUsesEightSeconds() {
        for (large in listOf(false, true)) {
            val header = release(); val clock = ManualStreamTimer(); val events = TraceRows()
            val s = shop { e -> header.awaitFixture(); e.headers(); e.emit(START + END) }
            val l = ledger(); val request = if (large) call().copy(rate = TokenRate("100", "500", "10", "125")) else call()
            val h = client(s, clock, events).start(request, gate(l)) { fail("no output") }
            s.arrived.awaitFixture(); val bound = l.snapshot().dayVnd
            clock.advance(if (large) 8000 else 30000)
            header.countDown()
            val result = h.settlement.done()
            assertEquals("header_timeout", result.outcome); assertEquals(CostStatus.UNKNOWN, result.status)
            assertEquals(Money.text(bound), result.vnd)
            assertEquals(if (large) 8000L else 30000L, result.effectiveHeaderMs)
            assertEquals(bound, l.snapshot().dayVnd)
        }
    }

    @Test fun totalAfterTextStopsOutputButDoesNotCancelHttp() {
        val rest = release(); val finish = release(); val first = CountDownLatch(1)
        val clock = ManualStreamTimer(); val events = TraceRows()
        val s = shop { e -> e.headers(); e.emit(START + textDelta("Đầu.")); rest.awaitFixture(); e.emit(textDelta("Bỏ.") + END); finish.awaitFixture() }
        val l = ledger(); val text = CopyOnWriteArrayList<String>()
        val policy = StreamPolicy(totalAfterTextMs = 12000)
        val h = client(s, clock, events, policy).start(call(), gate(l)) { text += it; first.countDown() }
        first.awaitFixture(); clock.advance(12000)
        assertEquals("total_after_text_timeout", h.delivery.done().reason)
        assertFalse(h.settlement.toCompletableFuture().isDone)
        rest.countDown(); events.await("stream_message_stop", "r")
        assertFalse(h.settlement.toCompletableFuture().isDone)
        finish.countDown(); assertPrice(h.settlement.done())
        assertEquals(listOf("Đầu."), text.toList())
    }

    @Test fun idleTimeoutAndDrainTimeoutKeepFullReserveAndWarn() {
        for (drainLimit in listOf(false, true)) {
            val rest = release(); val first = CountDownLatch(1); val clock = ManualStreamTimer(); val events = TraceRows()
            val s = shop { e -> e.headers(); e.emit(START + textDelta("Đầu.")); rest.awaitFixture(); e.emit(END) }
            val l = ledger(); val notices = CopyOnWriteArrayList<String>()
            val policy = if (drainLimit) StreamPolicy(drainMs = 1000) else StreamPolicy(idleMs = 1000)
            val h = client(s, clock, events, policy, notices::add).start(call(), gate(l)) { first.countDown() }
            first.awaitFixture(); val reserved = l.snapshot().dayVnd
            h.stopDelivery(); clock.advance(1000)
            events.await("drain_warning", "r")
            val result = h.settlement.done() // Không cần server nhả EOF để chốt unknown.
            rest.countDown()
            assertEquals(if (drainLimit) "drain_90s" else "idle_30s", result.outcome)
            assertEquals(CostStatus.UNKNOWN, result.status); assertEquals(Money.text(reserved), result.vnd)
            assertEquals(listOf("llm_drain_cost_unknown"), notices.toList())
        }
    }

    @Test fun defaultNinetySecondDrainIsFromDetachAndHeartbeatsResetIdle() {
        val pulses = Array(4) { release() }; val sent = Array(4) { CountDownLatch(1) }
        val finish = release(); val first = CountDownLatch(1); val timer = ManualStreamTimer(); val events = TraceRows()
        val s = shop { e ->
            e.headers(); e.emit(START + textDelta("Đầu."))
            for (i in 0..3) { pulses[i].awaitFixture(); e.emit(": heartbeat\n\n"); sent[i].countDown() }
            finish.awaitFixture(); e.emit(END)
        }
        val l = ledger(); val h = client(s, timer, events).start(call(), gate(l)) { first.countDown() }
        first.awaitFixture(); events.await("response_bytes", "r")
        h.stopDelivery()
        for (i in 0..3) {
            val before = events.all().count { it["type"] == "response_bytes" && it["request_id"] == "r" }
            timer.advance(20_000); pulses[i].countDown(); sent[i].awaitFixture()
            events.await("response_bytes", "r", before + 1)
            assertFalse(h.settlement.toCompletableFuture().isDone)
        }
        timer.advance(9999)
        assertFalse(h.settlement.toCompletableFuture().isDone)
        assertTrue(events.all().none { it["type"] == "drain_warning" })
        timer.advance(1); events.await("drain_warning", "r")
        val result = h.settlement.done()
        finish.countDown()
        assertEquals("drain_90s", result.outcome); assertEquals(CostStatus.UNKNOWN, result.status)
        assertEquals(listOf("drain_90s"), events.all().filter { it["type"] == "drain_warning" }.map { it["reason"] })
    }

    @Test fun fourDrainsDoNotBlockNewActiveAndFifthDetachEvictsOldestOnly() {
        val releaseAll = release(); val clock = ManualStreamTimer(); val events = TraceRows()
        val notices = CopyOnWriteArrayList<String>(); val first = Array(6) { CountDownLatch(1) }
        val seq = AtomicInteger()
        val s = shop { e -> seq.incrementAndGet(); e.headers(); e.emit(START + textDelta("Đầu.")); releaseAll.awaitFixture(); e.emit(END) }
        val l = ledger(); val c = client(s, clock, events, notices = notices::add)
        val handles = (0..5).map { i ->
            val h = c.start(call("r$i"), gate(l, "r$i")) { first[i].countDown() }
            first[i].awaitFixture(); h.stopDelivery()
            h
        }
        events.await("drain_warning", "r0"); events.await("drain_warning", "r1")
        assertEquals(6, seq.get())
        val warnings = events.all().filter { it["type"] == "drain_warning" }
        assertEquals(listOf("r0", "r1"), warnings.map { it["request_id"] })
        assertTrue(warnings.all { it["reason"] == "pool_full" })
        assertEquals(1, notices.size) // Hai forced close trong cùng 60s.
        assertTrue(handles.take(2).all { it.settlement.done().status == CostStatus.UNKNOWN })
        releaseAll.countDown()
        val results = handles.map { it.settlement.done() }
        assertTrue(results.take(2).all { it.status == CostStatus.UNKNOWN })
        results.drop(2).forEach(::assertPrice)
    }

    @Test fun badHttpSseOrMissingUsageAlwaysDrainThenUnknownNeverRetry() {
        val cases = listOf(
            Triple(503, "text/event-stream", "fixture error"),
            Triple(302, "text/event-stream", "redirect not followed"),
            Triple(200, "application/json", "{}"),
            Triple(200, "text/event-stream", START + textDelta("Có chữ, thiếu stop.")),
            Triple(200, "text/event-stream", "data: broken\n\n" + END),
            Triple(200, "text/event-stream", "data: {\"type\":\"message_stop\"}\n\n"),
        )
        for ((http, type, data) in cases) {
            val finish = release(); val events = TraceRows()
            val s = shop { e ->
                if (http == 302) e.responseHeader("Location", "http://127.0.0.1:9/v1/messages")
                e.headers(http, type); e.emit(data); finish.awaitFixture()
            }
            val l = ledger(); val h = client(s, trace = events).start(call(), gate(l)) {}
            events.await("response_bytes", "r")
            assertFalse(h.settlement.toCompletableFuture().isDone)
            val reserved = l.snapshot().dayVnd
            finish.countDown(); val result = h.settlement.done()
            assertEquals(CostStatus.UNKNOWN, result.status); assertEquals(Money.text(reserved), result.vnd)
            assertFalse(h.delivery.done().completed); assertEquals(1, s.bodies.size)
            if (http != 200) {
                assertEquals("http_error", h.delivery.done().reason)
                assertEquals(http, h.delivery.done().httpStatus)
                assertEquals(http, result.httpStatus)
            }
        }
    }

    @Test fun deniedBudgetReadsNoKeyAndCancelledBeforeSendSettlesZero() {
        val reads = AtomicInteger(); val s = shop { fail("no request") }
        val l = ledger(); l.reserve("exhausted", "5000")
        val h = client(s, key = { reads.incrementAndGet(); "fixture" }).start(call(), gate(l)) {}
        assertEquals("budget_denied", h.settlement.done().outcome); assertEquals(0, reads.get()); assertTrue(s.bodies.isEmpty())
        assertEquals(BudgetReason.UNKNOWN, h.delivery.done().budgetReason)
        assertEquals(BudgetReason.UNKNOWN, h.settlement.done().budgetReason)
        assertEquals(SendPhase.NOT_SENT, h.settlement.done().sendPhase)
        assertFalse(h.settlement.done().reserved); assertNull(h.settlement.done().status)
        val entered = CountDownLatch(1); val commit = release(); val base = TestLedgerStore()
        val blocking = object : LedgerStore {
            override fun <T> transaction(block: LedgerTransaction.() -> T): T {
                entered.countDown(); commit.awaitFixture(); return base.transaction(block)
            }
        }
        val l2 = BudgetLedger(blocking, TestClock())
        val h2 = client(s, key = { reads.incrementAndGet(); "fixture" }).start(call("cancel"), gate(l2)) {}
        entered.awaitFixture(); h2.stopDelivery(); commit.countDown()
        val result = h2.settlement.done()
        assertEquals("cancelled_before_send", result.outcome); assertEquals(CostStatus.FINAL, result.status)
        assertEquals("0", result.vnd); assertEquals(0, reads.get()); assertTrue(s.bodies.isEmpty())
    }

    @Test fun keyFailureIsZeroBeforeNetworkAndActiveLimitIsTwo() {
        val events = TraceRows(); val s = shop { fail("no request") }; val l = ledger()
        val c = client(s, trace = events, key = { error("secret fixture must not be logged") })
        val h = c.start(call(), gate(l)) {}
        assertEquals("key_unavailable", h.settlement.done().outcome)
        assertEquals(CostStatus.FINAL, h.settlement.done().status)
        assertEquals("0", h.settlement.done().vnd); assertFalse(events.all().toString().contains("secret"))
        val headers = release(); val two = CountDownLatch(2)
        val s2 = shop { e -> two.countDown(); headers.awaitFixture(); e.headers(); e.emit(START + END) }
        val c2 = client(s2)
        val first = c2.start(call("a"), gate(l)) {}; val second = c2.start(call("b"), gate(l)) {}
        two.awaitFixture()
        assertEquals(StartCode.ACTIVE_LIMIT, assertThrows(StartRejected::class.java) { c2.start(call("third"), gate(l)) {} }.code)
        headers.countDown(); assertPrice(first.settlement.done()); assertPrice(second.settlement.done())
        assertEquals(2, s2.bodies.size)
    }

    @Test fun timerDoesNotExpireEofWhileLedgerSettlementIsPending() {
        val settling = CountDownLatch(1); val commit = release(); val counter = AtomicInteger(); val base = TestLedgerStore()
        val store = object : LedgerStore {
            override fun <T> transaction(block: LedgerTransaction.() -> T): T {
                if (counter.incrementAndGet() == 2) { settling.countDown(); commit.awaitFixture() }
                return base.transaction(block)
            }
        }
        val l = BudgetLedger(store, TestClock()); val timer = ManualStreamTimer(); val events = TraceRows()
        val s = shop { e -> e.headers(); e.emit(START + textDelta("Đủ.") + END) }
        val h = client(s, timer, events).start(call(), gate(l)) {}
        settling.awaitFixture(); timer.advance(100_000)
        assertTrue(events.all().none { it["type"] == "drain_warning" })
        commit.countDown(); assertPrice(h.settlement.done()); assertTrue(h.delivery.done().completed)
    }

    @Test fun zeroInputUsageUsesRequestBoundNotFreePrice() {
        val s = shop { e -> e.headers(); e.emit(START.replace("\"input_tokens\":200", "\"input_tokens\":0")
            .replace("\"cache_read_input_tokens\":5", "\"cache_read_input_tokens\":0")
            .replace("\"cache_creation_input_tokens\":7", "\"cache_creation_input_tokens\":0") + textDelta("A.") + END) }
        val l = ledger(); val h = client(s).start(call(), gate(l)) {}
        val r = h.settlement.done()
        assertEquals("request_bound_zero_usage", r.inputBasis)
        assertEquals(Pricing.inputBound(call().text, call().profile.systemPrompt), r.usage!!.input)
        assertTrue(Money.parse(r.vnd!!).signum() > 0)
    }
}
