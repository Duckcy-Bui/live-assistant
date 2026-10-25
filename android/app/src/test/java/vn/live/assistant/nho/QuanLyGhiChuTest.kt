package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import vn.live.assistant.brain.memory.*
import java.nio.file.Files

class QuanLyGhiChuTest {
    @get:Rule val tmp = TemporaryFolder()
    private var now = 1_800_000_000L
    private var mono = 100L
    private val c = NoteContent("Việc đang làm", "Kiểm ghi chú", listOf(DoneItem("Đã đọc", "assistant_said")),
        listOf("Kiểm lại"), "Chạy kiểm thử", emptyList())
    private val scope = NoteScope("manual", 1, 2, 1, 0, 0)
    private fun id(n: Int) = "%032x".format(n)
    private fun store(d: JvmNoteFiles, on: Boolean = true) = MemoryNoteStore(d, on) { now }
    private fun seed(s: MemoryNoteStore, profile: String = "chung", n: Int = 1): MemoryNote {
        var rows = s.list(profile)
        if (!rows.state.enabled) { s.setProfileEnabled(profile, true, rows.state.epoch); rows = s.list(profile) }
        return s.save(profile, id(n), "s$n", c, scope, rows.state.epoch, 0, true).note
    }
    private fun ui(s: MemoryNoteStore, on: Boolean = true, allow: () -> Boolean = { on }) = QuanLyGhiChu(s, on, allow) { mono }
    private fun error(code: String, block: () -> Unit) {
        try { block(); fail(code) } catch (e: NoteError) { assertEquals(code, e.code) }
    }
    @Test fun offDocXoaKhongTaoKhoVaKhongSua() {
        val d = JvmNoteFiles(tmp.newFolder().toPath()); val u = ui(store(d, false), false)
        assertTrue(u.danhSach("chung").notes.isEmpty()); assertFalse(Files.exists(d.root))
        val note = seed(store(d)); val rows = u.danhSach("chung")
        assertEquals(note, u.xem("chung", note.id).note)
        error("master_disabled") { u.luu(u.xem("chung", note.id), c) }
        error("master_disabled") { u.batHoSo("code", true, 0) }
        val token = u.buocHai(u.batDauXoa("chung", rows, note.id)); u.xoa(token)
        assertTrue(u.danhSach("chung").notes.isEmpty())
    }
    @Test fun haiBuocBatBuocTokenMotLanVaHuy() {
        val s = store(JvmNoteFiles(tmp.newFolder().toPath())); seed(s); val u = ui(s)
        var t = u.batDauXoa("chung", u.danhSach("chung"))
        error("confirmation_required") { u.xoa(t) }
        assertEquals(1, u.danhSach("chung").notes.size)
        t = u.buocHai(u.batDauXoa("chung", u.danhSach("chung"))); u.huyXoa()
        error("confirmation_required") { u.xoa(t) }
        t = u.buocHai(u.batDauXoa("chung", u.danhSach("chung"))); u.xoa(t)
        error("confirmation_required") { u.xoa(t) }
    }
    @Test fun hetHanNamPhutTinhTuBuocDauVaDongHoLuiChan() {
        val s = store(JvmNoteFiles(tmp.newFolder().toPath())); seed(s); val u = ui(s)
        val t = u.batDauXoa("chung", u.danhSach("chung")); mono += 299_999
        val two = u.buocHai(t); mono++
        error("confirmation_required") { u.xoa(two) }
        val back = u.batDauXoa("chung", u.danhSach("chung")); mono--
        error("confirmation_required") { u.buocHai(back) }
        assertEquals(1, u.danhSach("chung").notes.size)
    }
    @Test fun tokenKhoacHoSoMoiVoHieuTokenCuKhongXoaNham() {
        val s = store(JvmNoteFiles(tmp.newFolder().toPath())); seed(s); seed(s, "code"); val u = ui(s)
        val old = u.buocHai(u.batDauXoa("chung", u.danhSach("chung")))
        u.batDauXoa("code", u.danhSach("code"))
        error("confirmation_required") { u.xoa(old) }
        assertEquals(1, u.danhSach("chung").notes.size); assertEquals(1, u.danhSach("code").notes.size)
    }
    @Test fun epochDoiKhongTuRetryXoaTatCaHoacSua() {
        val s = store(JvmNoteFiles(tmp.newFolder().toPath())); val a = seed(s); val u = ui(s)
        val read = u.xem("chung", a.id)
        val t = u.buocHai(u.batDauXoa("chung", u.danhSach("chung")))
        seed(s, n = 2)
        error("stale_epoch") { u.xoa(t) }; error("stale_epoch") { u.luu(read, c) }
        assertEquals(2, u.danhSach("chung").notes.size)
    }
    @Test fun xoaMotVaCaHoSoKhongDongHoSoKhac() {
        val s = store(JvmNoteFiles(tmp.newFolder().toPath())); seed(s); seed(s, n=2); seed(s, "code"); val u = ui(s)
        u.xoa(u.buocHai(u.batDauXoa("chung", u.danhSach("chung"), id(1))))
        assertEquals(listOf(id(2)), u.danhSach("chung").notes.map { it.id })
        u.xoa(u.buocHai(u.batDauXoa("chung", u.danhSach("chung"))))
        assertTrue(u.danhSach("chung").notes.isEmpty()); assertEquals(1, u.danhSach("code").notes.size)
    }
    @Test fun loiGiuaXoaKhongTraThanhCongVaKhongLapToken() {
        val d = JvmNoteFiles(tmp.newFolder().toPath()); val s=store(d); seed(s); val u=ui(s)
        val t=u.buocHai(u.batDauXoa("chung",u.danhSach("chung")))
        d.beforeDelete = { throw NoteError("delete_failed") }
        error("delete_failed") { u.xoa(t) }; error("confirmation_required") { u.xoa(t) }
        assertEquals(1,u.danhSach("chung").notes.size)
    }
    @Test fun suaGiuNguonScopeSessionVaChiXacNhanMoiGiaHan() {
        val s=store(JvmNoteFiles(tmp.newFolder().toPath())); val a=seed(s); val u=ui(s)
        now += 86400
        val read=u.xem("chung",a.id)
        assertEquals(a.expiresAt,read.note.expiresAt)
        val saved=u.luu(read,c.copy(goal="Đã kiểm xong")).note
        assertEquals(a.scope,saved.scope); assertEquals(a.sessionId,saved.sessionId)
        assertEquals(a.content.done,saved.content.done); assertEquals(a.revision+1,saved.revision)
        assertEquals(now+RETENTION_SECONDS,saved.expiresAt)
        error("stale_epoch") { u.luu(read,c) }
    }
    @Test fun tatCoTrongKhiSuaChanGhiVanXemXoaDuoc() {
        val s=store(JvmNoteFiles(tmp.newFolder().toPath())); val a=seed(s); var allowed=true
        val u=ui(s,true) { allowed }; val read=u.xem("chung",a.id); allowed=false
        error("master_disabled") { u.luu(read,c) }
        assertEquals(a,u.xem("chung",a.id).note)
        u.xoa(u.buocHai(u.batDauXoa("chung",u.danhSach("chung"))))
        assertTrue(u.danhSach("chung").notes.isEmpty())
    }
    @Test fun profileOffVanDocXoaNhungKhongLuu() {
        val s=store(JvmNoteFiles(tmp.newFolder().toPath())); val a=seed(s); val u=ui(s)
        u.batHoSo("chung",false,u.danhSach("chung").state.epoch)
        val read=u.xem("chung",a.id); assertFalse(u.suaDuoc(read.state))
        error("profile_disabled") { u.luu(read,c) }
        u.xoa(u.buocHai(u.batDauXoa("chung",u.danhSach("chung"))))
        assertTrue(u.danhSach("chung").notes.isEmpty())
    }
    @Test fun hetHanKhongHienVaKhongHoiSinhBanSuaCu() {
        val s=store(JvmNoteFiles(tmp.newFolder().toPath())); val a=seed(s); val u=ui(s)
        val read=u.xem("chung",a.id); now=a.expiresAt
        assertTrue(u.danhSach("chung").notes.isEmpty())
        error("stale_epoch") { u.luu(read,c) }
        assertTrue(u.danhSach("chung").notes.isEmpty())
    }
    @Test fun formThemBotMucGiuNguonCuKhongDoiThanhDaLam() {
        val form=BanSuaGhiChu.mo(c)
        assertEquals(3,form.done.size); assertEquals(2,form.pending.size); assertEquals(2,form.uncertain.size)
        val saved=BanSuaGhiChu.noiDung(form.copy(done=form.done.mapIndexed { i,d -> if(i==1) d.copy(text="Tôi tự ghi") else d }))
        assertEquals(listOf("assistant_said","user_reported"),saved.done.map { it.source })
        assertEquals(c.pending,saved.pending); assertTrue(saved.uncertain.isEmpty())
    }
}
