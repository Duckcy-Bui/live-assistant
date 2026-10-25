package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import vn.live.assistant.brain.memory.*

/** Kho POSIX tạm + writer có kiểm soát; không model/Android/runtime data. */
class QaManualMemoryGateTest {
    @get:Rule val tmp=TemporaryFolder()
    private val now=1800000000L
    private val content=NoteContent("Fixture ghi chú","Bản giả",emptyList(),emptyList(),"Kiểm lại",emptyList())
    private val scope=NoteScope("manual",0,0,0,0,0)
    private fun store(d:NoteFiles)=MemoryNoteStore(d,true){now}
    private fun enabled(s:MemoryNoteStore) { s.setProfileEnabled("chung",true,s.list("chung").state.epoch) }
    private fun seed(s:MemoryNoteStore,n:Int)=s.save("chung","%032x".format(n),"seed-$n",content,scope,s.list("chung").state.epoch,0,true)
    private fun code(expected:String,action:()->Unit) {
        try { action();fail("Không chặn $expected") } catch(e:NoteError) { assertEquals(expected,e.code) }
    }
    @Test(timeout=15000) fun du20KhongCoNoteWriteHoacPruneSauChan() {
        val disk=JvmNoteFiles(tmp.newFolder().toPath());val s=store(disk);enabled(s)
        for(i in 1..19)seed(s,i)
        val u=TaoGhiChu(s,true);val token=u.xacNhan(u.mo("chung"),content)
        seed(s,20);val before=s.list("chung")
        val writes=mutableListOf<String>();val deletes=mutableListOf<String>()
        disk.beforeReplace={if(Regex("[a-f0-9]{32}\\.json").matches(it))writes+=it}
        disk.beforeDelete={deletes+=it}
        code("profile_full"){u.luu(token)}
        code("profile_full"){u.mo("chung")}
        val after=s.list("chung")
        assertEquals(before.notes,after.notes);assertEquals(before.state,after.state)
        assertTrue(writes.isEmpty());assertTrue(deletes.isEmpty())
    }
    @Test(timeout=15000) fun writerSuaKhongDoiCountChenSauCheckVanBiEpochChan() {
        val disk=JvmNoteFiles(tmp.newFolder().toPath());val other=store(disk);enabled(other)
        for(i in 1..19)seed(other,i)
        var armed=false;var calls=0;var changed:MemoryNote?=null
        val watched=object:NoteFiles {
            override fun <T> access(create:Boolean,block:(NoteDirectory)->T):T? {
                if(armed && ++calls==2) {
                    armed=false
                    val read=other.get("chung","%032x".format(1))
                    changed=other.save("chung",read.note.id,read.note.sessionId,content.copy(goal="Writer khác cập nhật"),
                        read.note.scope,read.state.epoch,read.note.revision,true).note
                }
                return disk.access(create,block)
            }
        }
        val u=TaoGhiChu(store(watched),true);val token=u.xacNhan(u.mo("chung"),content)
        armed=true;code("stale_epoch"){u.luu(token)}
        val rows=other.list("chung")
        assertEquals(2,calls);assertEquals(19,rows.notes.size);assertNotNull(changed)
        assertEquals(changed,rows.notes.first{it.id==changed!!.id})
        assertFalse(rows.notes.any{it.id==token.ban.id})
        code("confirmation_required"){u.luu(token)}
    }
    @Test(timeout=15000) fun haiBanNhapsCungEpoch19ChiMotBanThanh20() {
        val disk=JvmNoteFiles(tmp.newFolder().toPath());val s=store(disk);enabled(s)
        for(i in 1..19)seed(s,i)
        val old=s.list("chung").notes;val a=TaoGhiChu(s,true);val b=TaoGhiChu(s,true)
        val ta=a.xacNhan(a.mo("chung"),content);val tb=b.xacNhan(b.mo("chung"),content)
        assertEquals(19,s.list("chung").notes.size) // Hai lần xác nhận chưa ghi note.
        val saved=a.luu(ta);assertEquals(0,saved.removed)
        code("profile_full"){b.luu(tb)}
        val rows=s.list("chung").notes;assertEquals(20,rows.size);assertTrue(rows.containsAll(old))
        assertFalse(rows.any{it.id==tb.ban.id});assertTrue(rows.any{it.id==saved.note.id})
    }
    @Test(timeout=15000) fun loiDocCountChanGhiVaKhongChoTaiDungToken() {
        val disk=JvmNoteFiles(tmp.newFolder().toPath());val other=store(disk);enabled(other)
        var fail=false
        val watched=object:NoteFiles {
            override fun <T> access(create:Boolean,block:(NoteDirectory)->T):T? {
                if(fail)throw NoteError("storage_error")
                return disk.access(create,block)
            }
        }
        val u=TaoGhiChu(store(watched),true);val token=u.xacNhan(u.mo("chung"),content)
        fail=true;code("storage_error"){u.luu(token)};fail=false
        code("confirmation_required"){u.luu(token)}
        assertTrue(other.list("chung").notes.isEmpty())
    }
}
