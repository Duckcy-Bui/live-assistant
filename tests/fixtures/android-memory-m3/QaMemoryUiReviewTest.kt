package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import vn.live.assistant.brain.memory.*
import java.nio.file.Files
import java.nio.file.attribute.PosixFilePermissions

/** Dữ liệu giả trong TemporaryFolder; không gọi Activity/thiết bị hoặc model. */
class QaMemoryUiReviewTest {
    @get:Rule val tmp=TemporaryFolder()
    private val content=NoteContent("Fixture kiểm ghi chú", "Việc giả", listOf(DoneItem("Đã nói", "assistant_said")), emptyList(), "Kiểm lại", emptyList())
    private val scope=NoteScope("manual",1,2,1,0,0)
    private fun code(expected:String,action:()->Unit) {
        try { action(); fail("Không chặn $expected") } catch(e:NoteError) { assertEquals(expected,e.code) }
    }
    private fun seed(s:MemoryNoteStore):MemoryNote {
        var rows=s.list("chung");s.setProfileEnabled("chung",true,rows.state.epoch);rows=s.list("chung")
        return s.save("chung","0".repeat(31)+"1","qa_fixture",content,scope,rows.state.epoch,0,true).note
    }
    @Test fun tokenKhongDungQuaControllerKhacVaKhongTaiSuDung() {
        val store=MemoryNoteStore(JvmNoteFiles(tmp.newFolder().toPath()),true){1800000000L};seed(store)
        val a=QuanLyGhiChu(store,true);val b=QuanLyGhiChu(store,true)
        val token=a.buocHai(a.batDauXoa("chung",a.danhSach("chung")))
        code("confirmation_required"){b.xoa(token)}
        assertEquals(1,a.danhSach("chung").notes.size)
        a.xoa(token);code("confirmation_required"){a.xoa(token)}
        assertTrue(a.danhSach("chung").notes.isEmpty())
    }
    @Test fun hanXoa299999HopLe300000BiChanVaTokenMoiKhongHoiSinhTokenCu() {
        val store=MemoryNoteStore(JvmNoteFiles(tmp.newFolder().toPath()),true){1800000000L};seed(store)
        var mono=0L;val a=QuanLyGhiChu(store,true,monoMs={mono})
        val old=a.buocHai(a.batDauXoa("chung",a.danhSach("chung")))
        mono=300000;code("confirmation_required"){a.xoa(old)}
        val fresh=a.buocHai(a.batDauXoa("chung",a.danhSach("chung")));mono+=299999
        a.xoa(fresh);assertTrue(a.danhSach("chung").notes.isEmpty())
        code("confirmation_required"){a.xoa(old)}
    }
    @Test fun masterOffKhongTheDuocNangQuyenBoiChoGhiTrue() {
        val files=JvmNoteFiles(tmp.newFolder().toPath());val writer=MemoryNoteStore(files,true){1800000000L}
        val note=seed(writer);val off=QuanLyGhiChu(MemoryNoteStore(files,false){1800000000L},false,{true})
        val read=off.xem("chung",note.id)
        code("master_disabled"){off.luu(read,content.copy(goal="Không được ghi"))}
        code("master_disabled"){off.batHoSo("code",true,0)}
        assertEquals(note,off.xem("chung",note.id).note)
        off.batHoSo("chung",false,off.danhSach("chung").state.epoch)
        assertFalse(off.danhSach("chung").state.enabled)
        off.xoa(off.buocHai(off.batDauXoa("chung",off.danhSach("chung"))))
        assertTrue(off.danhSach("chung").notes.isEmpty())
    }
    @Test fun coNgoaiDungPhaiRiengTuVaKhongTaoNoiDungKho() {
        val root=tmp.newFolder().toPath();assertFalse(CoNho.docTep(root));Files.list(root).use { assertEquals(0,it.count()) }
        val dir=root.resolve("a5/in");Files.createDirectories(dir)
        val p=dir.resolve("memory-ui.json")
        Files.createFile(p,PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")))
        Files.write(p,"{\"memory_ui\":true}".toByteArray());assertTrue(CoNho.docTep(root))
        Files.write(p,"{\"memory_ui\":true,\"memory_ui\":false}".toByteArray());assertFalse(CoNho.docTep(root))
        Files.write(p,"{\"memory_ui\":1}".toByteArray());assertFalse(CoNho.docTep(root))
        Files.write(p,"{\"memory_ui\":true}".toByteArray());Files.setPosixFilePermissions(p,PosixFilePermissions.fromString("rw-r--r--"));assertFalse(CoNho.docTep(root))
        Files.list(root).use { assertEquals(listOf("a5"),it.map { p -> p.fileName.toString() }.toArray().toList()) }
    }
}
