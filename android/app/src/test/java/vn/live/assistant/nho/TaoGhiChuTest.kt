package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import vn.live.assistant.brain.memory.*
import java.nio.file.Files

class TaoGhiChuTest {
    @get:Rule val tmp = TemporaryFolder()
    private var now = 1_800_000_000L
    private var mono = 100L
    private val c = NoteContent("Việc tự ghi", "Kiểm bản mới", listOf(DoneItem("Đã đọc", "user_reported")),
        listOf("Kiểm tiếp"), "Chạy thử", listOf("Chưa rõ"))
    private val scope = NoteScope("manual", 0, 0, 0, 0, 0)
    private fun disk() = JvmNoteFiles(tmp.newFolder().toPath())
    private fun store(d: NoteFiles, enabled: Boolean = true) = MemoryNoteStore(d, enabled) { now }
    private fun ui(s: MemoryNoteStore, enabled: Boolean = true, allowed: () -> Boolean = { enabled }) = TaoGhiChu(s,enabled,allowed) { mono }
    private fun enable(s: MemoryNoteStore, p: String = "chung") = s.setProfileEnabled(p,true,s.list(p).state.epoch)
    private fun seed(s: MemoryNoteStore, n: Int, p: String = "chung") = s.save(p,"%032x".format(n),"seed-$n",c,scope,s.list(p).state.epoch,0,true)
    private fun error(code: String, action: () -> Unit) {
        try { action(); fail(code) } catch(e: NoteError) { assertEquals(code,e.code) }
    }
    @Test fun macDinhOffKhongMoNhapsHayTaoKho() {
        val d=disk(); val s=store(d,false); val u=TaoGhiChu(s)
        error("master_disabled") { u.mo("chung") }; assertFalse(Files.exists(d.root))
        val on=store(d); val app=ui(on)
        error("profile_disabled") { app.mo("chung") }
        assertTrue(on.list("chung").notes.isEmpty())
    }
    @Test fun moNhapsVaHuyXacNhanKhongGhiXacNhanMoiGhiMotBan() {
        val s=store(disk()); enable(s); val u=ui(s); val draft=u.mo("chung")
        assertTrue(s.list("chung").notes.isEmpty())
        val old=u.xacNhan(draft,c); assertTrue(s.list("chung").notes.isEmpty())
        u.huyXacNhan(); error("confirmation_required") { u.luu(old) }
        assertTrue(s.list("chung").notes.isEmpty())
        val saved=u.luu(u.xacNhan(draft,c)).note
        assertEquals(1,s.list("chung").notes.size); assertEquals(c,saved.content)
        assertEquals(scope,saved.scope); assertEquals("manual-${saved.id}",saved.sessionId)
        assertEquals(now+RETENTION_SECONDS,saved.expiresAt); assertEquals(1L,saved.revision)
        error("confirmation_required") { u.luu(old) }
    }
    @Test fun nguonTuGhiKhongNhanNguonGiaVaBanXacNhanKhongBiDoiList() {
        val s=store(disk()); enable(s); val u=ui(s); val draft=u.mo("chung")
        val done=mutableListOf(DoneItem("Tự nhập", "assistant_said")); val pending=mutableListOf("Còn kiểm")
        val t=u.xacNhan(draft,c.copy(done=done,pending=pending)); done.clear(); pending.clear()
        val saved=u.luu(t).note
        assertEquals(listOf(DoneItem("Tự nhập","user_reported")),saved.content.done)
        assertEquals(listOf("Còn kiểm"),saved.content.pending)
    }
    @Test fun huyBanDoiHoSoVaTokenHetHanChanGhi() {
        val s=store(disk()); enable(s); enable(s,"code"); val u=ui(s)
        val first=u.xacNhan(u.mo("chung"),c); u.mo("code")
        error("confirmation_required") { u.luu(first) }
        val second=u.xacNhan(u.mo("code"),c); mono+=300_000
        error("confirmation_required") { u.luu(second) }
        val third=u.xacNhan(u.mo("chung"),c); u.huy()
        error("confirmation_required") { u.luu(third) }
        assertTrue(s.list("chung").notes.isEmpty()); assertTrue(s.list("code").notes.isEmpty())
    }
    @Test fun coTatSauKhiMoHoacXacNhanKhongLuu() {
        val s=store(disk()); enable(s); var allowed=true; val u=ui(s) { allowed }
        val draft=u.mo("chung"); allowed=false
        error("master_disabled") { u.xacNhan(draft,c) }
        allowed=true; val t=u.xacNhan(draft,c); allowed=false
        error("master_disabled") { u.luu(t) }
        assertTrue(s.list("chung").notes.isEmpty())
    }
    @Test fun hoSoTatSauXacNhanKhongLuu() {
        val s=store(disk()); enable(s); val u=ui(s); val t=u.xacNhan(u.mo("chung"),c)
        s.setProfileEnabled("chung",false,s.list("chung").state.epoch)
        error("profile_disabled") { u.luu(t) }; assertTrue(s.list("chung").notes.isEmpty())
    }
    @Test fun du20ChanMoVaGiuToanBoBanCu() {
        val s=store(disk()); enable(s); for(n in 1..20) seed(s,n)
        val before=s.list("chung").notes; val u=ui(s)
        error("profile_full") { u.mo("chung") }
        assertEquals(before,s.list("chung").notes)
        enable(s,"code"); u.luu(u.xacNhan(u.mo("code"),c))
        assertEquals(before,s.list("chung").notes); assertEquals(1,s.list("code").notes.size)
    }
    @Test fun banThu20DuocLuuBan21KhongDuocGoiPrune() {
        val s=store(disk()); enable(s); for(n in 1..19) seed(s,n)
        val before=s.list("chung").notes; val u=ui(s); val saved=u.luu(u.xacNhan(u.mo("chung"),c))
        assertEquals(20,s.list("chung").notes.size)
        assertTrue(s.list("chung").notes.containsAll(before)); assertEquals(0,saved.removed)
        error("profile_full") { u.mo("chung") }
    }
    @Test fun du20SauKhiMoNhapsHoacXacNhanKhongXoaBanCu() {
        val s=store(disk()); enable(s); for(n in 1..19) seed(s,n); val u=ui(s)
        val draft=u.mo("chung"); val t=u.xacNhan(draft,c); seed(s,20)
        val before=s.list("chung").notes
        error("profile_full") { u.luu(t) }; assertEquals(before,s.list("chung").notes)
        error("profile_full") { u.xacNhan(draft,c) } // nháp còn đó, chỉ chặn vì đủ bản, không tự tạo lại.
    }
    @Test fun writerChenGiuaCheckVaSaveBiEpochChanKhongPrune() {
        val d=disk(); val other=store(d); enable(other); for(n in 1..19) seed(other,n)
        var calls=0; var armed=false
        val race=object: NoteFiles {
            override fun <T> access(create: Boolean, block: (NoteDirectory)->T): T? {
                if(armed && ++calls==2) { armed=false; seed(other,20) }
                return d.access(create,block)
            }
        }
        val u=ui(store(race)); val t=u.xacNhan(u.mo("chung"),c); val before=other.list("chung").notes
        armed=true
        error("stale_epoch") { u.luu(t) }
        assertEquals(20,other.list("chung").notes.size); assertTrue(other.list("chung").notes.containsAll(before))
        assertFalse(other.list("chung").notes.any { it.id==t.ban.id })
    }
    @Test fun danhSachDoiKhongDayVanChanKhongTuLayEpochMoi() {
        val s=store(disk()); enable(s); val u=ui(s); val t=u.xacNhan(u.mo("chung"),c)
        seed(s,1); error("stale_epoch") { u.luu(t) }
        assertEquals(1,s.list("chung").notes.size)
    }
    @Test fun noiDungBiChanGiuNhapsChoSuaVaXacNhanMoi() {
        val s=store(disk()); enable(s); val u=ui(s); val draft=u.mo("chung")
        val bad=u.xacNhan(draft,c.copy(goal="password=fixture-only"))
        error("unsafe_content") { u.luu(bad) }; assertTrue(s.list("chung").notes.isEmpty())
        assertEquals(c,u.luu(u.xacNhan(draft,c)).note.content)
    }
    @Test fun ghiHoacReadbackLoiKhongTuTaoBanMoiVaKhongTaiDungToken() {
        val d=disk(); val s=store(d); enable(s); val u=ui(s); val draft=u.mo("chung"); val t=u.xacNhan(draft,c)
        d.afterReplace={ name -> if(name=="${draft.id}.json") throw NoteError("verify_failed") }
        error("verify_failed") { u.luu(t) }; d.afterReplace={}
        error("confirmation_required") { u.luu(t) }; error("confirmation_required") { u.xacNhan(draft,c) }
        assertEquals(1,s.list("chung").notes.size) // file có thể đã ghi, không giả thất bại là chưa có gì.
    }
    @Test fun noteHetHanDuocDonVaClockLuiKhongTuKhoaTao() {
        val s=store(disk()); enable(s); for(n in 1..20) seed(s,n)
        now+=RETENTION_SECONDS; val u=ui(s); val draft=u.mo("chung")
        assertTrue(s.list("chung").notes.isEmpty()); now-=86400
        val saved=u.luu(u.xacNhan(draft,c))
        assertTrue(saved.clockRollback); assertEquals(1,s.list("chung").notes.size)
    }
}
