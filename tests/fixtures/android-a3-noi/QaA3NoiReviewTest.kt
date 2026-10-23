package vn.live.assistant.phien

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.brain.*
import vn.live.assistant.giong.*
import java.net.URL
import java.util.concurrent.ConcurrentLinkedQueue
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class QaA3NoiReviewTest {
    @Test fun noFirstAudioAtTwelveSecondsMustStopDeliveryAndReportTimeout() {
        val timer = HenGioGia()
        val player = MayDocGia()
        var recipient: GiaoChuTraLoi? = null
        val cancelled = mutableListOf<String>()
        val source = object : NguonTraLoi {
            override fun hoi(luot: Int, cau: String, giao: GiaoChuTraLoi) { recipient = giao }
            override fun huy(lyDo: String) { cancelled += lyDo }
        }
        val coordinator = DieuPhien(player, source, { timer.bayGio }, BoNhanDangGia(), timer,
            khoa = KhoaNhanDang())
        coordinator.gui(SuKien.GiongDoc(true))
        coordinator.gui(SuKien.BatDau)
        coordinator.gui(SuKien.CauHoi("Câu hỏi giả"))
        recipient!!.onText("Câu trả lời đủ để xếp vào hàng đọc. ")
        assertTrue(player.doan.isNotEmpty())
        // Máy đọc không gửi CoAm: có chữ không phải bằng chứng đã phát âm.
        timer.chay(12_001)
        assertFalse("L-25: 12s từ chốt lượt chưa âm phải kết thúc giao", coordinator.tt.value.dangTraLoi)
        assertEquals("final_audio_timeout", coordinator.tt.value.loiTraLoi)
        assertTrue(cancelled.contains("final_audio_timeout"))
        coordinator.gui(SuKien.DungPhien)
    }

    @Test fun cancelledBeforeBackgroundTaskDoesNotFetchFrameOrStartRequest() {
        val background = mutableListOf<() -> Unit>()
        val main = ConcurrentLinkedQueue<() -> Unit>()
        val frameReads = AtomicInteger()
        val keyReads = AtomicInteger()
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        // Nếu nhánh lỗi vẫn start client, key giả ném lỗi trước mọi connect.
        val client = ShopMessagesClient({ keyReads.incrementAndGet(); error("fixture-only-no-key") },
            timer = ManualStreamTimer(), endpoint = URL("http://127.0.0.1:17171/v1/messages"))
        val source = NguonShop({ client }, ledger, BrainProfile("chung", "Chung", "Chỉ xem.", "STT"),
            fixtureRate, { "qa-sid" }, { frameReads.incrementAndGet(); null },
            { background += it }, { main.add(it) }, {})
        val recipient = object : GiaoChuTraLoi {
            override fun onText(delta: String) {}
            override fun onEnd() {}
            override fun onError(ma: String) {}
        }
        try {
            source.batDauPhien()
            source.hoi(1, "Câu hỏi giả", recipient)
            assertEquals(1, background.size)
            source.huy("huy")
            background.removeAt(0).invoke()
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals("Hủy trước worker không được lấy ảnh hoặc start request", 0, frameReads.get())
            assertEquals(0, keyReads.get())
            assertTrue(ledger.snapshot().requests.isEmpty())
        } finally { runCatching { client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) } }
    }

    @Test fun previousShutdownCallbackCannotClearNewSessionDrainGate() {
        var starts = 0
        val stops = mutableListOf<() -> Unit>()
        val source = object : NguonTraLoi {
            override fun batDauPhien() { starts++ }
            override fun hoi(luot: Int, cau: String, giao: GiaoChuTraLoi) {}
            override fun huy(lyDo: String) {}
            override fun ketThucPhien(xong: () -> Unit) { stops += xong }
        }
        val timer = HenGioGia()
        val coordinator = DieuPhien(MayDocGia(), source, { 0L }, BoNhanDangGia(), timer,
            khoa = KhoaNhanDang())
        coordinator.gui(SuKien.BatDau)
        coordinator.gui(SuKien.DungPhien)
        assertTrue(coordinator.tt.value.donDep)
        val oldDone = stops.single()
        coordinator.gui(SuKien.BatDau)
        if (starts == 1) {
            // Chặn khởi động lại khi đang dọn cũng là xử lý hợp lệ.
            assertEquals(Phien.DA_DUNG, coordinator.tt.value.phien)
            assertTrue(coordinator.tt.value.donDep)
            oldDone()
        } else {
            coordinator.gui(SuKien.DungPhien)
            assertEquals(2, stops.size)
            oldDone()
            assertTrue("Closure phiên cũ không được báo phiên mới đã dọn xong", coordinator.tt.value.donDep)
            stops.last().invoke()
            assertFalse(coordinator.tt.value.donDep)
        }
    }
}
