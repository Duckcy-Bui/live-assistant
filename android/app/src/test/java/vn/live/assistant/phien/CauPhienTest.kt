package vn.live.assistant.phien

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import vn.live.assistant.giong.CauGoi
import vn.live.assistant.giong.Goi
import vn.live.assistant.giong.TrangThaiGoi
import vn.live.assistant.giong.TrangThaiNghe

class CauPhienTest {
    private val nghe = TrangThaiPhien(phien = Phien.DANG_CHAY, coMic = true, goi = Goi(TrangThaiGoi.SAN_SANG),
        ngheThat = TrangThaiNghe.NGHE, giong = true)

    @Test fun nhanVaDongTheoMuc6() {
        assertEquals("Chưa bắt đầu", CauPhien.nhan(TrangThaiPhien()))
        assertNull(CauPhien.dong(TrangThaiPhien()))
        assertEquals("Đang nghe", CauPhien.nhan(nghe))
        assertEquals("Đang nghe câu hỏi.", CauPhien.dong(nghe))
        val xem = nghe.copy(chiaSe = ChiaSe.CHUA_XAC_NHAN)
        assertEquals("Đang nghe và xem phần bạn đã chia sẻ.", CauPhien.dong(xem))
        assertEquals("Đang xem phần bạn đã chia sẻ; đã tạm dừng nghe.", CauPhien.dong(xem.copy(nguoiDungTamNghe = true)))
        assertEquals("Đã tạm dừng nghe", CauPhien.nhan(nghe.copy(nguoiDungTamNghe = true)))
        assertEquals("Đang chuẩn bị câu trả lời…", CauPhien.dong(nghe.copy(luot = Luot.CHUAN_BI)))
        assertEquals("Đang nói…", CauPhien.dong(nghe.copy(luot = Luot.NOI)))
        assertEquals("Đang nói", CauPhien.nhan(nghe.copy(luot = Luot.NOI)))
        assertEquals("Bạn vừa nói chen", CauPhien.nhan(nghe.copy(luot = Luot.NOI_CHEN)))
        assertEquals(CauPhien.Mau.CHEN, CauPhien.mau(nghe.copy(luot = Luot.NOI_CHEN)))
        assertEquals(CauPhien.Mau.NGHE, CauPhien.mau(nghe))
        assertEquals(CauPhien.Mau.NOI, CauPhien.mau(nghe.copy(luot = Luot.NOI)))
    }

    @Test fun khongBaoDangNgheKhiThieuMicHoacGoi() {
        val khongMic = nghe.copy(coMic = false)
        assertEquals("Chưa sẵn sàng để nghe.", CauPhien.dong(khongMic))
        assertEquals("Chưa có quyền micro. Bấm Cho phép micro để bật nghe.", CauPhien.oNghe(khongMic))
        val chuaGoi = nghe.copy(goi = Goi(TrangThaiGoi.CHUA_CO_GOI), ngheThat = TrangThaiNghe.DUNG)
        assertEquals("Chưa sẵn sàng để nghe", CauPhien.nhan(chuaGoi))
        assertEquals(CauGoi.cau(chuaGoi.goi), CauPhien.oNghe(chuaGoi))
        assertEquals("Nhận giọng tiếng Việt trên máy đã sẵn sàng.", CauPhien.oNghe(nghe))
        assertEquals("Nhận giọng trên máy chưa sẵn sàng.", CauPhien.riengTu(chuaGoi))
        assertNull(CauPhien.riengTu(nghe))
    }

    @Test fun daDungChiKhiNgheNhinPhatDeuDung() {
        val d = nghe.copy(phien = Phien.DA_DUNG, chiaSe = ChiaSe.CHUA_XAC_NHAN, ngheThat = TrangThaiNghe.DUNG)
        assertEquals("Đang dừng…", CauPhien.nhan(d))
        val het = d.copy(chiaSe = ChiaSe.DA_DUNG)
        assertEquals("Đã dừng", CauPhien.nhan(het))
        assertEquals("Đang dừng…", CauPhien.nhan(het.copy(ngheThat = TrangThaiNghe.NGHE)))
        assertEquals("Đã dừng", CauPhien.nhan(het.copy(ngheThat = TrangThaiNghe.LOI)))
    }

    @Test fun banThuTheoCoKeyVaKhongMangKey() {
        val s0 = TrangThaiPhien()
        assertEquals(CauPhien.BAN_THU_CHUA_KEY, CauPhien.banThu(s0))
        val s1 = s0.ap(SuKien.KeyDoi(true, "lak-1"))
        assertEquals(CauPhien.NUT_MAU_KHONG_GUI, CauPhien.banThu(s1))      // chưa xác nhận nhận giọng/giọng đọc
        val s2 = s1.copy(goi = Goi(TrangThaiGoi.SAN_SANG), giong = true)
        assertTrue(CauPhien.banThu(s2).startsWith("Khi gói tiếng Việt đã sẵn sàng, Google nhận giọng ngay trên điện thoại"))
        assertEquals("lak-1", s1.nhanKey)
        assertNull(s1.ap(SuKien.KeyDoi(false, "lak-1")).nhanKey)
    }

    @Test fun cauBanThuTheoMuc61() {
        assertEquals("Đây là câu trả lời mẫu. Bản thử chưa nối model nên chưa xem nội dung bạn chia sẻ. " +
            "Bấm Hủy câu trả lời để ngừng đọc.", TraLoiMau.CAU)
    }

    @Test fun chiaSeChuaXacNhanKhongDoan() {
        assertEquals("Chưa xác nhận được bạn đang chia sẻ một ứng dụng hay toàn màn hình. " +
            "Hãy kiểm tra lựa chọn trong hộp chia sẻ của Android.", CauPhien.chiaSe(nghe.copy(chiaSe = ChiaSe.CHUA_XAC_NHAN)))
        assertEquals("Chưa chia sẻ ứng dụng. Bạn có thể chọn lại khi cần trợ lý xem.",
            CauPhien.chiaSe(nghe.copy(chiaSe = ChiaSe.NGUOI_DUNG_HUY)))
        assertEquals("Chia sẻ đã dừng. Chọn lại ứng dụng nếu muốn trợ lý tiếp tục xem.",
            CauPhien.chiaSe(nghe.copy(chiaSe = ChiaSe.DA_DUNG)))
        assertNull(CauPhien.chiaSe(nghe))
    }
}
