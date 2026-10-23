package vn.live.assistant.phien

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.brain.*
import vn.live.assistant.giong.GiaoChuTraLoi
import java.util.concurrent.ConcurrentLinkedQueue
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class QaNguonShopEpochTest {
    @Test fun completedOldTurnQueuedForMainCannotEnterNewSessionHistory() {
        val postedOld = CountDownLatch(3) // text, delivery, settlement của một câu.
        val secondRequest = CountDownLatch(1)
        val requestCount = AtomicInteger()
        val main = ConcurrentLinkedQueue<() -> Unit>()
        val background = Executors.newSingleThreadExecutor()
        val clients = CopyOnWriteArrayList<ShopMessagesClient>()
        val shop = FakeShop { e ->
            e.headers(); e.emit(START + textDelta("OLD_ASSISTANT_SENTINEL.") + END)
            if (requestCount.incrementAndGet() == 2) secondRequest.countDown()
        }
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        var sid = "qa-old-session"
        val source = NguonShop(
            taoClient = { ShopMessagesClient({ "fixture-only-not-a-key" }, timer = ManualStreamTimer(),
                endpoint = shop.url).also { clients += it } },
            ledger = ledger, hoSo = BrainProfile("chung", "Chung", "Chỉ xem.", "STT"),
            gia = fixtureRate, maPhien = { sid }, layKhung = { null },
            chayNen = { background.execute(it) },
            chayChinh = { main.add(it); postedOld.countDown() }, bao = {},
        )
        val recipient = object : GiaoChuTraLoi {
            override fun onText(delta: String) {}
            override fun onEnd() {}
            override fun onError(ma: String) {}
        }
        try {
            source.batDauPhien()
            source.hoi(1, "OLD_USER_SENTINEL", recipient)
            assertTrue(postedOld.await(5, TimeUnit.SECONDS))
            // Callback hoàn tất cũ đã xếp hàng, UI chưa xử lý. Người dùng dừng rồi mở phiên mới.
            source.ketThucPhien {}
            sid = "qa-new-session"
            source.batDauPhien()
            while (true) { val next = main.poll() ?: break; next() }
            source.hoi(2, "NEW_USER_SENTINEL", recipient)
            assertTrue(secondRequest.await(5, TimeUnit.SECONDS))
            assertEquals(2, shop.bodies.size)
            val sent = shop.bodies[1]
            assertFalse("Callback phiên cũ không được thêm lời cũ vào prompt phiên mới", sent.contains("OLD_USER_SENTINEL"))
            assertFalse(sent.contains("OLD_ASSISTANT_SENTINEL"))
        } finally {
            clients.forEach { it.shutdown() }
            shop.close()
            clients.forEach { runCatching { it.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) } }
            background.shutdownNow()
        }
    }
}
