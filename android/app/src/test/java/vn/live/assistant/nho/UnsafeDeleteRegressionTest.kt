package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import vn.live.assistant.brain.memory.NoteError

/** Mong đợi đúng, ĐỎ trên nền5be994b0; chỉ copy vào archive/probe khi chạy riêng.
 * Không ignore/xfail hoặc đổi expectation thành giữ lỗi; không nằm suite xanh thông thường. */
class UnsafeDeleteRegressionTest {
    @get:Rule val tmp = TemporaryFolder()
    private fun fixture() = UnsafeDeleteFixture(tmp.newFolder().toPath())

    @Test fun moMoiVanLayDuocXacNhanXoaHoSoCoNoteUnsafe() {
        val f = fixture(); f.seed(1); f.seed(2); f.makeUnsafe(1)
        val request = DocDanhSachGhiChu().batDau("chung")
        val loaded = request.thanhCong(request, f.ui.danhSach("chung"))
        val token = f.confirm(requireNotNull(loaded.ketQua))
        f.ui.xoa(token)
        assertFalse(Files.exists(f.path(1))); assertFalse(Files.exists(f.path(2)))
    }
    @Test fun moMoiChiCoNoteUnsafeVanLayDuocXacNhanXoaHoSo() {
        val f = fixture(); f.seed(1); f.makeUnsafe(1)
        val rows = f.ui.danhSach("chung")
        f.ui.xoa(f.confirm(rows))
        assertFalse(Files.exists(f.path(1)))
    }
    @Test fun noteUnsafeKhongLamVoHieuHan30NgayCuaCaKho() {
        val f = fixture(); val unsafe = f.seed(1); val safe = f.seed(2)
        f.makeUnsafe(1); f.now = maxOf(unsafe.expiresAt, safe.expiresAt)
        val error = try { f.store.cleanupExpired(); null } catch (e: NoteError) { e.code }
        assertFalse("unsafe file retained; cleanup=$error; safe file retained=${Files.exists(f.path(2))}",
            Files.exists(f.path(1)))
        assertFalse(Files.exists(f.path(2)))
    }
}
