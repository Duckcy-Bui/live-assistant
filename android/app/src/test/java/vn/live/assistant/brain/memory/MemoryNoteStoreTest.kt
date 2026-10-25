package vn.live.assistant.brain.memory

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.attribute.PosixFilePermissions as P
import java.util.concurrent.Executors
import java.util.concurrent.Callable

class MemoryNoteStoreTest {
    @get:Rule val tmp = TemporaryFolder()
    private var now = 1_800_000_000L
    private fun disk() = JvmNoteFiles(tmp.newFolder().toPath())
    private val content = NoteContent("Việc đang làm", "Kiểm kho ghi chú", listOf(DoneItem("Đã mở dự án", "user_reported")),
        listOf("Chưa kiểm xong"), "Chạy kiểm thử", listOf("Chưa rõ thiết bị"))
    private val scope = NoteScope("manual", 10, 20, 2, 0, 0)
    private fun store(d: JvmNoteFiles, enabled: Boolean = true) = MemoryNoteStore(d, enabled) { now }
    private fun id(n: Int) = "%032x".format(n)
    private fun enabled(s: MemoryNoteStore, p: String = "chung") = s.setProfileEnabled(p, true, s.list(p).state.epoch)
    private fun save(s: MemoryNoteStore, n: Int, p: String = "chung") = s.save(p,id(n),"s$n",content,scope,s.list(p).state.epoch,0,true)
    private fun error(code: String, action: () -> Unit) {
        try { action(); fail("expected $code") } catch(e: NoteError) { assertEquals(code,e.code); assertEquals(code,e.message); assertNull(e.cause) }
    }
    @Test fun defaultOffKhongTaoKhoHayGhiVaProfileCungOff() {
        val d=disk(); val s=MemoryNoteStore(d)
        assertTrue(s.list("chung").notes.isEmpty()); assertFalse(Files.exists(d.root))
        s.deleteAll("chung",0,true); assertFalse(Files.exists(d.root))
        error("master_disabled") { s.setProfileEnabled("chung",true,0) }
        error("master_disabled") { save(s,1) }
        val on=store(d); assertFalse(on.list("chung").state.enabled)
        error("profile_disabled") { save(on,1) }
    }
    @Test fun tepTamGhiDoDuocDonKhiMoKhoKeCaOff() {
        val d=disk(); val s=store(d); enabled(s); val note=save(s,1)
        val name=".tmp-${id(99)}"
        val temp=d.root.resolve("chung/$name")
        Files.createFile(temp,P.asFileAttribute(P.fromString("rw-------")))
        Files.write(temp,NoteSchema.encode(note.note))
        assertEquals(note.note,store(d,false).get("chung",id(1)).note)
        assertFalse(Files.exists(temp))
    }
    @Test fun offXoaDuocNoteConHanVaTatMoKhongGiaHan() {
        val d=disk(); val on=store(d); enabled(on); val a=save(on,1)
        val off=store(d,false)
        val disabled=off.setProfileEnabled("chung",false,a.state.epoch)
        now-=86400
        val reopened=on.setProfileEnabled("chung",true,disabled.epoch)
        assertEquals(a.note.expiresAt,on.get("chung",id(1)).note.expiresAt)
        val b=on.save("chung",id(1),"s1",content,scope,reopened.epoch,1,true)
        assertTrue(b.clockRollback); assertEquals(a.note.updatedAt,b.note.updatedAt)
        assertEquals(a.note.expiresAt,b.note.expiresAt)
        off.delete("chung",setOf(id(1)),b.state.epoch,true)
        assertTrue(off.list("chung").notes.isEmpty())
    }
    @Test fun bonHoSoDocLapVaNoteKhongTuDoiHoSo() {
        val d=disk(); val s=store(d)
        for(p in MEMORY_PROFILES) { enabled(s,p); save(s,1,p) }
        for(p in MEMORY_PROFILES) { assertEquals(p,s.list(p).notes.single().profileId) }
        val target=d.root.resolve("chung/${id(1)}.json")
        Files.write(target,Files.readAllBytes(d.root.resolve("code/${id(1)}.json")))
        error("invalid_file") { s.list("chung") }
    }
    @Test fun gioXoaLuiKhongKhoaNguoiDung() {
        val d=disk(); val s=store(d); enabled(s); val a=save(s,1)
        now-=86400
        store(d,false).deleteAll("chung",a.state.epoch,true)
        assertTrue(store(d,false).list("chung").notes.isEmpty())
    }

    @Test fun matWatermarkKhongTuResetVaVanChoXoaCu() {
        val d=disk(); val s=store(d); enabled(s); val a=save(s,1)
        Files.delete(d.root.resolve(".meta.json"))
        error("invalid_state") { s.list("chung") }
        s.deleteAll("chung",a.state.epoch,true)
        assertFalse(Files.exists(d.root.resolve("chung/${id(1)}.json")))
    }

    @Test fun crudXacNhanEpochRevisionVaMoLai() {
        val d=disk(); val s=store(d); val st=enabled(s)
        error("confirmation_required") { s.save("chung",id(1),"s1",content,scope,st.epoch,0,false) }
        val a=save(s,1); assertEquals(now+RETENTION_SECONDS,a.note.expiresAt)
        error("stale_epoch") { s.save("chung",id(1),"s1",content,scope,st.epoch,1,true) }
        error("stale_revision") { s.save("chung",id(1),"s1",content,scope,a.state.epoch,0,true) }
        now += 10
        val b=s.save("chung",id(1),"s1",content.copy(title="Đã sửa"),scope,a.state.epoch,1,true)
        assertEquals(2L,b.note.revision); assertEquals(a.note.createdAt,b.note.createdAt)
        assertEquals(now+RETENTION_SECONDS,b.note.expiresAt)
        assertEquals(b.note,store(d).get("chung",id(1)).note)
        error("scope_changed") { s.save("chung",id(1),"s1",content,scope.copy(endMs=50),b.state.epoch,2,true) }
        error("session_already_saved") { s.save("chung",id(2),"s1",content,scope,b.state.epoch,0,true) }
        error("confirmation_required") { s.delete("chung",setOf(id(1)),b.state.epoch,false) }
        val removed=s.delete("chung",setOf(id(1)),b.state.epoch,true)
        assertTrue(removed.epoch>b.state.epoch); error("not_found") { s.get("chung",id(1)).note }
        error("stale_epoch") { s.save("chung",id(1),"s1",content,scope,b.state.epoch,0,true) }
    }
    @Test fun offVanXemXoaHetHanKhongGiaHanKhongTaoProfileMoi() {
        val d=disk(); val on=store(d); enabled(on); val a=save(on,1)
        val off=store(d,false); now += 86400
        assertEquals(a.note,off.get("chung",id(1)).note)
        off.list("code"); assertFalse(Files.exists(d.root.resolve("code")))
        val st=off.setProfileEnabled("chung",false,a.state.epoch)
        assertEquals(a.note.expiresAt,off.get("chung",id(1)).note.expiresAt)
        error("master_disabled") { off.save("chung",id(1),"s1",content,scope,st.epoch,1,true) }
        now=a.note.expiresAt
        assertTrue(off.list("chung").notes.isEmpty()); assertFalse(Files.exists(d.root.resolve("chung/${id(1)}.json")))
    }
    @Test fun gioLuiDungWatermarkKhongGiaHanVaHetHanVanDonSauReopen() {
        val d=disk(); val s=store(d); enabled(s); val a=save(s,1)
        now += 86400; s.list("chung") // watermark tiến
        now -= 86400
        val v=store(d).list("chung"); assertTrue(v.clockRollback); assertTrue(store(d).get("chung",id(1)).clockRollback)
        val b=store(d).save("chung",id(1),"s1",content,scope,v.state.epoch,1,true)
        assertTrue(b.clockRollback); assertEquals(a.note.updatedAt+86400,b.note.updatedAt)
        val again=store(d).save("chung",id(1),"s1",content,scope,b.state.epoch,2,true)
        assertEquals(b.note.expiresAt,again.note.expiresAt) // thao tác lặp lúc lùi không tăng thêm hạn
        now=b.note.expiresAt; s.list("code") // dọn cả hồ sơ cũ trước hiển thị
        now-=86400; assertTrue(store(d,false).list("chung").notes.isEmpty())
        // Xóa không gọi clock, kể cả clock provider ném lỗi.
        val noClock=MemoryNoteStore(d,false) { error("must not read clock") }
        noClock.deleteAll("chung",store(d).list("chung").state.epoch,true)
    }
    @Test fun toiDa20MoiProfileVaXoaAllKhongChamProfileKhac() {
        val d=disk(); val s=store(d); enabled(s); enabled(s,"code")
        for(i in 1..21) { now++; save(s,i) }
        assertEquals(20,s.list("chung").notes.size); error("not_found") { s.get("chung",id(1)).note }
        save(s,99,"code"); s.deleteAll("chung",s.list("chung").state.epoch,true)
        assertEquals(1,s.list("code").notes.size); assertTrue(s.list("chung").notes.isEmpty())
    }
    @Test fun cungGiayVanGiuNoteVuaLuuKhiVuot20() {
        val s=store(disk()); enabled(s)
        for(i in 21 downTo 1) { val saved=save(s,i); assertEquals(saved.note,s.get("chung",id(i)).note) }
        assertEquals(20,s.list("chung").notes.size)
    }
    @Test fun permission07000600VaKhongSymlinkHardlinkFifo() {
        val d=disk(); val s=store(d); enabled(s); save(s,1)
        Files.walk(d.root.parent).use { paths -> paths.forEach { p ->
            assertEquals(P.fromString(if(Files.isDirectory(p)) "rwx------" else "rw-------"),Files.getPosixFilePermissions(p))
        } }
        val file=d.root.resolve("chung/${id(1)}.json")
        Files.createLink(d.root.resolve("hard"),file)
        error("unsafe_file") { s.list("chung") }; Files.delete(d.root.resolve("hard"))
        val real=d.root.resolve("real"); Files.move(file,real); Files.createSymbolicLink(file,real)
        error("unsafe_file") { s.list("chung") }; Files.delete(file); Files.move(real,file)
        Files.setPosixFilePermissions(file,P.fromString("rw-r--r--"))
        error("unsafe_file") { s.list("chung") }
        Files.delete(file)
        val fifo=ProcessBuilder("mkfifo","-m","600",file.toString()).start()
        assertTrue(fifo.waitFor(10,java.util.concurrent.TimeUnit.SECONDS)); assertEquals(0,fifo.exitValue())
        error("unsafe_file") { s.list("chung") }
    }
    @Test fun profileSymlinkVaPathTraversalBiChan() {
        val d=disk(); val s=store(d); s.list("chung")
        Files.createSymbolicLink(d.root.resolve("chung"),tmp.newFolder().toPath())
        error("unsafe_directory") { s.list("chung") }
        error("invalid_profile") { s.list("../code") }; error("invalid_id") { s.get("code","../x") }
    }
    @Test fun writeFailEpochDaTangKhongBaoLuuKhongTmp() {
        val d=disk(); val s=store(d); val st=enabled(s)
        d.beforeReplace={ if(it.endsWith("${id(1)}.json")) throw java.io.IOException("PRIVATE") }
        error("storage_error") { save(s,1) }
        assertTrue(s.list("chung").state.epoch>st.epoch); assertTrue(s.list("chung").notes.isEmpty())
        assertFalse(Files.list(d.root.resolve("chung")).use { it.anyMatch { p->p.fileName.toString().startsWith(".tmp-") } })
    }
    @Test fun readbackLoiKhongBaoThanhCongVaXoaNoteHongKhiOff() {
        val d=disk(); val s=store(d); enabled(s)
        d.afterReplace={ if(it=="${id(1)}.json") Files.write(d.root.resolve("chung/$it"),"{}".toByteArray()) }
        error("verify_failed") { save(s,1) }
        val stateFile=NoteSchema.parse(Files.readAllBytes(d.root.resolve("chung/.state.json")))
        val epoch=NoteSchema.num(stateFile["epoch"])
        store(d,false).deleteAll("chung",epoch,true)
        assertTrue(s.list("chung").notes.isEmpty())
    }
    @Test fun loiXoaKhongBaoDaXoaVaFileVanCon() {
        val d=disk(); val s=store(d); enabled(s); val n=save(s,1)
        d.beforeDelete={throw java.io.IOException("PRIVATE")}
        error("storage_error") { s.deleteAll("chung",n.state.epoch,true) }
        assertTrue(Files.exists(d.root.resolve("chung/${id(1)}.json")))
    }
    @Test fun haiInstanceCungEpochChiMotSaveThang() {
        val d=disk(); val s=store(d); val st=enabled(s); val pool=Executors.newFixedThreadPool(2)
        try {
            val outcomes=pool.invokeAll((1..2).map { i -> Callable {
                try { store(d).save("chung",id(i),"s$i",content,scope,st.epoch,0,true); "ok" }
                catch(e:NoteError){e.code}
            }}).map{it.get()}
            assertEquals(listOf("ok","stale_epoch"),outcomes.sorted()); assertEquals(1,s.list("chung").notes.size)
        } finally { pool.shutdownNow() }
    }
    @Test fun fileQuaLonDuplicateKeySaiSchemaVaBiMatKhongEcho() {
        val d=disk(); val s=store(d); enabled(s); save(s,1)
        val file=d.root.resolve("chung/${id(1)}.json")
        val original=Files.readAllBytes(file)
        Files.write(file,ByteArray(8193)); error("file_too_large") { s.get("chung",id(1)).note }
        Files.write(file,"{\"version\":1,\"version\":1}".toByteArray()); error("invalid_file") { s.get("chung",id(1)).note }
        Files.write(file,original)
        error("unsafe_content") { s.save("chung",id(2),"s2",content.copy(goal="password: fixture-only"),scope,s.list("chung").state.epoch,0,true) }
        assertEquals(1,s.list("chung").notes.size)
    }
}
