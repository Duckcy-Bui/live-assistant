package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.brain.memory.*

class DocDanhSachGhiChuTest {
    private val empty = NoteListing(ProfileMemoryState(), emptyList(), false)
    private fun emptySuccess(): DocDanhSachGhiChu {
        val reading = DocDanhSachGhiChu().batDau("chung")
        return reading.thanhCong(reading, empty)
    }
    @Test fun banDauVaDangDocKhongKetLuanRong() {
        val initial = DocDanhSachGhiChu()
        assertFalse(initial.hienRong); assertNull(initial.ketQua)
        val reading = initial.batDau("chung")
        assertFalse(reading.hienRong); assertNull(reading.ketQua)
        assertEquals(DocDanhSachGhiChu.TrangThai.DANG_DOC, reading.trangThai)
    }
    @Test fun e01RongCuRetryDangChoKhongHienRong() {
        val old = emptySuccess(); assertTrue(old.hienRong)
        val retry = old.batDau("chung")
        assertFalse(retry.hienRong); assertNull(retry.ketQua)
        assertTrue(retry.lan > old.lan)
    }
    @Test fun e01RongCuRetryLoiKhongBienLoiThanhRong() {
        val retry = emptySuccess().batDau("chung")
        val failed = retry.thatBai(retry)
        assertEquals(DocDanhSachGhiChu.TrangThai.LOI, failed.trangThai)
        assertNull(failed.ketQua); assertFalse(failed.hienRong)
        assertFalse(failed.thanhCong(retry, empty).hienRong) // callback trùng/muộn không lật lỗi thành rỗng.
    }
    @Test fun e01RetryThanhCongRongMoiHienRong() {
        val retry = emptySuccess().batDau("chung")
        val success = retry.thanhCong(retry, empty)
        assertTrue(success.hienRong); assertSame(empty, success.ketQua)
        assertEquals(DocDanhSachGhiChu.TrangThai.THANH_CONG, success.trangThai)
    }
    @Test fun doiHoSoBoRongCuVaBoCallbackCu() {
        val previous = emptySuccess()
        val next = previous.batDau("code")
        assertFalse(next.hienRong); assertNull(next.ketQua)
        assertEquals(next, next.thanhCong(previous, empty))
        assertEquals(next, next.thatBai(previous))
        assertTrue(next.thanhCong(next, empty).hienRong)
    }
    @Test fun callbackCungHoSoLanTruocKhongThayLanHienTai() {
        val first = DocDanhSachGhiChu().batDau("chung")
        val second = first.batDau("chung")
        assertFalse(second.thanhCong(first, empty).hienRong)
        assertEquals(second, second.thatBai(first))
        assertTrue(second.thanhCong(second, empty).hienRong)
    }
    @Test fun loiDocKhacCungKhongGiuKetLuanRongCu() {
        val failed = emptySuccess().loi()
        assertNull(failed.ketQua); assertFalse(failed.hienRong)
        assertEquals(DocDanhSachGhiChu.TrangThai.LOI, failed.trangThai)
    }
    @Test fun thanhCongCoNoteKhongHienRong() {
        val n = MemoryNote("0".repeat(32),"s1","chung",1,0,0,RETENTION_SECONDS,
            NoteContent("Việc đang làm","",emptyList(),emptyList(),"",emptyList()),NoteScope("manual",0,0,0,0,0))
        val reading = DocDanhSachGhiChu().batDau("chung")
        val success = reading.thanhCong(reading, empty.copy(notes=listOf(n)))
        assertFalse(success.hienRong); assertEquals(listOf(n),success.ketQua!!.notes)
    }
}
