package vn.live.assistant.bimat

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.phien.*

class XacNhanXoaKeyTest {
    @Test fun chiMoHopKhongXoaXacNhanMoiGoiDungMotLan() {
        var calls = 0; val c = XacNhanXoaKey({ true }) { calls++; true }
        assertEquals(KetQuaXoaKey.CHUA_XAC_NHAN, c.xacNhan()); assertEquals(0, calls)
        assertTrue(c.batDau()); assertEquals(0, calls)
        assertEquals(KetQuaXoaKey.DA_XOA, c.xacNhan()); assertEquals(1, calls)
        assertEquals(KetQuaXoaKey.CHUA_XAC_NHAN, c.xacNhan()); assertEquals(1, calls)
    }
    @Test fun huyKhongXoaVaKhongTuDungPhien() {
        var calls = 0; val c = XacNhanXoaKey({ true }) { calls++; true }
        c.batDau(); c.huy()
        assertEquals(0, c.buoc); assertEquals(KetQuaXoaKey.CHUA_XAC_NHAN, c.xacNhan()); assertEquals(0, calls)
    }
    @Test fun banTruocKhiMoHoacBanSauKhiMoDeuKhongXoa() {
        var safe = false; var calls = 0; val c = XacNhanXoaKey({ safe }) { calls++; true }
        assertFalse(c.batDau()); assertEquals(0, calls)
        safe = true; assertTrue(c.batDau()); safe = false
        assertEquals(KetQuaXoaKey.DANG_BAN, c.xacNhan()); assertEquals(0, calls); assertEquals(0, c.buoc)
    }
    @Test fun callbackLoiHoacFalseKhongBaoDaXoaVaPhaiXacNhanLai() {
        for (loi in listOf(false, true)) {
            val c = XacNhanXoaKey({ true }) { if (loi) error("fixture-only") else false }
            c.batDau(); assertEquals(KetQuaXoaKey.LOI, c.xacNhan())
            assertEquals(KetQuaXoaKey.CHUA_XAC_NHAN, c.xacNhan())
        }
    }
    @Test fun guardTrangThaiThatKhongDuaVaoChiNhayNutDung() {
        val idle = TrangThaiPhien()
        assertTrue(XacNhanXoaKey.coTheXoa(idle))
        assertTrue(XacNhanXoaKey.coTheXoa(idle.copy(phien = Phien.DA_DUNG)))
        assertFalse(XacNhanXoaKey.coTheXoa(idle.copy(phien = Phien.DANG_CHAY)))
        assertFalse(XacNhanXoaKey.coTheXoa(idle.copy(phien = Phien.DA_DUNG, donDep = true)))
        assertFalse(XacNhanXoaKey.coTheXoa(idle.copy(luot = Luot.NOI)))
        assertFalse(XacNhanXoaKey.coTheXoa(idle.copy(chiaSe = ChiaSe.CHUA_XAC_NHAN)))
    }
}
