package vn.live.assistant.caidat

import org.junit.Assert.*
import org.junit.Test

class CauCaiDatPromptTest {
    @Test fun coTatGiuNguyenChuCuKhongPhuThuocHoSoChon() {
        for (id in listOf("chung", "code", "nestwidget", "viet-tai-lieu")) {
            val h = HoSoHienThi(id, "Tên mẫu")
            assertEquals(CauCaiDat.GIAI_THICH_HO_SO, CauCaiDat.giaiThichHoSo(false))
            assertEquals(CauCaiDat.daLuuHoSo(h.ten), CauCaiDat.daLuuHoSo(h, false))
            assertEquals(CauCaiDat.DA_LUU_MAC_DINH, CauCaiDat.daLuuMacDinh(h, false))
        }
    }
    @Test fun coBatCopyPOChiHuaPhienSauChungLaHanhViCu() {
        val chung = HoSoHienThi("chung", "Chung"); val code = HoSoHienThi("code", "Code")
        assertEquals("Hồ sơ đã lưu sẽ đổi cách trợ lý trả lời từ phiên sau. Chọn Chung để giữ cách trả lời như hiện tại. Phiên đang chạy không đổi.", CauCaiDat.giaiThichHoSo(true))
        assertEquals("Đã lưu hồ sơ Code. Trợ lý sẽ dùng hồ sơ này từ phiên sau; phiên đang chạy không đổi.", CauCaiDat.daLuuHoSo(code,true))
        assertEquals("Đã lưu hồ sơ Chung. Từ phiên sau, trợ lý giữ cách trả lời như hiện tại. Phiên đang chạy không đổi.", CauCaiDat.daLuuHoSo(chung,true))
        assertEquals("Đã lưu cài đặt mặc định: Chung. Từ phiên sau, trợ lý giữ cách trả lời như hiện tại. Phiên đang chạy không đổi.", CauCaiDat.daLuuMacDinh(chung,true))
        assertEquals("Đã lưu cài đặt mặc định: Code. Trợ lý sẽ dùng hồ sơ này từ phiên sau; phiên đang chạy không đổi.", CauCaiDat.daLuuMacDinh(code,true))
    }
}
