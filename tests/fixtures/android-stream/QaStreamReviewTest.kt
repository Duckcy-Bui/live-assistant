package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/** Chỉ HTTP fixture loopback, key giả; không đọc file/key hoặc endpoint thật. */
class QaStreamReviewTest {
    @Test fun cancellingPublicSettlementFutureCannotFinishShutdownBeforeEof() {
        val release = CountDownLatch(1)
        val first = CountDownLatch(1)
        val shop = FakeShop { e ->
            e.headers(); e.emit(START + textDelta("Đầu."))
            release.awaitFixture(); e.emit(END)
        }
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val client = ShopMessagesClient({ "fixture-only-not-a-key" }, timer = ManualStreamTimer(), endpoint = shop.url)
        try {
            val h = client.start(call("qa-public-future"), gate(ledger)) { first.countDown() }
            first.awaitFixture(); h.stopDelivery()
            h.settlement.toCompletableFuture().cancel(true)
            val shutdown = client.shutdown().toCompletableFuture()
            assertFalse("Future ngoài UI không được chốt drain nội bộ trước EOF", shutdown.isDone)
            assertEquals(CostStatus.RESERVED, ledger.snapshot().requests.single().status)
            release.countDown(); shutdown.get(5, TimeUnit.SECONDS)
            assertEquals(CostStatus.ESTIMATED, ledger.snapshot().requests.single().status)
        } finally {
            release.countDown(); shop.close()
            // Bản lỗi cũ có thể đã để chính future nội bộ bị cancel.
            runCatching { client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) }
        }
    }

    @Test fun forcedDrainSettlesWithoutWaitingForServerEof() {
        val release = CountDownLatch(1)
        val first = CountDownLatch(1)
        val timer = ManualStreamTimer()
        val shop = FakeShop { e ->
            e.headers(); e.emit(START + textDelta("Đầu."))
            release.awaitFixture(); e.emit(END)
        }
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val client = ShopMessagesClient({ "fixture-only-not-a-key" },
            policy = StreamPolicy(drainMs = 1000), timer = timer, endpoint = shop.url)
        try {
            val h = client.start(call("qa-forced-drain"), gate(ledger)) { first.countDown() }
            first.awaitFixture()
            val reserved = ledger.snapshot().dayVnd
            h.stopDelivery()
            timer.advance(1000)
            // Server chưa nhả EOF: ép đóng phải tự chốt unknown ở phía client.
            val result = h.settlement.toCompletableFuture().get(2, TimeUnit.SECONDS)
            assertEquals(CostStatus.UNKNOWN, result.status)
            assertEquals(Money.text(reserved), result.vnd)
        } finally {
            release.countDown(); shop.close()
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
        }
    }

    @Test fun emptyFinalUsageDoesNotTurnSpokenOutputIntoZeroTokens() {
        val text = "Đây là phần chữ đã nhận, không được coi đầu ra thiếu số token là miễn phí."
        val shop = FakeShop { e ->
            e.headers()
            e.emit(START + textDelta(text) +
                "data: {\"type\":\"message_delta\",\"delta\":{\"stop_reason\":\"end_turn\"}}\n\n" +
                "data: {\"type\":\"message_stop\"}\n\n")
        }
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val client = ShopMessagesClient({ "fixture-only-not-a-key" }, timer = ManualStreamTimer(), endpoint = shop.url)
        try {
            val h = client.start(call("qa-missing-output"), gate(ledger)) {}
            val result = h.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertTrue("Thiếu usage đầu ra phải giữ unknown hoặc ước tính theo chữ đã stream",
                result.status == CostStatus.UNKNOWN ||
                    (result.usage?.output ?: 0) >= (text.toByteArray(Charsets.UTF_8).size + 2) / 3)
        } finally {
            shop.close()
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
        }
    }

    @Test fun failingConsumerDoesNotCloseTransportOrLoseFinalUsage() {
        val release = CountDownLatch(1)
        val traces = TraceRows()
        val shop = FakeShop { e ->
            e.headers(); e.emit(START + textDelta("Đầu."))
            release.awaitFixture(); e.emit(textDelta("Không giao cho bên nhận nữa.") + END)
        }
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val received = CopyOnWriteArrayList<String>()
        val client = ShopMessagesClient({ "fixture-only-not-a-key" }, timer = ManualStreamTimer(),
            endpoint = shop.url, trace = traces::add)
        try {
            val h = client.start(call("qa-consumer"), gate(ledger)) {
                received += it
                throw IllegalStateException("fixture-text-must-not-appear-in-trace")
            }
            val delivery = h.delivery.toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertFalse(delivery.completed)
            assertEquals("consumer_error", delivery.reason)
            assertFalse(h.settlement.toCompletableFuture().isDone)
            assertEquals(CostStatus.RESERVED, ledger.snapshot().requests.single().status)
            release.countDown()
            val result = h.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals(CostStatus.ESTIMATED, result.status)
            assertEquals(TokenUsage(200, 6, 5, 7), result.usage)
            assertEquals(1, received.size)
            assertEquals(1, shop.bodies.size)
            assertFalse(traces.all().toString().contains("fixture-text-must-not-appear-in-trace"))
        } finally {
            release.countDown(); shop.close()
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
        }
    }
}
