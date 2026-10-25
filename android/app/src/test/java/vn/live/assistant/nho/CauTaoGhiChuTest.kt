package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Test

class CauTaoGhiChuTest {
    @Test fun dayChiDungKhiBietDayLoiDocKhongGiaLa20() {
        assertEquals(CauTaoGhiChu.day("Chung"),CauTaoGhiChu.loi("profile_full","Chung"))
        assertEquals(CauTaoGhiChu.CHUA_KIEM,CauTaoGhiChu.loi("storage_error","Chung"))
        assertEquals(CauTaoGhiChu.LOI_LUU,CauTaoGhiChu.loi("verify_failed","Chung",true))
        assertEquals(CauTaoGhiChu.DA_DOI,CauTaoGhiChu.loi("stale_epoch","Chung"))
        assertEquals(CauNho.CHAN,CauTaoGhiChu.loi("unsafe_content","Chung",true))
        assertEquals(CauTaoGhiChu.LOI_LUU,CauTaoGhiChu.loi("confirmation_required","Chung",true))
    }
    @Test fun khoaTaoVaKhongDoiNguonHoiThoai() {
        assertEquals(CauTaoGhiChu.MASTER_TAT,CauTaoGhiChu.loi("master_disabled","Chung"))
        assertEquals(CauTaoGhiChu.hoSoTat("Code"),CauTaoGhiChu.loi("profile_disabled","Code"))
        assertEquals("Tự ghi",CauTaoGhiChu.TU_GHI)
        assertEquals("Trợ lý đã nói",CauNho.nguon("assistant_said"))
        assertEquals("Bạn đã xác nhận",CauNho.nguon("user_confirmed"))
    }
}
