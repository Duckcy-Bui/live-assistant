package vn.live.assistant.phien

import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import vn.live.assistant.brain.BrainProfile
import vn.live.assistant.brain.BudgetLedger
import vn.live.assistant.brain.CostStatus
import vn.live.assistant.brain.END
import vn.live.assistant.brain.FakeShop
import vn.live.assistant.brain.FixtureExchange
import vn.live.assistant.brain.RunBudget
import vn.live.assistant.brain.START
import vn.live.assistant.brain.SendPhase
import vn.live.assistant.brain.ShopMessagesClient
import vn.live.assistant.brain.StreamJson
import vn.live.assistant.brain.TestClock
import vn.live.assistant.brain.TestLedgerStore
import vn.live.assistant.brain.emit
import vn.live.assistant.brain.fixtureRate
import vn.live.assistant.brain.headers
import vn.live.assistant.brain.textDelta
import vn.live.assistant.giong.GiaoChuTraLoi
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** NguonShop với ShopMessagesClient thật trên shop giả loopback (FakeShop của la-brain): không mạng, không key thật. */
private val LUOT = RunBudget("run-test", "300", "go-test")

class NguonShopTest {
    private val chinh = Executors.newSingleThreadExecutor { r -> Thread(r, "gia-luong-chinh") }
    private val nen = Executors.newSingleThreadExecutor()
    private val shops = mutableListOf<FakeShop>()
    private val suKien = CopyOnWriteArrayList<SuKien>()
    private val luongGiao = CopyOnWriteArrayList<String>()
    private val hoSo = BrainProfile("chung", "Chung", "Chỉ xem.", "STT_ONLY")
    private var khung: ByteArray? = null

    @After fun don() { shops.forEach { it.close() }; chinh.shutdownNow(); nen.shutdownNow() }

    private fun shop(h: (FixtureExchange) -> Unit) = FakeShop(h).also { shops += it }
    private fun nguon(chon: () -> BrainProfile = { hoSo }, taoClient: () -> ShopMessagesClient) = NguonShop(
        taoClient, BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { "sid1" },
        layKhung = { KhungGui(khung) }, chayNen = { nen.execute(it) }, chayChinh = { chinh.execute(it) }, bao = { suKien += it },
        layLuotThu = { LUOT }, layHoSo = chon)

    /** Ghi lại đúng thứ tự giao, và luồng gọi (phải là luồng chính giả). */
    private inner class Ghi : GiaoChuTraLoi {
        val ds = CopyOnWriteArrayList<String>()
        val xong = CountDownLatch(1)
        var daDoc: ((vn.live.assistant.giong.KetQuaDoc) -> Unit)? = null
        override fun khiDocXong(nhan: (vn.live.assistant.giong.KetQuaDoc) -> Unit) { daDoc = nhan }
        fun baoDaDoc(chu: String) { daDoc!!(vn.live.assistant.giong.KetQuaDoc(false, 2, 1, "huy", null, null, chuDaDoc = chu)) }
        override fun onText(delta: String) { luongGiao += Thread.currentThread().name; ds += "text:$delta" }
        override fun onEnd() { luongGiao += Thread.currentThread().name; ds += "end"; xong.countDown() }
        override fun onError(ma: String) { luongGiao += Thread.currentThread().name; ds += "loi:$ma"; xong.countDown() }
    }
    private fun CountDownLatch.cho() = assertTrue(await(5, TimeUnit.SECONDS))
    private fun choTien(n: Int = 1) { val han = System.nanoTime() + 5_000_000_000; while (suKien.size < n) { check(System.nanoTime() < han); Thread.sleep(5) } }

    @Test fun promptChotDauPhienDoiCaiDatChiApDungPhienKeVaXoaLichSuCu() {
        var chosen = hoSo.copy(id = "code", systemPrompt = "CODE_FIXTURE")
        var reads = 0
        val s = shop { e -> e.headers(); e.emit(START); e.emit(textDelta("Đáp.")); e.emit(END) }
        val n = nguon(chon = { reads++; chosen }) { ShopMessagesClient({ "fixture-key" }, endpoint = s.url) }
        n.batDauPhien(); chosen = hoSo.copy(id = "viet-tai-lieu", systemPrompt = "DOC_FIXTURE")
        Ghi().also { n.hoi(1, "câu phiên cũ", it); it.xong.cho() }
        Ghi().also { n.hoi(2, "câu kế", it); it.xong.cho() }
        assertEquals(1, reads)
        for (body in s.bodies) assertEquals("CODE_FIXTURE", (StreamJson.parse(body) as Map<*, *>)["system"])
        CountDownLatch(1).also { done -> n.ketThucPhien { done.countDown() }; done.cho() }
        n.batDauPhien()
        Ghi().also { n.hoi(3, "câu phiên mới", it); it.xong.cho() }
        assertEquals(2, reads)
        assertEquals("DOC_FIXTURE", (StreamJson.parse(s.bodies.last()) as Map<*, *>)["system"])
        assertTrue(!s.bodies.last().contains("câu phiên cũ"))
        CountDownLatch(1).also { done -> n.ketThucPhien { done.countDown() }; done.cho() }
    }

    @Test fun hoSoLoiKhongDocKeyKhongGuiKhongGiuTien() {
        var keys = 0
        val s = shop { e -> e.headers(); e.emit(END) }
        val n = nguon(chon = { error("invalid profile fixture") }) { ShopMessagesClient({ keys++; "fixture-key" }, endpoint = s.url) }
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "fixture", g); g.xong.cho()
        assertEquals(listOf("loi:profile_unavailable"), g.ds)
        assertEquals(0, keys); assertTrue(s.bodies.isEmpty()); assertTrue(suKien.isEmpty())
        CountDownLatch(1).also { done -> n.ketThucPhien { done.countDown() }; done.cho() }
    }

    @Test fun chuTheoThuTuTrenLuongChinhRoiEndVaTien() {
        val s = shop { e -> e.headers(); e.emit(START); e.emit(textDelta("Xin ")); e.emit(textDelta("chào.")); e.emit(END) }
        val n = nguon { ShopMessagesClient({ "fixture-key" }, endpoint = s.url) }
        n.batDauPhien()
        val g = Ghi()
        n.hoi(1, "hỏi một", g)
        g.xong.cho()
        assertEquals(listOf("text:Xin ", "text:chào.", "end"), g.ds)
        assertTrue(luongGiao.all { it == "gia-luong-chinh" })
        choTien()
        val t = (suKien.single() as SuKien.TienLuot)
        assertEquals(1, t.luot)
        assertEquals(SendPhase.BODY_STARTED, t.tien.phase)
        // yêu cầu đúng cấu hình: Haiku 5.5, 240 token, id theo phiên-lượt, không ảnh khi không nhìn
        @Suppress("UNCHECKED_CAST") val body = StreamJson.parse(s.bodies.single()) as Map<String, Any?>
        assertEquals("claude-haiku-5-5", body["model"])
        assertTrue(s.bodies.single().replace(" ", "").contains("\"max_tokens\":240"))
        assertTrue(!s.bodies.single().contains("\"image\""))
        val xong = CountDownLatch(1); n.ketThucPhien { xong.countDown() }; xong.cho()
    }

    @Test fun lichSuLuotTruocDiKemLuotSau() {
        val s = shop { e -> e.headers(); e.emit(START); e.emit(textDelta("Đáp.")); e.emit(END) }
        val n = nguon { ShopMessagesClient({ "fixture-key" }, endpoint = s.url) }
        n.batDauPhien()
        Ghi().also { n.hoi(1, "câu một", it); it.xong.cho(); it.baoDaDoc("Đáp.") }
        Ghi().also { n.hoi(2, "câu hai", it); it.xong.cho() }
        assertTrue(s.bodies[1].contains("câu một") && s.bodies[1].contains("Đáp."))
    }

    @Test fun deliveryXongKhongTuGhiHistoryVaHuyChiGiuDoanDaDoc() {
        val s = shop { e -> e.headers(); e.emit(START); e.emit(textDelta("ĐÃ_ĐỌC. CHƯA_ĐỌC.")); e.emit(END) }
        val n = nguon { ShopMessagesClient({ "fixture-key" }, endpoint = s.url) }
        n.batDauPhien()
        val mot = Ghi(); n.hoi(1, "hỏi chưa nghe", mot); mot.xong.cho()
        val hai = Ghi(); n.hoi(2, "hỏi có nghe", hai); hai.xong.cho()
        assertTrue(!s.bodies[1].contains("hỏi chưa nghe"))
        mot.baoDaDoc("ĐÁP_MUỘN.") // lượt đã thay, không ghi vào history
        n.huy("barge_in")
        hai.baoDaDoc("ĐÃ_ĐỌC."); hai.baoDaDoc("KHÔNG_GHI_TRÙNG.")
        val ba = Ghi(); n.hoi(3, "hỏi kế", ba); ba.xong.cho()
        val body = s.bodies[2]
        assertTrue(body.contains("hỏi có nghe")); assertTrue(body.contains("ĐÃ_ĐỌC."))
        assertTrue(!body.contains("CHƯA_ĐỌC")); assertTrue(!body.contains("ĐÁP_MUỘN"))
        assertTrue(!body.contains("KHÔNG_GHI_TRÙNG"))
        choTien(3) // settle vẫn hoàn tất, không gắn tiền với ACK TTS
        CountDownLatch(1).also { done -> n.ketThucPhien { done.countDown() }; done.cho() }
    }

    @Test fun ackDocPhienCuCungSoLuotKhongVaoPhienMoi() {
        var sid = 0
        val s = shop { e -> e.headers(); e.emit(START); e.emit(textDelta("Đáp.")); e.emit(END) }
        val n = NguonShop({ ShopMessagesClient({ "fixture-key" }, endpoint = s.url) },
            BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { "sid-${sid++}" },
            layKhung = { null }, chayNen = { nen.execute(it) }, chayChinh = { chinh.execute(it) },
            bao = { suKien += it }, layLuotThu = { LUOT })
        n.batDauPhien()
        val cu = Ghi(); n.hoi(1, "hỏi cũ", cu); cu.xong.cho()
        CountDownLatch(1).also { done -> n.ketThucPhien { done.countDown() }; done.cho() }
        n.batDauPhien()
        val moi = Ghi(); n.hoi(1, "hỏi mới", moi); moi.xong.cho()
        cu.baoDaDoc("CHỮ_CŨ.")
        moi.baoDaDoc("") // không đoạn Xong thì không tạo cặp assistant rỗng
        val ke = Ghi(); n.hoi(2, "hỏi kế", ke); ke.xong.cho()
        assertTrue(!s.bodies.last().contains("CHỮ_CŨ"))
        assertTrue(!s.bodies.last().contains("hỏi cũ")); assertTrue(!s.bodies.last().contains("hỏi mới"))
        CountDownLatch(1).also { done -> n.ketThucPhien { done.countDown() }; done.cho() }
    }

    @Test fun chuaCoKeyLaKeyUnavailableChuaGui0d() {
        val s = shop { e -> e.headers(); e.emit(END) }
        val n = nguon { ShopMessagesClient({ throw IllegalStateException() }, endpoint = s.url) }
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "hỏi", g); g.xong.cho()
        assertEquals(listOf("loi:key_unavailable"), g.ds)
        choTien()
        val t = (suKien.single() as SuKien.TienLuot).tien
        assertEquals("Yêu cầu này chưa được gửi nên không phát sinh tiền.", CauLoiTraLoi.tien(t.phase, t.status, t.vnd))
        assertEquals(0, s.bodies.size)
    }

    @Test fun callbackPhienCuXepHangKhongVaoLichSuPhienMoi() {
        val hangChinh = java.util.concurrent.ConcurrentLinkedQueue<() -> Unit>()
        val daXep = CountDownLatch(3)                 // chữ, delivery, settlement của lượt cũ
        val s = shop { e -> e.headers(); e.emit(START); e.emit(textDelta("ĐÁP_CŨ.")); e.emit(END) }
        var sidHienTai = "phien-cu"
        val n = NguonShop({ ShopMessagesClient({ "fixture-key" }, endpoint = s.url) },
            BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { sidHienTai },
            layKhung = { null }, chayNen = { nen.execute(it) }, chayChinh = { hangChinh.add(it); daXep.countDown() },
            bao = { suKien += it }, layLuotThu = { LUOT })
        n.batDauPhien()
        n.hoi(1, "HỎI_CŨ", Ghi())
        daXep.cho()
        n.ketThucPhien {}
        sidHienTai = "phien-moi"
        n.batDauPhien()
        while (true) { (hangChinh.poll() ?: break).invoke() }     // callback cũ chạy SAU khi phiên mới bắt đầu
        n.hoi(1, "HỎI_MỚI", Ghi())
        val han = System.nanoTime() + 5_000_000_000
        while (s.bodies.size < 2) { check(System.nanoTime() < han); Thread.sleep(5) }
        assertTrue(!s.bodies[1].contains("HỎI_CŨ") && !s.bodies[1].contains("ĐÁP_CŨ"))
        assertTrue(s.bodies[1].contains("HỎI_MỚI"))
    }

    @Test fun chuaCoLuotThuThiKhongGuiKhongLayKhung() {
        var docKhung = 0
        val s = shop { e -> e.headers(); e.emit(END) }
        val n = NguonShop({ ShopMessagesClient({ "fixture-key" }, endpoint = s.url) },
            BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { "sid1" },
            layKhung = { docKhung++; null }, chayNen = { nen.execute(it) }, chayChinh = { chinh.execute(it) },
            bao = { suKien += it }, layLuotThu = { null })
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "hỏi", g); g.xong.cho()
        assertEquals(listOf("loi:chua_co_luot_thu"), g.ds)
        assertEquals(0, docKhung); assertEquals(0, s.bodies.size)
        Thread.sleep(50); assertEquals(0, suKien.size)               // không giữ chỗ, không dòng tiền
    }

    @Test fun tranLuotChayKhongDuThiBudgetDeniedLyDoGoChuaGui() {
        val s = shop { e -> e.headers(); e.emit(END) }
        val n = NguonShop({ ShopMessagesClient({ "fixture-key" }, endpoint = s.url) },
            BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { "sid1" },
            layKhung = { null }, chayNen = { nen.execute(it) }, chayChinh = { chinh.execute(it) },
            bao = { suKien += it }, layLuotThu = { RunBudget("run-nho", "0.0001", "go-test") })
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "hỏi", g); g.xong.cho()
        assertEquals(listOf("loi:budget_denied"), g.ds)
        assertEquals(0, s.bodies.size)
        assertEquals("Quỹ còn lại không đủ cho câu trả lời mới. Phiên vẫn bật.", CauLoiTraLoi.cau("budget_denied", true))
    }

    /** QA P2 d1820e2: producer đổi khung xen giữa lúc lấy ảnh và lúc ghi nhật ký. Ảnh gửi đi và dòng nhật ký phải nói về
     *  CÙNG một khung (lấy từ một snapshot), không phải ảnh A + mô tả khung B. */
    @Test fun anhGuiVaNhatKyCungMotKhungKhiKhungDoiXenGiua() {
        // JPEG tối thiểu đủ qua Pricing.jpegDimensions (SOI, COM phân biệt A/B, SOF0 64×36, EOI); test JVM không có AWT
        fun jpeg(nhan: Char) = byteArrayOf(0xFF.toByte(), 0xD8.toByte(), 0xFF.toByte(), 0xFE.toByte(), 0, 3, nhan.code.toByte(),
            0xFF.toByte(), 0xC0.toByte(), 0, 11, 8, 0, 36, 0, 64, 1, 1, 0x11, 0, 0xFF.toByte(), 0xD9.toByte())
        val a = vn.live.assistant.chup.KhungChup(jpeg('A'), 1000, 1)
        val b = vn.live.assistant.chup.KhungChup(jpeg('B'), 2000, 2)
        val hienTai = java.util.concurrent.atomic.AtomicReference(a)
        val nk = CopyOnWriteArrayList<String>()
        val s = shop { e -> e.headers(); e.emit(START); e.emit(textDelta("ok.")); e.emit(END) }
        val n = NguonShop({ ShopMessagesClient({ "fixture-key" }, endpoint = s.url) },
            BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { "sid1" },
            layKhung = {
                val k = hienTai.get()                 // snapshot
                hienTai.set(b)                        // producer đổi khung ngay sau khi đã lấy
                KhungGui(k.jpeg, "seq=${k.seq}")
            },
            chayNen = { nen.execute(it) }, chayChinh = { chinh.execute(it) }, bao = { suKien += it },
            nhatKy = { nk += it }, layLuotThu = { LUOT }, dongHo = { 4242L })
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "hỏi", g); g.xong.cho()
        val dong = nk.single { it.startsWith("khung luot=1") }
        assertTrue(dong, dong.contains("co_anh=true") && dong.contains("seq=1"))
        assertTrue(dong, dong.startsWith("khung luot=1 yeu_cau=sid1-1 gui_ms=4242 "))     // A4: ghép request + mốc gửi
        val b64 = java.util.Base64.getEncoder().encodeToString(a.jpeg)
        assertTrue("ảnh gửi phải là khung seq=1", s.bodies.single().contains(b64))
        assertTrue(!s.bodies.single().contains(java.util.Base64.getEncoder().encodeToString(b.jpeg)))
    }

    @Test fun khungKhongHopLeBiTuChoiTruocKhiGiuCho() {
        khung = byteArrayOf(1, 2, 3)
        val s = shop { e -> e.headers(); e.emit(END) }
        val n = nguon { ShopMessagesClient({ "fixture-key" }, endpoint = s.url) }
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "hỏi", g); g.xong.cho()
        assertEquals(listOf("loi:invalid_frame"), g.ds)
        Thread.sleep(50)
        assertEquals(0, suKien.size)          // StartRejected: không có dòng tiền
    }

    @Test fun huyTruocKhiTacVuNenChayThiKhongLayKhungKhongGui() {
        val hang = mutableListOf<() -> Unit>()
        var docKhung = 0
        val s = shop { e -> e.headers(); e.emit(END) }
        val n = NguonShop({ ShopMessagesClient({ "fixture-key" }, endpoint = s.url) },
            BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { "sid1" },
            layKhung = { docKhung++; null }, chayNen = { hang += it }, chayChinh = { chinh.execute(it) }, bao = { suKien += it },
            layLuotThu = { LUOT })
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "hỏi", g)
        n.huy("huy")
        hang.removeAt(0).invoke()
        g.xong.cho()
        assertEquals(listOf("loi:huy"), g.ds)
        assertEquals(0, docKhung)
        assertEquals(0, s.bodies.size)
    }

    @Test fun loiBatNgoOLuongNenVanKetThucLuot() {
        val s = shop { e -> e.headers(); e.emit(END) }
        val n = NguonShop({ ShopMessagesClient({ "fixture-key" }, endpoint = s.url) },
            BudgetLedger(TestLedgerStore(), TestClock()), hoSo, fixtureRate, maPhien = { "sid1" },
            layKhung = { throw IllegalStateException("hỏng") }, chayNen = { nen.execute(it) }, chayChinh = { chinh.execute(it) },
            bao = { suKien += it }, layLuotThu = { LUOT })
        n.batDauPhien()
        val g = Ghi(); n.hoi(1, "hỏi", g); g.xong.cho()
        assertEquals(listOf("loi:runtime_error"), g.ds)
        assertEquals("App gặp lỗi khi xử lý yêu cầu này. Nhờ team kiểm tra bản thử.", CauLoiTraLoi.cau("runtime_error", true))
        assertEquals(0, s.bodies.size)
    }

    @Test fun huySauKhiDaGuiThiBoChuMuonVaVanDocNotUsage() {
        val cho = CountDownLatch(1)
        val s = shop { e -> cho.await(5, TimeUnit.SECONDS); e.headers(); e.emit(START); e.emit(textDelta("muộn")); e.emit(END) }
        val n = nguon { ShopMessagesClient({ "fixture-key" }, endpoint = s.url) }
        n.batDauPhien()
        val g = Ghi()
        n.hoi(1, "hỏi", g)
        s.arrived.await(5, TimeUnit.SECONDS)      // yêu cầu đã tới shop
        n.huy("huy")
        cho.countDown()
        g.xong.cho()
        assertEquals(listOf("loi:huy"), g.ds)    // DieuPhien đã huy() DocTheoDoan nên onError này bị bỏ
        choTien()
        val t = (suKien.single() as SuKien.TienLuot).tien
        assertTrue(t.status == CostStatus.ESTIMATED || t.status == CostStatus.FINAL || t.status == CostStatus.UNKNOWN)
    }

    @Test fun ketThucPhienChoShutdownXongMoiBao() {
        val cho = CountDownLatch(1)
        val s = shop { e -> e.headers(); e.emit(START); cho.await(5, TimeUnit.SECONDS); e.emit(END) }
        val n = nguon { ShopMessagesClient({ "fixture-key" }, endpoint = s.url) }
        n.batDauPhien()
        n.hoi(1, "hỏi", Ghi())
        s.arrived.await(5, TimeUnit.SECONDS)
        val xong = CountDownLatch(1)
        n.ketThucPhien { xong.countDown() }
        assertEquals(false, xong.await(200, TimeUnit.MILLISECONDS))   // còn đọc nốt usage
        cho.countDown()
        xong.cho()
        // sau khi dừng phiên, câu hỏi mới không gửi
        val g = Ghi(); n.hoi(2, "hỏi", g); g.xong.cho()
        assertEquals(listOf("loi:client_closed"), g.ds)
    }
}
