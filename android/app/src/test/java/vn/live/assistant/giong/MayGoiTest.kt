package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class MayGoiTest {
    // Số đo thật A06 22:42 (A2): vi-VN trong supported_on_device, installed chỉ en-US
    private val a06 = HoTro(true, daCai = listOf("en-US"), hoTro = listOf("de-DE", "en-US", "ja-JP", "vi-VN"))

    @Test
    fun bangTrangThaiTuHoTro() {
        assertEquals(TrangThaiGoi.CHUA_CO_GOI, MayGoi.tuHoTro(a06).trangThai)
        assertTrue(MayGoi.choTai(MayGoi.tuHoTro(a06)))
        assertEquals(TrangThaiGoi.KHONG_HO_TRO, MayGoi.tuHoTro(HoTro(false)).trangThai)
        assertEquals(TrangThaiGoi.KHONG_HO_TRO, MayGoi.tuHoTro(HoTro(true, hoTro = listOf("en-US"))).trangThai)
        assertEquals(TrangThaiGoi.DANG_CHO, MayGoi.tuHoTro(a06.copy(dangCho = listOf("vi-VN"))).trangThai)
        val daCai = a06.copy(daCai = listOf("en-US", "vi-VN"))
        assertEquals(TrangThaiGoi.DA_CO_GOI_CHUA_THU, MayGoi.tuHoTro(daCai).trangThai)
        assertEquals("Đã có gói tiếng Việt. Cần kiểm tra nhận giọng trên máy.", CauGoi.cau(MayGoi.tuHoTro(daCai)))
        assertFalse("đã cài nhưng chưa thử 1 câu thì chưa nghe", MayGoi.tuHoTro(daCai).ngheDuoc)
        assertTrue(MayGoi.tuHoTro(daCai, daThu = true).ngheDuoc)
        assertEquals(TrangThaiGoi.KHONG_DOC_DUOC, MayGoi.tuHoTro(HoTro(true, loi = "cannot_check_support")).trangThai)
        assertEquals(TrangThaiGoi.DA_CO_GOI_CHUA_THU, MayGoi.tuHoTro(a06.copy(daCai = listOf("vi"))).trangThai)
    }

    @Test
    fun suKienTai() {
        var g = MayGoi.tuHoTro(a06)
        g = MayGoi.khiTai(g, SuKienTai.DaLenLich); assertEquals(TrangThaiGoi.DANG_CHO, g.trangThai)
        g = MayGoi.khiTai(g, SuKienTai.TienDo(140)); assertEquals(TrangThaiGoi.DANG_TAI to 100, g.trangThai to g.phanTram)
        g = MayGoi.khiTai(g, SuKienTai.Xong); assertEquals(TrangThaiGoi.DA_TAI_CHUA_KIEM, g.trangThai)
        assertFalse("tải xong chưa phải sẵn sàng", g.ngheDuoc)
        g = MayGoi.khiTai(g, SuKienTai.Loi("network")); assertEquals(TrangThaiGoi.TAI_LOI, g.trangThai)
        assertTrue(MayGoi.choTai(g))
    }

    @Test
    fun loiNhanDangKhiThieuGoiKhongPhaiMatMang() {
        val g = MayGoi.tuHoTro(a06)
        for (ma in listOf("language_unavailable", "server_disconnected")) {
            assertEquals(TrangThaiGoi.CHUA_CO_GOI, MayGoi.khiLoiNhanDang(g, ma).trangThai)
        }
        // đã có gói / chưa rõ nguyên nhân: "dịch vụ vừa ngắt", không tự khẳng định thiếu gói (f494470)
        val sanSang = MayGoi.tuHoTro(a06.copy(daCai = listOf("vi-VN")), daThu = true)
        val ngat = MayGoi.khiLoiNhanDang(sanSang, "server_disconnected")
        assertEquals(TrangThaiGoi.DICH_VU_NGAT, ngat.trangThai)
        assertEquals("Dịch vụ nhận giọng trên máy vừa ngắt. Thử lại.", CauGoi.cau(ngat))
        assertEquals(TrangThaiGoi.DICH_VU_NGAT, MayGoi.khiLoiNhanDang(Goi(TrangThaiGoi.CHUA_KIEM), "language_unavailable").trangThai)
        assertEquals(sanSang, MayGoi.khiLoiNhanDang(sanSang, "no_match"), )
    }

    @Test
    fun cauChuKhongLamTuongMatMang() {
        assertEquals("Chưa có gói tiếng Việt trên máy. Bấm Tải gói nhận giọng tiếng Việt.", CauGoi.cau(MayGoi.tuHoTro(a06)))
        for (t in TrangThaiGoi.values()) {
            val c = CauGoi.cau(Goi(t, phanTram = 40))
            if (t != TrangThaiGoi.TAI_LOI) assertFalse("$t: $c", c.contains("mạng") && !c.contains("không cần mạng"))
        }
        assertEquals("Đang tải gói tiếng Việt: 40%.", CauGoi.cau(Goi(TrangThaiGoi.DANG_TAI, phanTram = 40)))
    }
}
