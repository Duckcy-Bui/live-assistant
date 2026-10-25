package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import vn.live.assistant.brain.memory.*
import java.nio.file.Files

/** State/adapter UI thật + controller/kho thật trên POSIX tạm, không dựng Compose/device. */
class GhiChuKhongHienThiTest {
    @get:Rule val tmp = TemporaryFolder()
    private fun fixture() = UnsafeDeleteFixture(tmp.newFolder().toPath())
    private val content = NoteContent("Ghi chú mới", "Kiểm giới hạn", emptyList(), emptyList(), "Kiểm lại", emptyList())
    private fun creator(f: UnsafeDeleteFixture) = TaoGhiChu(f.store, true, { true }, { 100L })
    private fun load(f: UnsafeDeleteFixture): DocDanhSachGhiChu {
        val request = DocDanhSachGhiChu().batDau("chung")
        return request.thanhCong(request, f.ui.danhSach("chung"))
    }

    @Test fun chiCoMucKhongHienThiKhongBaoRongVaLoiDocKhongTaoHangGia() {
        val f = fixture(); f.seed(1); f.makeUnsafe(1)
        val state = load(f); val rows = state.ketQua!!
        assertFalse(state.hienRong); assertTrue(rows.notes.isEmpty())
        assertEquals(1, rows.tongSoGhiChu)
        assertEquals(listOf(UnavailableNote(f.id(1), "chung")), rows.unavailable)
        val retry = state.batDau("chung")
        assertNull(retry.ketQua); assertFalse(retry.hienRong)
        val failed = retry.thatBai(retry)
        assertNull(failed.ketQua); assertFalse(failed.hienRong)
    }
    @Test fun hoSoTronDemCaHaiLoaiVaMoHopKhongTuXoa() {
        val f = fixture(); f.seed(1); f.seed(2); val raw = f.makeUnsafe(1)
        val before = f.epochBytes(); val rows = load(f).ketQua!!
        val dialog = XacNhanXoaGhiChu.mo(f.ui, "chung", rows)
        assertTrue(dialog.tatCa); assertEquals(2, dialog.soLuong); assertEquals(1, dialog.soKhongHienThi)
        assertEquals("Xóa 2 ghi chú của hồ sơ Chung trên điện thoại? Hồ sơ vẫn được giữ lại.\n" +
            "Trong số này có 1 ghi chú không hiển thị được.", dialog.noiDung("Chung"))
        assertFalse(dialog.noiDung("Chung").contains(f.id(1)))
        assertArrayEquals(before, f.epochBytes()); assertArrayEquals(raw, Files.readAllBytes(f.path(1)))
        f.ui.xoa(dialog.token)
        assertFalse(Files.exists(f.path(1))); assertFalse(Files.exists(f.path(2)))
    }
    @Test fun masterOffMucKhongHienThiChiXoaBanDuocChonHaiBuoc() {
        val f = fixture(); f.seed(1); f.seed(2); f.seed(3, "code"); val raw = f.makeUnsafe(1)
        val off = QuanLyGhiChu(MemoryNoteStore(f.disk, false) { f.now }, false, { false }, { 100L })
        val rows = off.danhSach("chung")
        val dialog = XacNhanXoaGhiChu.mo(off, "chung", rows, f.id(1))
        assertFalse(dialog.tatCa); assertEquals(1, dialog.soLuong); assertEquals(1, dialog.soKhongHienThi)
        assertEquals("Xóa ghi chú này khỏi hồ sơ Chung trên điện thoại?", dialog.noiDung("Chung"))
        assertArrayEquals(raw, Files.readAllBytes(f.path(1)))
        off.xoa(dialog.token)
        assertFalse(Files.exists(f.path(1))); assertTrue(Files.exists(f.path(2)))
        assertTrue(Files.exists(f.path(3, "code")))
        expectCode("confirmation_required") { off.xoa(dialog.token) }
    }
    @Test fun huyXacNhanMucKhongHienThiKhongDoiByteEpoch() {
        val f = fixture(); f.seed(1); val raw = f.makeUnsafe(1); val before = f.epochBytes()
        val dialog = XacNhanXoaGhiChu.mo(f.ui, "chung", load(f).ketQua!!, f.id(1))
        f.ui.huyXoa()
        expectCode("confirmation_required") { f.ui.xoa(dialog.token) }
        assertArrayEquals(before, f.epochBytes()); assertArrayEquals(raw, Files.readAllBytes(f.path(1)))
    }
    @Test fun soLuongHopXacNhanChotTheoSnapshotKhongLayDanhSachMoi() {
        val f = fixture(); f.seed(1); f.seed(2); f.makeUnsafe(1)
        val dialog = XacNhanXoaGhiChu.mo(f.ui, "chung", load(f).ketQua!!)
        f.seed(3)
        assertEquals(3, f.ui.danhSach("chung").tongSoGhiChu)
        assertEquals(2, dialog.soLuong); assertEquals(1, dialog.soKhongHienThi)
        expectCode("stale_epoch") { f.ui.xoa(dialog.token) }
        expectCode("confirmation_required") { f.ui.xoa(dialog.token) }
        for (n in 1..3) assertTrue(Files.exists(f.path(n)))
    }
    @Test fun chiMucKhongHienThiVanXoaToanBoKhongCanBanDocDuoc() {
        val f = fixture(); f.seed(1); f.seed(2); f.makeUnsafe(1); f.makeUnsafe(2)
        val dialog = XacNhanXoaGhiChu.mo(f.ui, "chung", load(f).ketQua!!)
        assertEquals(2, dialog.soLuong); assertEquals(2, dialog.soKhongHienThi)
        f.ui.xoa(dialog.token)
        assertTrue(load(f).hienRong)
    }
    @Test fun count20ChanControllerMoNhapTruocMoiGhiKhongPruneBanCu() {
        val f = fixture(); for (n in 1..20) f.seed(n); f.makeUnsafe(1)
        val rows = load(f).ketQua!!
        assertEquals(19, rows.notes.size); assertEquals(1, rows.unavailable.size)
        assertEquals(MAX_NOTES, rows.tongSoGhiChu)
        val before = (1..20).associateWith { Files.readAllBytes(f.path(it)).toList() }
        val epoch = f.epochBytes(); var writes = 0; var deletes = 0
        f.disk.beforeReplace = { writes++ }; f.disk.beforeDelete = { deletes++ }
        expectCode("profile_full") { creator(f).mo("chung") }
        assertEquals(0, writes); assertEquals(0, deletes); assertArrayEquals(epoch, f.epochBytes())
        assertEquals(before, (1..20).associateWith { Files.readAllBytes(f.path(it)).toList() })
    }
    @Test fun count20KiemLaiKhiXacNhanNhapDaMoTruocDo() {
        val f = fixture(); for (n in 1..19) f.seed(n)
        val c = creator(f); val draft = c.mo("chung")
        f.seed(20); f.makeUnsafe(1)
        expectCode("profile_full") { c.xacNhan(draft, content) }
        assertEquals(20, f.ui.danhSach("chung").tongSoGhiChu)
    }
    @Test fun count20KiemLaiNgayTruocLuuKhongGhiBan21() {
        val f = fixture(); for (n in 1..19) f.seed(n)
        val c = creator(f); val token = c.xacNhan(c.mo("chung"), content)
        f.seed(20); f.makeUnsafe(1)
        val before = (1..20).associateWith { Files.readAllBytes(f.path(it)).toList() }; val epoch = f.epochBytes()
        var writes = 0; var deletes = 0
        f.disk.beforeReplace = { writes++ }; f.disk.beforeDelete = { deletes++ }
        expectCode("profile_full") { c.luu(token) }
        assertEquals(0, writes); assertEquals(0, deletes); assertArrayEquals(epoch, f.epochBytes())
        assertEquals(before, (1..20).associateWith { Files.readAllBytes(f.path(it)).toList() })
    }
    @Test fun profileOffVanXoaMucKhongHienThiKhongBatLaiNho() {
        val f = fixture(); f.seed(1)
        f.ui.batHoSo("chung", false, f.ui.danhSach("chung").state.epoch)
        f.makeUnsafe(1); val rows = load(f).ketQua!!
        assertFalse(rows.state.enabled)
        val dialog = XacNhanXoaGhiChu.mo(f.ui, "chung", rows, f.id(1))
        val after = f.ui.xoa(dialog.token)
        assertFalse(after.enabled); assertFalse(Files.exists(f.path(1)))
    }
    @Test fun countVaHangKhongLapMetadataTrungIdKhacTapXoaCuaController() {
        val f = fixture(); f.seed(1); f.seed(2); f.makeUnsafe(1)
        val rows = load(f).ketQua!!
        val repeated = rows.copy(unavailable = rows.unavailable + rows.unavailable)
        val dialog = XacNhanXoaGhiChu.mo(f.ui, "chung", repeated)
        assertEquals(2, repeated.tongSoGhiChu); assertEquals(1, repeated.mucKhongHienThi.size)
        assertEquals(2, dialog.soLuong); assertEquals(1, dialog.soKhongHienThi)
        f.ui.xoa(dialog.token)
        assertFalse(Files.exists(f.path(1))); assertFalse(Files.exists(f.path(2)))
    }
}
