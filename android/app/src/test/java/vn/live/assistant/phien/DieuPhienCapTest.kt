package vn.live.assistant.phien

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import vn.live.assistant.giong.BoNhanDangGia
import vn.live.assistant.giong.ChonDuongNghe
import vn.live.assistant.giong.DuongNghe
import vn.live.assistant.giong.HenGioGia
import vn.live.assistant.giong.HoTro
import vn.live.assistant.giong.KenhCap
import vn.live.assistant.giong.KhoaNhanDang
import vn.live.assistant.giong.MayDoc
import vn.live.assistant.giong.NguonNghe
import vn.live.assistant.giong.SuKienCap
import vn.live.assistant.giong.SuKienDoc
import vn.live.assistant.giong.TrangThaiNghe

/** L-61: DieuPhien + ChonDuongNghe thật (la-voice) với kênh cáp và phiên cáp giả. Không socket, không máy. */
class DieuPhienCapTest {
    private class MayDocGia : MayDoc {
        override var nghe: ((SuKienDoc) -> Unit)? = null
        override fun doc(id: String, doan: String) {}
        override fun dung() {}
    }
    private class KenhGia : KenhCap {
        override var nghe: ((SuKienCap) -> Unit)? = null
        var daDong = false
        override fun gui(m: Map<String, Any?>) {}
        override fun guiAm(pcm: ByteArray) {}
        override fun dong() { daDong = true }
    }
    /** Phiên cáp giả: báo trạng thái qua callback dùng chung như PhienNgheCap. */
    private class CapGia(val bao: (TrangThaiNghe, String?) -> Unit, val mat: () -> Unit) : NguonNghe {
        override var trangThai = TrangThaiNghe.DUNG
        var soLanBatDau = 0
        private fun dat(t: TrangThaiNghe) { trangThai = t; bao(t, null) }
        override fun batDau() { soLanBatDau++; dat(TrangThaiNghe.NGHE) }
        override fun dung() = dat(TrangThaiNghe.DUNG)
        override fun tamDung() = dat(TrangThaiNghe.TAM_DUNG)
        override fun tiepTuc() = dat(TrangThaiNghe.NGHE)
        override fun datDangDoc(doc: Boolean) { if (trangThai != TrangThaiNghe.DUNG) dat(if (doc) TrangThaiNghe.TAM_NGHI_KHI_DOC else TrangThaiNghe.NGHE) }
    }

    private val gio = HenGioGia()
    private val bo = BoNhanDangGia()
    private var choCap: ((KenhCap?, String?) -> Unit)? = null
    private var ketQuaNgay: Pair<KenhCap?, String?>? = null
    private var cap: CapGia? = null
    private val kenh = KenhGia()

    private val dp = DieuPhien(MayDocGia(), TraLoiMau(gio), { gio.bayGio }, bo, gio, khoa = KhoaNhanDang(),
        taoNguonNghe = { may, guiLuot, bao ->
            ChonDuongNghe(gio,
                thuCap = { cb -> val k = ketQuaNgay; if (k != null) cb(k.first, k.second) else choCap = cb },
                taoCap = { _, mat -> CapGia(bao, mat).also { cap = it } },
                may = may,
                baoDuong = { d, lyDo -> dpRef?.gui(SuKien.DuongDoi(d, lyDo)) },
                dangCoDoan = { may.dangCoDoan })
        })
    private val tt get() = dp.tt.value
    init { dpRef = dp }

    private fun batDau() {
        dp.gui(SuKien.GiongDoc(true)); dp.gui(SuKien.QuyenMic(true))
        dp.hoTro(HoTro(coTrenMay = true, daCai = listOf("vi-VN")))
        dp.gui(SuKien.BatDau)
    }

    @Test fun capDuocThiNgheQuaMayTinhVaRiengTuBanCap() {
        assertTrue(tt.coCheDoCap)
        ketQuaNgay = kenh to null
        batDau()
        assertEquals(DuongNghe.CAP, tt.duongNghe)
        assertEquals(1, cap!!.soLanBatDau)
        assertFalse("không bật Google khi đã dùng cáp", bo.dangNghe)
        assertEquals(Nghe.DANG_NGHE, tt.nghe)
        assertEquals(CauPhien.DUONG_CAP, CauPhien.duong(tt))
        assertEquals(CauPhien.GIAI_THICH_CAP, CauPhien.giaiThichDuong(tt))
        assertEquals("Nhận giọng qua máy tính", CauPhien.oNghe(tt))
        assertNull(CauPhien.riengTu(tt))                               // không báo "Nhận giọng trên máy chưa sẵn sàng."
        val coKey = tt.copy(coKey = true)
        assertTrue(CauPhien.banThu(coKey).startsWith("Âm thanh được chuyển qua cáp tới máy tính của bạn"))
        // trợ lý đọc: cáp cũng nghỉ (half_duplex qua NguonNghe.datDangDoc)
        dp.gui(SuKien.CauHoi("hỏi"))
        assertEquals(TrangThaiNghe.TAM_NGHI_KHI_DOC, cap!!.trangThai)
    }

    @Test fun khongCoTokenThiTrenDienThoaiKhongCanhBao() {
        ketQuaNgay = null to "khong_co_token"
        batDau()
        assertEquals(DuongNghe.MAY, tt.duongNghe)
        assertTrue(bo.dangNghe)                                        // Google trên máy
        assertEquals(CauPhien.DUONG_MAY, CauPhien.duong(tt))
        assertEquals(CauPhien.GIAI_THICH_MAY, CauPhien.giaiThichDuong(tt))
        assertNull(CauPhien.canhBaoCap(tt))
    }

    @Test fun coTokenMaNoiKhongDuocThiCanhBaoCap() {
        ketQuaNgay = null to "tu_choi"
        batDau()
        assertEquals(CauPhien.CHUA_NOI_CAP, CauPhien.canhBaoCap(tt))
    }

    @Test fun dangThuCapMaDungPhienThiKhongNgheGiCa() {
        batDau()
        assertNull(tt.duongNghe)
        assertEquals(CauPhien.DANG_KIEM_CAP, CauPhien.duong(tt))
        assertFalse(tt.nghe == Nghe.DANG_NGHE)                       // đang thử cáp: không báo Đang nghe
        dp.gui(SuKien.DungPhien)
        choCap!!(kenh, null)                                          // cáp trả lời muộn sau khi đã dừng
        assertTrue(kenh.daDong)
        assertNull(cap)
        assertFalse(bo.dangNghe)
        assertEquals("Đã dừng", CauPhien.nhan(tt))
    }

    @Test fun matCapThiVeDienThoaiVaBaoLyDo() {
        ketQuaNgay = kenh to null
        batDau()
        cap!!.mat()
        assertEquals(DuongNghe.MAY, tt.duongNghe)
        assertTrue(bo.dangNghe)
        assertEquals(CauPhien.CHUA_NOI_CAP, CauPhien.canhBaoCap(tt))
    }

    @Test fun tamDungTrongLucThuCapDuocGiuKhiSangCap() {
        batDau()
        // người dùng chỉ tạm dừng được khi đang nghe; giả lập cờ tạm dừng đến trước khi cáp trả lời
        dp.trangThai.value = tt.copy(nguoiDungTamNghe = true)
        dp.gui(SuKien.QuyenThongBao(true))                            // một sự kiện bất kỳ để đồng bộ nghe
        choCap!!(kenh, null)
        assertEquals(TrangThaiNghe.TAM_DUNG, cap!!.trangThai)
    }

    companion object { private var dpRef: DieuPhien? = null }
}
