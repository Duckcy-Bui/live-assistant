package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Test

class QaVoiceLockTest {
    @Test fun pauseResumeAfterBusyCannotBypassGlobalLock() {
        val lock = KhoaNhanDang()
        val timer = HenGioGia()
        val bo1 = BoNhanDangGia()
        val bo2 = BoNhanDangGia()
        val p1 = PhienNghe(bo1, timer, guiLuot = {}, khoa = lock)
        val p2 = PhienNghe(bo2, timer, guiLuot = {}, khoa = lock)
        try {
            p1.batDau()
            p2.batDau()
            assertEquals(TrangThaiNghe.LOI, p2.trangThai)
            assertEquals(0, bo2.batDau)
            p2.tamDung()
            p2.tiepTuc()
            assertEquals("Tạm dừng/tiếp tục không phải đường đi vòng khoá", 0, bo2.batDau)
            assertEquals(p1, lock.dangGiu)
        } finally { p1.dung(); p2.dung() }
    }

    @Test fun twoSessionsAndA2TokenCannotReleaseEachOthersOwnership() {
        val lock = KhoaNhanDang()
        val a2 = Any()
        val bo1 = BoNhanDangGia()
        val bo2 = BoNhanDangGia()
        val timer = HenGioGia()
        val p1 = PhienNghe(bo1, timer, guiLuot = {}, khoa = lock)
        val p2 = PhienNghe(bo2, timer, guiLuot = {}, khoa = lock)
        try {
            p1.batDau()
            p2.batDau()
            assertEquals(0, bo2.batDau)
            assertEquals(TrangThaiNghe.LOI, p2.trangThai)
            p2.dung()
            assertEquals(p1, lock.dangGiu)
            p1.tamDung()
            assertEquals(false, lock.lay(a2))
            p1.dung()
            assertEquals(true, lock.lay(a2))
            p2.batDau()
            assertEquals(0, bo2.batDau)
            lock.tra(p2)
            assertEquals(a2, lock.dangGiu)
            lock.tra(a2)
            p2.batDau()
            assertEquals(1, bo2.batDau)
            bo2.ban(SuKienNhan.Loi("insufficient_permissions"))
            assertEquals(null, lock.dangGiu)
            p1.batDau()
            assertEquals(p1, lock.dangGiu)
        } finally { p1.dung(); p2.dung(); lock.tra(a2) }
    }
}
