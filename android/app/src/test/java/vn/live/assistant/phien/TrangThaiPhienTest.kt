package vn.live.assistant.phien

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import vn.live.assistant.giong.Goi
import vn.live.assistant.giong.TrangThaiGoi
import vn.live.assistant.giong.TrangThaiNghe

class TrangThaiPhienTest {
    private val sanSang = Goi(TrangThaiGoi.SAN_SANG)
    private fun chay(vararg e: SuKien) = e.fold(TrangThaiPhien(giong = true)) { s, x -> s.ap(x) }
    private val ngheThat = SuKien.NgheDoi(TrangThaiNghe.NGHE)

    @Test fun ngheTheoMicVaPhienNgheThat() {
        assertEquals(Nghe.TAT, chay().nghe)
        assertEquals(Nghe.CHUA_SAN_SANG, chay(SuKien.BatDau).nghe)
        assertEquals(Nghe.CHUA_SAN_SANG, chay(SuKien.BatDau, SuKien.QuyenMic(true)).nghe)
        // PhienNghe báo nghe nhưng thiếu micro: không báo Đang nghe
        assertEquals(Nghe.CHUA_SAN_SANG, chay(SuKien.BatDau, ngheThat).nghe)
        assertFalse(chay(SuKien.GoiDoi(Goi(TrangThaiGoi.DA_TAI_CHUA_KIEM))).goiChoNghe)
        assertTrue(chay(SuKien.GoiDoi(Goi(TrangThaiGoi.DA_CO_GOI_CHUA_THU))).goiChoNghe)
        val s = chay(SuKien.BatDau, SuKien.QuyenMic(true), SuKien.GoiDoi(sanSang), ngheThat)
        assertEquals(Nghe.DANG_NGHE, s.nghe)
        assertEquals(Nghe.NGHI_KHI_NOI, s.ap(SuKien.NgheDoi(TrangThaiNghe.TAM_NGHI_KHI_DOC)).nghe)
        assertEquals("busy", s.ap(SuKien.NgheDoi(TrangThaiNghe.LOI, "busy")).loiNghe)
        assertEquals(Nghe.TAM_DUNG, s.ap(SuKien.TamNghe).nghe)
        assertEquals(Nghe.DANG_NGHE, s.ap(SuKien.TamNghe).ap(SuKien.TiepNghe).nghe)
        assertEquals(Nghe.CHUA_SAN_SANG, s.ap(SuKien.QuyenMic(false)).nghe)
        // chưa có giọng đọc thì không nhận câu hỏi
        assertEquals(0, s.copy(giong = null).ap(SuKien.CauHoi("x")).soLuot)
    }

    @Test fun luotChuanBiNoiXong() {
        val s = chay(SuKien.BatDau, SuKien.CauHoi("  hỏi  "))
        assertEquals(Luot.CHUAN_BI, s.luot); assertEquals(1, s.soLuot); assertEquals("hỏi", s.cauHoiCuoi)
        // đang trả lời thì không nhận câu mới
        assertEquals(s, s.ap(SuKien.CauHoi("khác")))
        val noi = s.ap(SuKien.CoAmTraLoi)
        assertEquals(Luot.NOI, noi.luot)
        val xong = noi.ap(SuKien.TraLoiXong("đáp"))
        assertEquals(Luot.CHO, xong.luot); assertEquals("đáp", xong.traLoiCuoi)
        // câu hỏi khi phiên chưa chạy hoặc rỗng bị bỏ
        assertEquals(0, chay(SuKien.CauHoi("x")).soLuot)
        assertEquals(0, chay(SuKien.BatDau, SuKien.CauHoi("   ")).soLuot)
    }

    @Test fun huyVaLoiGiuPhien() {
        val noi = chay(SuKien.BatDau, SuKien.CauHoi("a"), SuKien.CoAmTraLoi)
        val huy = noi.ap(SuKien.HuyTraLoi)
        assertEquals(Luot.CHO, huy.luot); assertEquals(Phien.DANG_CHAY, huy.phien)
        val loi = noi.ap(SuKien.TraLoiLoi("tts"))
        assertEquals(Luot.CHO, loi.luot); assertEquals("tts", loi.loiDoc)
        assertNull(loi.ap(SuKien.CauHoi("b")).loiDoc)
    }

    @Test fun noiChenChiKhiDaXacNhan() {
        val noi = chay(SuKien.BatDau, SuKien.CauHoi("a"), SuKien.CoAmTraLoi)
        assertEquals(Luot.NOI, noi.ap(SuKien.NguoiDungNoiChen).luot)
        val chen = noi.copy(noiChenDuoc = true).ap(SuKien.NguoiDungNoiChen)
        assertEquals(Luot.NOI_CHEN, chen.luot)
        // sau nói chen nhận câu hỏi mới ngay
        assertEquals(Luot.CHUAN_BI, chen.ap(SuKien.CauHoi("tiếp")).luot)
    }

    @Test fun chiaSeTheoSuKienThat() {
        val s = chay(SuKien.BatDau, SuKien.ChiaSeHuy)
        assertEquals(ChiaSe.NGUOI_DUNG_HUY, s.chiaSe); assertFalse(s.dangXem)
        val c = s.ap(SuKien.ChiaSeBatDau)
        assertEquals(ChiaSe.CHUA_XAC_NHAN, c.chiaSe); assertTrue(c.dangXem)
        // hủy hộp chọn lại không xoá nguồn đang chạy
        assertEquals(ChiaSe.CHUA_XAC_NHAN, c.ap(SuKien.ChiaSeHuy).chiaSe)
        assertEquals(ChiaSe.DA_DUNG, c.ap(SuKien.ChiaSeDung).chiaSe)
        // Dừng phiên: không còn "xem", nhưng nguồn chỉ thành DA_DUNG khi service báo dừng
        val d = c.ap(SuKien.DungPhien)
        assertEquals(Phien.DA_DUNG, d.phien); assertFalse(d.dangXem); assertTrue(d.dangChiaSe)
        assertEquals(ChiaSe.DA_DUNG, d.ap(SuKien.ChiaSeDung).chiaSe)
    }

    @Test fun khungNoiCanQuyen() {
        assertFalse(chay(SuKien.KhungNoi(true)).khungNoi)
        val s = chay(SuKien.QuyenKhungNoi(true), SuKien.KhungNoi(true))
        assertTrue(s.khungNoi)
        assertFalse(s.ap(SuKien.QuyenKhungNoi(false)).khungNoi)
        // tắt khung nổi không đụng phiên
        val p = s.ap(SuKien.BatDau).ap(SuKien.KhungNoi(false))
        assertEquals(Phien.DANG_CHAY, p.phien); assertFalse(p.khungNoi)
    }
}
