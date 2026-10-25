package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.brain.memory.*

/** Dữ liệu giả; kiểm callback xen kẽ, không gọi UI/FS/Android. */
class QaM3EmptyStateTest {
    private val empty=NoteListing(ProfileMemoryState(),emptyList(),false)
    private val note=MemoryNote("0".repeat(32),"qa_fixed","chung",1,0,0,RETENTION_SECONDS,
        NoteContent("Fixture ghi chú","",emptyList(),emptyList(),"",emptyList()),
        NoteScope("manual",0,0,0,0,0))
    private val full=empty.copy(notes=listOf(note))

    @Test fun profileABAKhongNhanCallbackACuDuTrungHoSo() {
        val a1=DocDanhSachGhiChu().batDau("chung")
        val b=a1.batDau("code")
        val a2=b.batDau("chung")
        var state=a2
        for(old in listOf(a1,b)) {
            assertSame(state,state.thanhCong(old,empty))
            assertSame(state,state.thatBai(old))
        }
        assertFalse(state.hienRong);assertNull(state.ketQua)
        state=state.thanhCong(a2,full)
        assertFalse(state.hienRong);assertSame(full,state.ketQua)
        assertSame(state,state.thanhCong(a1,empty))
        assertSame(state,state.thatBai(b))
        assertSame(state,state.thanhCong(a2,empty)) // callback trùng không thay kết quả đã chốt.
    }
    @Test fun loiRoiRetryThanhCongKhongBiLoiCuGhiDeHayHienRongSom() {
        val first=DocDanhSachGhiChu().batDau("chung")
        var state=first.thatBai(first)
        assertFalse(state.hienRong);assertNull(state.ketQua)
        assertSame(state,state.thanhCong(first,empty))
        val retry=state.batDau("chung");state=retry
        assertFalse(state.hienRong);assertNull(state.ketQua)
        assertSame(state,state.thatBai(first))
        state=state.thanhCong(retry,empty)
        assertTrue(state.hienRong);assertSame(empty,state.ketQua)
        assertSame(state,state.thatBai(first))
        assertSame(state,state.thatBai(retry)) // lỗi muộn không lật thành công hiện tại.
        val next=state.batDau("code")
        assertFalse(next.hienRong);assertNull(next.ketQua)
    }
}
