package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import vn.live.assistant.brain.memory.*

/** Kho JVM POSIX giả. Không Android Context, không mạng/key/note owner. */
class QaAndroidRetentionTest {
    @get:Rule val tmp = TemporaryFolder()
    @Test fun staleUnavailableDeleteTokenCannotDeleteAfterWriterAndCannotRetry() {
        val f=UnsafeDeleteFixture(tmp.newFolder().toPath())
        f.seed(1);f.seed(2);val before=f.makeUnsafe(1)
        val token=f.confirm(f.ui.danhSach("chung"), f.id(1))
        f.now++;f.seed(3)
        val epoch=f.store.list("chung").state.epoch
        expectCode("stale_epoch") {f.ui.xoa(token)}
        expectCode("confirmation_required") {f.ui.xoa(token)}
        assertArrayEquals(before,Files.readAllBytes(f.path(1)))
        assertTrue(Files.exists(f.path(2)));assertTrue(Files.exists(f.path(3)))
        assertEquals(epoch,f.store.list("chung").state.epoch)
    }
    @Test fun duplicateMetadataIdsRemainOneDeletionAndNoContentIsReturned() {
        val f=UnsafeDeleteFixture(tmp.newFolder().toPath())
        f.seed(1);f.seed(2);f.makeUnsafe(1)
        val rows=f.ui.danhSach("chung")
        val snapshot=rows.copy(unavailable=rows.unavailable+rows.unavailable)
        val token=f.confirm(snapshot)
        val result=f.ui.xoa(token)
        assertEquals(rows.state.epoch+1,result.epoch)
        assertFalse(Files.exists(f.path(1)));assertFalse(Files.exists(f.path(2)))
        assertTrue(f.store.list("chung").notes.isEmpty())
        assertTrue(f.store.list("chung").unavailable.isEmpty())
    }
    @Test fun manualFullGuardMustCountUnavailableBeforeAnyWrite() {
        val f=UnsafeDeleteFixture(tmp.newFolder().toPath())
        f.seed(1)
        for(i in 2..20){f.now++;f.seed(i)}
        f.makeUnsafe(1)
        val rows=f.store.list("chung")
        assertEquals(19,rows.notes.size);assertEquals(1,rows.unavailable.size)
        val creator=TaoGhiChu(f.store,true,{true},{100L})
        expectCode("profile_full") {creator.mo("chung")}
        assertTrue(Files.exists(f.path(1)))
    }
}
