package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Test

class CauNhoTest {
    @Test fun loiLuuKhongBaoThanhCongVaKhongLapNoiDung() {
        assertEquals(CauNho.LOI_LUU,CauNho.loi("storage_error","Chung",true))
        assertEquals(CauNho.LOI_DOC,CauNho.loi("storage_error","Chung"))
        assertEquals(CauNho.CHAN,CauNho.loi("unsafe_content","Chung",true))
        assertEquals(CauNho.KHONG_HOP_LE,CauNho.loi("content_too_large","Chung",true))
        assertEquals(CauNho.DA_DOI,CauNho.loi("file_changed","Chung"))
        assertEquals(CauNho.KHONG_CON,CauNho.loi("not_found","Chung"))
        assertEquals(CauNho.HET_XAC_NHAN,CauNho.loi("confirmation_required","Chung"))
        assertEquals(CauNho.LOI_DOC,CauNho.loi("bí mật giả không được lặp","Chung"))
    }
    @Test fun offUuTienMasterNguonAssistantKhongThanhNguoiDungXacNhan() {
        assertEquals(CauNho.CHUA_MO,CauNho.loi("master_disabled","Chung"))
        assertEquals(CauNho.khoaHoSo("Chung"),CauNho.loi("profile_disabled","Chung"))
        assertEquals("Trợ lý đã nói",CauNho.nguon("assistant_said"))
        assertEquals("Bạn đã xác nhận",CauNho.nguon("user_confirmed"))
        assertNotEquals(CauNho.nguon("assistant_said"),CauNho.nguon("user_confirmed"))
    }
    @Test fun copyKhongHienThiNguyenVanPO69KhongCoIdNoiDungLyDoChan() {
        assertEquals("Ghi chú không hiển thị được", CauNho.khongHienThi(1, false))
        assertEquals("Ghi chú không hiển thị được (mục 1)", CauNho.khongHienThi(1, true))
        assertEquals("Ghi chú không hiển thị được (mục 2)", CauNho.khongHienThi(2, true))
        assertEquals("Không thể hiển thị nội dung ghi chú này; bạn vẫn có thể xóa ghi chú.", CauNho.GIAI_THICH_KHONG_HIEN_THI)
        assertEquals("Trong số này có 2 ghi chú không hiển thị được.", CauNho.trongSoKhongHienThi(2))
    }
}
