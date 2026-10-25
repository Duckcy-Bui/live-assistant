package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import vn.live.assistant.brain.memory.*
import java.nio.file.Files

/** Phần controller xoá vẫn hoạt động khi UI đã có snapshot trước khi note bị chặn.
 * Không chứng minh màn mở mới lấy được snapshot; probe đỏ riêng kiểm đường đó. */
class QuanLyGhiChuUnsafeDeleteTest {
    @get:Rule val tmp = TemporaryFolder()
    private fun fixture() = UnsafeDeleteFixture(tmp.newFolder().toPath())

    @Test fun xoaMotTuSnapshotCuKhongDocNoiDungUnsafeVaKhongChamBanKhac() {
        val f = fixture(); f.seed(1); f.seed(2); f.seed(3, "code")
        val snapshot = f.ui.danhSach("chung")
        val token = f.confirm(snapshot, f.id(1))
        f.makeUnsafe(1)
        f.disk.beforeDelete = { assertEquals("${f.id(1)}.json", it) }
        val state = f.ui.xoa(token)
        assertEquals(snapshot.state.epoch + 1, state.epoch)
        assertFalse(Files.exists(f.path(1)))
        assertTrue(Files.exists(f.path(2))); assertTrue(Files.exists(f.path(3, "code")))
        assertEquals(listOf(f.id(2)), f.ui.danhSach("chung").notes.map { it.id })
        expectCode("confirmation_required") { f.ui.xoa(token) }
    }
    @Test fun masterTatXoaCaHoSoTuSnapshotCuKeCaUnsafeKhongDocClock() {
        val f = fixture(); f.seed(1); f.seed(2); f.seed(3, "code")
        val offStore = MemoryNoteStore(f.disk, false) { error("delete must not read wall clock") }
        val offUi = QuanLyGhiChu(offStore, false, { false }, { 100L })
        val snapshot = f.ui.danhSach("chung")
        f.makeUnsafe(1)
        val state = offUi.xoa(f.confirm(snapshot, controller = offUi))
        assertEquals(snapshot.state.epoch + 1, state.epoch)
        assertFalse(Files.exists(f.path(1))); assertFalse(Files.exists(f.path(2)))
        assertTrue(Files.exists(f.path(3, "code")))
    }
    @Test fun unsafeKhongBoQuaXacNhanHaiBuocVaHuy() {
        val f = fixture(); f.seed(1); val snapshot = f.ui.danhSach("chung")
        val raw = f.makeUnsafe(1); val before = f.epochBytes()
        val one = f.ui.batDauXoa("chung", snapshot, f.id(1))
        expectCode("confirmation_required") { f.ui.xoa(one) }
        val two = f.confirm(snapshot, f.id(1)); f.ui.huyXoa()
        expectCode("confirmation_required") { f.ui.xoa(two) }
        assertArrayEquals(raw, Files.readAllBytes(f.path(1)))
        assertArrayEquals(before, f.epochBytes())
    }
    @Test fun unsafeKhongBoQuaEpochVaKhongTuRetryXoaBanMoi() {
        val f = fixture(); f.seed(1); val snapshot = f.ui.danhSach("chung")
        val token = f.confirm(snapshot)
        f.seed(2) // Writer hợp lệ đổi epoch trước khi note1 bị policy chặn.
        val raw = f.makeUnsafe(1); val before = f.epochBytes()
        expectCode("stale_epoch") { f.ui.xoa(token) }
        expectCode("confirmation_required") { f.ui.xoa(token) }
        assertArrayEquals(raw, Files.readAllBytes(f.path(1)))
        assertArrayEquals(before, f.epochBytes()); assertTrue(Files.exists(f.path(2)))
    }
}
