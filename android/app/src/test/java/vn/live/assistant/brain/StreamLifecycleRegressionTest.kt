package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/** Hồi quy theo 4 probe QA 98f2eb9, mở rộng watermark/future và EOF muộn. Chỉ loopback. */
class StreamLifecycleRegressionTest {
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
            h.delivery.toCompletableFuture().obtrudeValue(DeliveryResult(true, null))
            client.shutdown().toCompletableFuture().cancel(true)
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
        val first = CountDownLatch(1)
        val timer = ManualStreamTimer()
        val traces = TraceRows()
        val url = URL("http://127.0.0.1:17171/v1/messages") // Không socket thật.
        val connection = HeldReadConnection(url)
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val client = ShopMessagesClient({ "fixture-only-not-a-key" },
            policy = StreamPolicy(drainMs = 1000), timer = timer, endpoint = url, trace = traces::add)
        client.openConnection = { connection }
        try {
            val h = client.start(call("qa-forced-drain"), gate(ledger)) { first.countDown() }
            first.awaitFixture()
            connection.readBlocked.awaitFixture() // Callback chữ không chứng minh đang mắc read.
            val reserved = ledger.snapshot().dayVnd
            h.stopDelivery()
            timer.advance(1000)
            val result = h.settlement.toCompletableFuture().get(2, TimeUnit.SECONDS)
            assertEquals(CostStatus.UNKNOWN, result.status)
            assertEquals(Money.text(reserved), result.vnd)
            connection.disconnectCalled.awaitFixture()
            assertEquals(1L, connection.release.count) // disconnect/close fixture không giả EOF.
            assertTrue(traces.all().none { it["type"] == "transport_end" })
            val shutdown = client.shutdown().toCompletableFuture()
            assertFalse("Transport còn mắc thật thì shutdown phải chờ", shutdown.isDone)
            connection.release.countDown()
            shutdown.get(5, TimeUnit.SECONDS)
            assertEquals(CostStatus.UNKNOWN, ledger.snapshot().requests.single().status)
            assertEquals(reserved, ledger.snapshot().dayVnd)
            assertEquals(1, traces.all().count { it["type"] == "attempt_end" })
            assertEquals(1, traces.all().count { it["type"] == "transport_end" })
        } finally {
            connection.release.countDown()
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
        }
    }

    /** Counterexample của assert cũ: disconnect có thể nhả read mà server chưa gửi EOF. */
    @Test fun disconnectedTransportMayFinishBeforeServerEofWithoutChangingUnknown() {
        val timer = ManualStreamTimer()
        val traces = TraceRows()
        val url = URL("http://127.0.0.1:17171/v1/messages")
        val connection = HeldReadConnection(url, disconnectEndsRead = true)
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val client = ShopMessagesClient({ "fixture" }, policy = StreamPolicy(drainMs = 1000),
            timer = timer, endpoint = url, trace = traces::add)
        client.openConnection = { connection }
        try {
            val h = client.start(call("closed-on-disconnect"), gate(ledger)) {}
            connection.readBlocked.awaitFixture()
            val reserved = ledger.snapshot().dayVnd
            h.stopDelivery(); timer.advance(1000)
            val settlement = h.settlement.toCompletableFuture().get(2, TimeUnit.SECONDS)
            assertEquals(CostStatus.UNKNOWN, settlement.status)
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals(1L, connection.release.count) // Nguồn/server chưa nhả usage/EOF.
            assertEquals(1, traces.all().count { it["type"] == "transport_end" })
            assertEquals(1, traces.all().count { it["type"] == "attempt_end" })
            assertEquals(CostStatus.UNKNOWN, ledger.snapshot().requests.single().status)
            assertEquals(reserved, ledger.snapshot().dayVnd)
            assertTrue(client.shutdown().toCompletableFuture().isDone) // Assert cũ sẽ FAIL tất định.
        } finally {
            connection.release.countDown()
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

    @Test fun usageWatermarkOnlyMovesWithExplicitOutputCount() {
        val stop = "data: {\"type\":\"message_stop\"}\n\n"
        val empty = "data: {\"type\":\"message_delta\",\"usage\":{}}\n\n"
        val output = "data: {\"type\":\"message_delta\",\"usage\":{\"output_tokens\":6}}\n\n"
        val zero = "data: {\"type\":\"message_delta\",\"usage\":{\"output_tokens\":0}}\n\n"
        val initial = textDelta("Ban đầu")
        val tail = "phần thêm có dấu tiếng Việt"
        for ((suffix, expected, basis) in listOf(
            Triple(empty + stop, ("Ban đầu".toByteArray().size + 2L) / 3, "stream_utf8_div3"),
            Triple(output + textDelta(tail) + empty + stop, 6L + (tail.toByteArray().size + 2L) / 3, "usage_plus_stream_utf8_div3"),
            Triple(zero + stop, ("Ban đầu".toByteArray().size + 2L) / 3, "stream_utf8_div3"),
            Triple(output + empty + stop, 6L, "usage"))) {
            FakeShop { e -> e.headers(); e.emit(START + initial + suffix) }.use { shop ->
                val ledger = BudgetLedger(TestLedgerStore(), TestClock())
                val client = ShopMessagesClient({ "fixture" }, timer = ManualStreamTimer(), endpoint = shop.url)
                try {
                    val r = client.start(call(), gate(ledger)) {}.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
                    assertEquals(CostStatus.ESTIMATED, r.status)
                    assertEquals(expected, r.usage!!.output)
                    assertEquals(basis, r.outputBasis)
                } finally { client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) }
            }
        }
    }

    @Test fun publicFutureTimeoutDoesNotAffectPrivateSettlement() {
        val release = CountDownLatch(1)
        val first = CountDownLatch(1)
        FakeShop { e -> e.headers(); e.emit(START + textDelta("Chữ.")); release.awaitFixture(); e.emit(END) }.use { shop ->
            val ledger = BudgetLedger(TestLedgerStore(), TestClock())
            val client = ShopMessagesClient({ "fixture" }, timer = ManualStreamTimer(), endpoint = shop.url)
            try {
                val h = client.start(call(), gate(ledger)) { first.countDown() }
                first.awaitFixture()
                // Android bootclasspath chưa có orTimeout; completeExceptionally có cùng tác động lên future ngoài.
                h.settlement.toCompletableFuture().completeExceptionally(java.util.concurrent.TimeoutException())
                val shutdown = client.shutdown().toCompletableFuture()
                assertFalse(shutdown.isDone)
                assertEquals(CostStatus.RESERVED, ledger.snapshot().requests.single().status)
                release.countDown(); shutdown.get(5, TimeUnit.SECONDS)
                assertEquals(CostStatus.ESTIMATED, ledger.snapshot().requests.single().status)
            } finally { release.countDown(); client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) }
        }
    }

    /** Có chữ chưa chứng minh worker đang read: chờ riêng readBlocked trước khi ép drain. */
    private class HeldReadConnection(url: URL, private val disconnectEndsRead: Boolean = false) : HttpURLConnection(url) {
        val readBlocked = CountDownLatch(1)
        val disconnectCalled = CountDownLatch(1)
        val release = CountDownLatch(1)
        val body = ByteArrayOutputStream()
        private val disconnectedRead = CountDownLatch(1)
        override fun connect() {}
        override fun disconnect() {
            disconnectCalled.countDown()
            if (disconnectEndsRead) disconnectedRead.countDown()
        } // Mặc định KHÔNG giải phóng read; ca riêng mô phỏng socket chịu đóng.
        override fun usingProxy() = false
        override fun getOutputStream() = body
        override fun getResponseCode() = 200
        override fun getContentType() = "text/event-stream"
        override fun getInputStream() = object : InputStream() {
            var stage = 0
            override fun read(): Int = error("Fixture chỉ đọc theo mảng byte")
            override fun read(b: ByteArray, off: Int, len: Int): Int {
                val raw = when (stage++) {
                    0 -> (START + textDelta("Đầu.")).toByteArray(Charsets.UTF_8)
                    1 -> {
                        readBlocked.countDown()
                        if (disconnectEndsRead) {
                            disconnectedRead.awaitFixture()
                            throw java.io.IOException("fixture_transport_closed")
                        }
                        release.awaitFixture()
                        END.toByteArray(Charsets.UTF_8)
                    }
                    else -> return -1
                }
                check(raw.size <= len)
                raw.copyInto(b, off)
                return raw.size
            }
            override fun close() {} // Không giả EOF khi client đóng stream.
        }
    }

    @Test fun forcedButStillReadingTransportsKeepTheirAdmissionBound() {
        val timer = ManualStreamTimer()
        val url = URL("http://127.0.0.1:17171/v1/messages") // Chỉ danh tính fixture, không mở socket.
        val connections = CopyOnWriteArrayList<HeldReadConnection>()
        val traces = TraceRows()
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val client = ShopMessagesClient({ "fixture" }, policy = StreamPolicy(drainMs = 1000),
            timer = timer, endpoint = url, trace = traces::add)
        client.openConnection = { HeldReadConnection(it).also { c -> connections.add(c) } }
        try {
            repeat(4) { i ->
                val first = CountDownLatch(1)
                val h = client.start(call("stalled$i"), gate(ledger, "stalled$i")) { first.countDown() }
                first.awaitFixture()
                val connection = connections[i]
                connection.readBlocked.awaitFixture() // Worker đã qua callback và mắc trong read.
                h.stopDelivery(); timer.advance(1000)
                assertEquals(CostStatus.UNKNOWN, h.settlement.toCompletableFuture().get(2, TimeUnit.SECONDS).status)
                connection.disconnectCalled.awaitFixture()
                assertEquals(1L, connection.release.count)
            }
            assertTrue(traces.all().none { it["type"] == "transport_end" })
            val denied = assertThrows(StartRejected::class.java) { client.start(call("fifth"), gate(ledger)) {} }
            assertEquals(StartCode.TRANSPORT_STALLED, denied.code)
            assertEquals(4, ledger.snapshot().requests.size)
            assertEquals(4, connections.size)
            assertTrue(connections.all { it.body.size() > 0 })
        } finally {
            connections.forEach { it.release.countDown() }
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
        }
        assertTrue(ledger.snapshot().requests.all { it.status == CostStatus.UNKNOWN })
        assertEquals(4, traces.all().count { it["type"] == "attempt_end" })
        assertEquals(4, traces.all().count { it["type"] == "transport_end" })
    }
}
