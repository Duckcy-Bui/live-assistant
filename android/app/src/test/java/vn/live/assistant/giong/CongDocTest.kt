package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Test

class CongDocTest {
    private val g = GiongChon("vi-vn-x-gft-local", "Giọng 2")
    private val gio = HenGioGia()

    @Test
    fun luotDauChoGiongSanSangRoiMoiDoc() {
        val may = MayDocGia()
        val tt = mutableListOf<TrangThaiGiong>()
        val c = CongDoc(may, gio, 5000) { tt += it }
        val kq = mutableListOf<KetQuaDoc>()
        val d = DocTheoDoan(1, c, { gio.bayGio }) { kq += it }
        d.feed("Câu một. Câu hai. ")
        assertEquals("chưa giao cho engine khi chưa sẵn sàng", 0, may.doan.size)
        gio.chay(4000)
        c.capNhat(TrangThaiGiong.SanSang(g))
        assertEquals(listOf("1-0" to "Câu một.", "1-1" to "Câu hai."), may.doan)
        assertEquals(TrangThaiGiong.SanSang(g), tt.last())
        gio.chay(10_000); assertEquals("hẹn chờ đã huỷ", 0, kq.size)
        d.end(); may.ban(SuKienDoc.Xong("1-0")); may.ban(SuKienDoc.Xong("1-1"))
        assertEquals(true, kq.single().hoanThanh)
        // đã sẵn sàng thì giao thẳng
        c.doc("2-0", "Câu ba."); assertEquals("2-0" to "Câu ba.", may.doan.last())
    }

    @Test
    fun quaHanChoThiBaoLoiKhongTreo() {
        val may = MayDocGia()
        val c = CongDoc(may, gio, 5000)
        val kq = mutableListOf<KetQuaDoc>()
        val d = DocTheoDoan(1, c, { gio.bayGio }) { kq += it }
        d.feed("Câu một. ")
        gio.chay(4999); assertEquals(0, kq.size)
        gio.chay(1)
        assertEquals("loi:giong_chua_san_sang", kq.single().lyDo)
        c.capNhat(TrangThaiGiong.SanSang(g))                     // sẵn sàng muộn: không đọc lại đoạn đã báo lỗi
        assertEquals(0, may.doan.size)
    }

    @Test
    fun khongCoGiongOfflineHoacLoiBaoNgay() {
        for ((t, ma) in listOf(TrangThaiGiong.KhongCoGiongOffline to "khong_co_giong_offline",
                               TrangThaiGiong.Loi("init") to "giong_loi_init")) {
            val may = MayDocGia()
            val c = CongDoc(may, gio, 5000)
            val kq = mutableListOf<KetQuaDoc>()
            DocTheoDoan(1, c, { gio.bayGio }) { kq += it }.feed("Câu một. ")   // đang chờ
            c.capNhat(t)
            assertEquals("loi:$ma", kq.single().lyDo)
            val kq2 = mutableListOf<KetQuaDoc>()
            DocTheoDoan(2, c, { gio.bayGio }) { kq2 += it }.feed("Câu hai. ")  // sau đó: báo ngay
            assertEquals("loi:$ma", kq2.single().lyDo)
            assertEquals(0, may.doan.size)
        }
    }

    @Test
    fun huyKhiDangChoBoHangDoi() {
        val may = MayDocGia()
        val c = CongDoc(may, gio, 5000)
        val kq = mutableListOf<KetQuaDoc>()
        val d = DocTheoDoan(1, c, { gio.bayGio }) { kq += it }
        d.feed("Câu một. ")
        d.huy()
        assertEquals("huy", kq.single().lyDo); assertEquals(1, may.dung)
        c.capNhat(TrangThaiGiong.SanSang(g))
        gio.chay(10_000)
        assertEquals("không đọc đoạn của lượt đã huỷ", 0, may.doan.size)
    }
}
