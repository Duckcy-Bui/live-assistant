package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.IOException
import java.io.OutputStream
import java.net.ConnectException
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.UnknownHostException
import java.net.URL
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import javax.net.ssl.SSLHandshakeException

class ConnectionBoundaryTest {
    private val fixtureUrl = URL("http://127.0.0.1:17171/v1/messages")
    private class Connection(url: URL, val connectFault: Exception? = null,
                             val outputFault: Exception? = null, val writeFault: Exception? = null,
                             val waitConnect: (() -> Unit)? = null) : HttpURLConnection(url) {
        val order = mutableListOf<String>(); var writes = 0
        override fun connect() { order += "connect"; waitConnect?.invoke(); connectFault?.let { throw it }; connected = true }
        override fun disconnect() { connected = false }
        override fun usingProxy() = false
        override fun getOutputStream(): OutputStream {
            order += "output"; check(connected); outputFault?.let { throw it }
            return object : OutputStream() {
                override fun write(b: Int) { writes++; writeFault?.let { throw it } }
                override fun write(b: ByteArray, off: Int, len: Int) { order += "write"; writes++; writeFault?.let { throw it } }
            }
        }
        override fun getResponseCode() = 200
        override fun getContentType() = "text/event-stream"
        override fun getInputStream() = ByteArrayInputStream((START + textDelta("Đủ.") + END).toByteArray())
    }
    @Test fun dnsRefusedPermissionTlsAndConnectTimeoutAreZeroBeforeBody() {
        val cases = listOf(UnknownHostException("fixture secret") to "dns_error",
            ConnectException("fixture secret") to "connect_error", SecurityException("fixture secret") to "permission_denied",
            SSLHandshakeException("fixture secret") to "tls_error", SocketTimeoutException("fixture secret") to "connect_timeout")
        for ((fault, code) in cases) {
            val l = BudgetLedger(TestLedgerStore(), TestClock()); val events = TraceRows()
            val c = Connection(fixtureUrl, connectFault = fault)
            ShopMessagesClient({ "fixture-only" }, timer = ManualStreamTimer(), endpoint = fixtureUrl, trace = events::add).use { client ->
                client.openConnection = { c }
                val h = client.start(call(), gate(l)) { fail("no text") }
                val r = h.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
                assertEquals(code, r.outcome); assertEquals(CostStatus.FINAL, r.status); assertEquals("0", r.vnd)
                assertEquals("not_sent", r.inputBasis); assertEquals(0, c.writes)
                assertEquals(SendPhase.NOT_SENT, r.sendPhase); assertTrue(r.reserved)
                assertEquals(listOf("connect"), c.order)
                assertEquals("0", Money.text(l.snapshot().dayVnd))
                assertTrue(events.all().none { it["type"] == "attempt_start" })
                assertFalse(events.all().toString().contains("fixture secret"))
            }
        }
    }
    @Test fun deferredTlsBeforeOutputWriteIsZeroButWriteErrorKeepsFullReserve() {
        for (beforeWrite in listOf(true, false)) {
            val l = BudgetLedger(TestLedgerStore(), TestClock())
            val c = Connection(fixtureUrl, outputFault = if (beforeWrite) SSLHandshakeException("fixture") else null,
                writeFault = if (beforeWrite) null else IOException("fixture partial body"))
            ShopMessagesClient({ "fixture" }, timer = ManualStreamTimer(), endpoint = fixtureUrl).use { client ->
                client.openConnection = { c }
                val r = client.start(call(), gate(l)) {}.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
                assertEquals(if (beforeWrite) CostStatus.FINAL else CostStatus.UNKNOWN, r.status)
                assertEquals(if (beforeWrite) SendPhase.NOT_SENT else SendPhase.BODY_STARTED, r.sendPhase)
                assertEquals(if (beforeWrite) "tls_error" else "network_error", r.outcome)
                if (beforeWrite) { assertEquals("0", r.vnd); assertEquals(0, c.writes) }
                else { assertTrue(Money.parse(r.vnd!!).signum() > 0); assertEquals(1, c.writes) }
                assertEquals(listOf("connect", "output") + if (beforeWrite) emptyList() else listOf("write"), c.order)
            }
        }
    }
    @Test fun stopWhileConnectingNeverWritesBodyAndTimerIsBounded() {
        for (timeout in listOf(false, true)) {
            val entered = CountDownLatch(1); val release = CountDownLatch(1); val timer = ManualStreamTimer()
            val l = BudgetLedger(TestLedgerStore(), TestClock())
            val c = Connection(fixtureUrl, waitConnect = { entered.countDown(); release.awaitFixture() })
            ShopMessagesClient({ "fixture" }, timer = timer, endpoint = fixtureUrl).use { client ->
                client.openConnection = { c }
                val h = client.start(call(), gate(l)) {}
                try {
                    entered.awaitFixture()
                    if (timeout) timer.advance(8000) else h.stopDelivery()
                    release.countDown()
                    val r = h.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
                    assertEquals(if (timeout) "connect_timeout" else "cancelled_before_send", r.outcome)
                    assertEquals(CostStatus.FINAL, r.status); assertEquals("0", r.vnd); assertEquals(0, c.writes)
                } finally { release.countDown() }
            }
        }
    }
    @Test fun successfulConnectionStartsBeforeBodyAndUsesUsage() {
        val l = BudgetLedger(TestLedgerStore(), TestClock()); val c = Connection(fixtureUrl)
        ShopMessagesClient({ "fixture" }, timer = ManualStreamTimer(), endpoint = fixtureUrl).use { client ->
            client.openConnection = { c }
            val r = client.start(call(), gate(l)) {}.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals(listOf("connect", "output", "write"), c.order); assertEquals(CostStatus.ESTIMATED, r.status)
        }
    }
    @Test fun completedEmptyReplyHasClosedDeliveryCodeButUsageStillSettles() {
        val l = BudgetLedger(TestLedgerStore(), TestClock())
        val connection = object : HttpURLConnection(fixtureUrl) {
            override fun connect() {}
            override fun disconnect() {}
            override fun usingProxy() = false
            override fun getOutputStream() = object : OutputStream() { override fun write(b: Int) {} }
            override fun getResponseCode() = 200
            override fun getContentType() = "text/event-stream"
            override fun getInputStream() = ByteArrayInputStream((START + END).toByteArray())
        }
        ShopMessagesClient({ "fixture" }, timer = ManualStreamTimer(), endpoint = fixtureUrl).use { client ->
            client.openConnection = { connection }
            val h = client.start(call(), gate(l)) { fail("empty") }
            val result = h.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals(CostStatus.ESTIMATED, result.status)
            assertEquals(SendPhase.BODY_STARTED, result.sendPhase)
            assertEquals(DeliveryResult(false, "empty_response"), h.delivery.toCompletableFuture().get())
        }
    }

    @Test fun startValidationHasClosedTypedCodesAndNeverReadsKey() {
        val l = BudgetLedger(TestLedgerStore(), TestClock()); val reads = AtomicInteger()
        ShopMessagesClient({ reads.incrementAndGet(); "fixture" }, timer = ManualStreamTimer(), endpoint = fixtureUrl).use { client ->
            val cases = listOf(call().copy(requestId = "") to StartCode.INVALID_REQUEST_ID,
                call().copy(history = List(9) { HistoryMessage("user", "x") }) to StartCode.INVALID_HISTORY,
                call().copy(model = "bad") to StartCode.INVALID_MODEL,
                call().copy(maxTokens = 0) to StartCode.INVALID_MAX_TOKENS,
                call().copy(image = byteArrayOf(1)) to StartCode.INVALID_FRAME,
                call().copy(rate = fixtureRate.copy(input = "NaN")) to StartCode.INVALID_PRICE,
                call().copy(text = "\uD800") to StartCode.INVALID_BODY)
            for ((request, code) in cases) {
                val error = assertThrows(StartRejected::class.java) { client.start(request, gate(l)) {} }
                assertEquals(code, error.code); assertEquals(code.wire, error.message)
            }
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals(StartCode.CLIENT_CLOSED, assertThrows(StartRejected::class.java) { client.start(call(), gate(l)) {} }.code)
            assertEquals(0, reads.get()); assertTrue(l.snapshot().requests.isEmpty())
        }
    }
}
