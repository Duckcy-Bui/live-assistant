package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.concurrent.CompletableFuture
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

/** Lead 23:59: DocTheoDoan nhận chữ trả lời theo từng delta (như SpeechStream máy tính) qua GiaoChuTraLoi. */
class DocTheoDongTest {
    private var gio = 0L
    private val kq = mutableListOf<KetQuaDoc>()
    private val traLoi = "Bạn mở file README trước nhé, rồi chạy lệnh npm install. Sau đó kiểm tra PATH đã có node chưa? " +
        "Nếu chưa thì thêm vào, xong mở lại terminal.\nCuối cùng chạy npm test"     // câu cuối không dấu: chỉ ra khi end

    /** Kỳ vọng: CatCau nhận đúng các delta đó (CatCau đã đối chiếu Python 1284 ca). Delta nhỏ cắt sớm ở dấu phẩy đầu
     *  (first_clause) khác với đưa cả câu một lần — giống SpeechStream máy tính, nên không so với cả câu. */
    private fun doanTheoDelta(n: Int): List<String> {
        val c = CatCau()
        val ra = mutableListOf<String>()
        for (i in traLoi.indices step n) ra += c.feed(traLoi.substring(i, minOf(i + n, traLoi.length)))
        return (ra + c.flush()).map { lamSachDeDoc(it) }.filter { it.isNotEmpty() }
    }

    @Test
    fun deltaDocNgayKhiCoCauVaDongKhiEnd() {
        for (n in listOf(1, 2, 3, 7, traLoi.length)) {
            val mong = doanTheoDelta(n)
            assertTrue(mong.size >= 4)
            val may = MayDocGia()
            val d: GiaoChuTraLoi = DocTheoDoan(1, may, { gio }) { kq += it }
            val cuoiCauDau = traLoi.indexOf(". ") + 1
            var i = 0
            while (i < traLoi.length) {
                d.onText(traLoi.substring(i, minOf(i + n, traLoi.length)))
                i += n
                // đoạn đầu được giao ngay khi có câu, trước khi hết chữ (không chờ end)
                if (i >= cuoiCauDau && i < traLoi.length) assertTrue("n=$n i=$i", may.doan.isNotEmpty())
            }
            assertEquals("n=$n: chưa end thì câu cuối không dấu chưa giao", mong.dropLast(1), may.doan.map { it.second })
            d.onEnd()
            assertEquals("n=$n", mong, may.doan.map { it.second })
            assertEquals("Cuối cùng chạy npm test", may.doan.last().second)
            assertEquals((0 until mong.size).map { "1-$it" }, may.doan.map { it.first })
        }
        // delta nhỏ: đoạn đầu cắt ở dấu phẩy đầu (first_clause) như SpeechStream máy tính
        assertEquals("Bạn mở file README trước nhé,", doanTheoDelta(3).first())
    }

    @Test
    fun huyGiuaChungBoChuConLaiVaDeltaMuon() {
        val may = MayDocGia()
        val d = DocTheoDoan(2, may, { gio }) { kq += it }
        d.onText("Câu một xong rồi. Câu hai đang")
        assertEquals(1, may.doan.size)
        d.huy()
        assertEquals(1, may.dung)
        d.onText(" dở dang. Câu ba."); d.onEnd(); d.onError("first_text_timeout")
        may.ban(SuKienDoc.Xong("2-0"))
        assertEquals("không giao thêm sau huy", 1, may.doan.size)
        assertEquals("huy", kq.single().lyDo)
    }

    @Test
    fun brainLoiGiuaChungDungDocNhuSpeechCancelError() {
        val may = MayDocGia()
        val d = DocTheoDoan(3, may, { gio }) { kq += it }
        gio = 120; d.onText("Câu đầu đã đủ. Câu sau")
        d.onError("total_after_text_timeout")
        assertEquals(1, may.dung)
        assertEquals(KetQuaDoc(false, 1, 0, "loi:tra_loi_total_after_text_timeout", 120L, null, 120L), kq.single())
        d.onText(" muộn."); d.onEnd()
        assertEquals(1, may.doan.size); assertEquals(1, kq.size)
    }

    @Test
    fun loiSauEndBiBoQuaVaTraLoiRong() {
        val may = MayDocGia()
        val d = DocTheoDoan(4, may, { gio }) { kq += it }
        d.onText("Xong."); d.onEnd(); d.onError("muon")
        may.ban(SuKienDoc.Xong("4-0"))
        assertEquals(true, kq.single().hoanThanh)
        val may2 = MayDocGia()
        val d2 = DocTheoDoan(5, may2, { gio }) { kq += it }
        d2.onText(""); d2.onText("  "); d2.onEnd()
        assertEquals(KetQuaDoc(true, 0, 0, null, null, null, null), kq.last())
    }

    @Test
    fun hetGiaoTheoDeliveryResult() {
        for ((vao, ra) in listOf(Triple(true, null, null) to null,
                                 Triple(false, "first_text_timeout", null) to "loi:tra_loi_first_text_timeout",
                                 Triple(null, null, RuntimeException("bí mật")) to "loi:tra_loi_ngoai_le",
                                 Triple(false, null, null) to "loi:tra_loi_khong_ro")) {
            val may = MayDocGia(); val ds = mutableListOf<KetQuaDoc>()
            val d = DocTheoDoan(6, may, { gio }) { ds += it }
            d.onText("Một câu.")
            d.hetGiao(vao.first, vao.second, vao.third)
            if (ra == null) may.ban(SuKienDoc.Xong("6-0"))
            assertEquals("$vao", ra, ds.single().lyDo)
        }
    }

    @Test
    fun luotCuKetThucMuonKhongGoNgheCuaLuotMoi() {
        val may = MayDocGia()
        val cu = DocTheoDoan(7, may, { gio }) { kq += it }
        cu.onText("Lượt cũ.")
        val moi = DocTheoDoan(8, may, { gio }) { kq += it }     // gắn nghe mới (caller lẽ ra huy cũ trước)
        cu.huy()
        moi.onText("Lượt mới."); moi.onEnd()
        may.ban(SuKienDoc.Xong("8-0"))
        assertEquals(listOf("huy", null), kq.map { it.lyDo })
        assertEquals(true, kq.last().hoanThanh)
    }

    @Test
    fun giaoQuaTuLuongKhacChayTrenLuongChinhTheoThuTu() {
        // client brain gọi onText trên worker; giaoQua đẩy về "luồng chính" (ở đây: hàng đợi test rút trên luồng JUnit)
        val hang = LinkedBlockingQueue<() -> Unit>()
        val may = MayDocGia()
        val luongChinh = Thread.currentThread()
        val luong = mutableSetOf<Thread>()
        val d = DocTheoDoan(9, object : MayDoc by may {
            override fun doc(id: String, doan: String) { luong += Thread.currentThread(); may.doc(id, doan) }
        }, { gio }) { kq += it }
        val g = d.giaoQua { hang.put(it) }
        val delivery = CompletableFuture<Pair<Boolean, String?>>()
        val worker = Thread {
            for (i in traLoi.indices step 5) g.onText(traLoi.substring(i, minOf(i + 5, traLoi.length)))
            delivery.complete(true to null)
        }
        delivery.whenComplete { r, e -> g.hetGiao(r?.first, r?.second, e) }
        worker.start(); worker.join(5000)
        assertEquals("chưa chạy gì trước khi luồng chính rút hàng", 0, may.doan.size)
        while (true) { val viec = hang.poll(100, TimeUnit.MILLISECONDS) ?: break; viec() }
        assertEquals(doanTheoDelta(5), may.doan.map { it.second })
        assertEquals(setOf(luongChinh), luong)
        may.doan.forEach { may.ban(SuKienDoc.Xong(it.first)) }
        assertEquals(true, kq.single().hoanThanh)
    }
}
