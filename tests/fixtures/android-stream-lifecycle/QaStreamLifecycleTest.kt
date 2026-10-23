package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/** Transport giả cố ý không chịu disconnect; không mở socket thật. */
class QaStreamLifecycleTest {
    @Test fun unknownIsTerminalButShutdownStillWaitsForTransportAndCannotBeCancelledByUi() {
        val finish = CountDownLatch(1)
        val first = CountDownLatch(1)
        val timer = ManualStreamTimer()
        val events = TraceRows()
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val url = URL("http://127.0.0.1:17171/v1/messages")
        val connection = object : HttpURLConnection(url) {
            override fun connect() {}
            override fun disconnect() {} // Mô phỏng transport chưa chịu dừng.
            override fun usingProxy() = false
            override fun getOutputStream() = ByteArrayOutputStream()
            override fun getResponseCode() = 200
            override fun getContentType() = "text/event-stream"
            override fun getInputStream() = object : InputStream() {
                var stage = 0
                override fun read(): Int = error("Fixture chỉ dùng read(byte[])")
                override fun read(b: ByteArray, off: Int, len: Int): Int {
                    val raw = when (stage++) {
                        0 -> (START + textDelta("Đầu.")).toByteArray()
                        1 -> { finish.awaitFixture(); END.toByteArray() }
                        else -> return -1
                    }
                    check(raw.size <= len); raw.copyInto(b, off); return raw.size
                }
                override fun close() {} // Không giả EOF khi close được gọi.
            }
        }
        val client = ShopMessagesClient({ "fixture-only-not-a-key" },
            policy = StreamPolicy(drainMs = 1000), timer = timer, endpoint = url, trace = events::add)
        client.openConnection = { connection }
        try {
            val h = client.start(call("qa-terminal-unknown"), gate(ledger)) { first.countDown() }
            first.awaitFixture()
            val reserved = ledger.snapshot().dayVnd
            h.stopDelivery(); timer.advance(1000)
            val result = h.settlement.toCompletableFuture().get(2, TimeUnit.SECONDS)
            assertEquals(CostStatus.UNKNOWN, result.status)
            assertEquals(reserved, ledger.snapshot().dayVnd)
            assertEquals(CostStatus.UNKNOWN, ledger.snapshot().requests.single().status)
            val publicShutdown = client.shutdown().toCompletableFuture()
            assertFalse(publicShutdown.isDone)
            publicShutdown.cancel(true)
            val observedShutdown = client.shutdown().toCompletableFuture()
            assertFalse("Huỷ bản sao không hoàn tất cổng transport", observedShutdown.isDone)
            finish.countDown(); observedShutdown.get(5, TimeUnit.SECONDS)
            assertEquals("EOF muộn không được settle usage đè unknown", CostStatus.UNKNOWN,
                ledger.snapshot().requests.single().status)
            assertEquals(reserved, ledger.snapshot().dayVnd)
            assertEquals(1, events.all().count { it["type"] == "attempt_end" && it["request_id"] == "qa-terminal-unknown" })
        } finally {
            finish.countDown()
            runCatching { client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) }
        }
    }
}
