package vn.live.assistant.nho

import com.google.gson.JsonNull
import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.attribute.PosixFilePermissions
import vn.live.assistant.brain.memory.*

/** Không mở kho Android/người dùng. Tệp POSIX tạm qua adapter thật của bộ test. */
class UnsafeRetentionTest {
    @get:Rule val tmp = TemporaryFolder()
    private fun fixture() = UnsafeDeleteFixture(tmp.newFolder().toPath())
    private fun rewrite(f: UnsafeDeleteFixture, change: (com.google.gson.JsonObject) -> Unit) {
        val obj = JsonParser.parseString(String(Files.readAllBytes(f.path(1)), Charsets.UTF_8)).asJsonObject
        change(obj); Files.write(f.path(1), obj.toString().toByteArray(Charsets.UTF_8))
    }
    @Test fun unavailableOnlyIdsReadBlockedAndSafeBytesUnchanged() {
        val f=fixture(); f.seed(1); val safe=f.seed(2); val before=f.makeUnsafe(1)
        val safeBytes=Files.readAllBytes(f.path(2)); val state=f.epochBytes()
        val rows=f.store.list("chung")
        assertEquals(listOf(safe), rows.notes)
        assertEquals(listOf(UnavailableNote(f.id(1), "chung")), rows.unavailable)
        assertEquals(setOf("id", "profileId"), UnavailableNote::class.java.declaredFields.filterNot { it.isSynthetic || java.lang.reflect.Modifier.isStatic(it.modifiers) }.map { it.name }.toSet())
        assertFalse(rows.toString().contains("Bearer"))
        expectCode("unsafe_content") { f.store.get("chung", f.id(1)) }
        assertArrayEquals(before, Files.readAllBytes(f.path(1)))
        assertArrayEquals(safeBytes, Files.readAllBytes(f.path(2)))
        assertArrayEquals(state, f.epochBytes())
    }
    @Test fun deleteOneUnavailableNeedsConfirmationAndEpochLeavesSibling() {
        val f=fixture(); f.seed(1); f.seed(2); f.makeUnsafe(1)
        val rows=f.ui.danhSach("chung"); val safeBytes=Files.readAllBytes(f.path(2))
        expectCode("confirmation_required") { f.store.delete("chung", setOf(f.id(1)), rows.state.epoch, false) }
        expectCode("stale_epoch") { f.store.delete("chung", setOf(f.id(1)), rows.state.epoch-1, true) }
        assertTrue(Files.exists(f.path(1)))
        val token=f.confirm(rows, f.id(1)); val after=f.ui.xoa(token)
        assertEquals(rows.state.epoch+1, after.epoch); assertFalse(Files.exists(f.path(1)))
        assertArrayEquals(safeBytes, Files.readAllBytes(f.path(2)))
        expectCode("confirmation_required") { f.ui.xoa(token) }
        expectCode("stale_epoch") { f.store.deleteAll("chung", rows.state.epoch, true) }
    }
    @Test fun offListingDeletionAndExactTtlWithRollbackKeepOriginalExpiry() {
        val f=fixture(); val note=f.seed(1); val before=f.makeUnsafe(1)
        val off=MemoryNoteStore(f.disk, false) { f.now }
        f.now=note.expiresAt-1
        assertEquals(listOf(UnavailableNote(f.id(1), "chung")), off.list("chung").unavailable)
        f.now-=86400
        assertTrue(off.list("chung").clockRollback)
        assertArrayEquals(before, Files.readAllBytes(f.path(1)))
        f.now=note.expiresAt
        assertEquals(1, off.cleanupExpired()); assertFalse(Files.exists(f.path(1)))
        assertEquals(0, off.cleanupExpired()); assertTrue(off.list("chung").unavailable.isEmpty())
    }
    @Test fun offCanDeleteUnavailableWithoutClockOrEnabledProfile() {
        val f=fixture(); f.seed(1); f.makeUnsafe(1)
        val off=MemoryNoteStore(f.disk, false) { f.now }
        val disabled=off.setProfileEnabled("chung", false, off.list("chung").state.epoch)
        val ui=QuanLyGhiChu(off, false, { false }, { 100L })
        val token=f.confirm(ui.danhSach("chung"), f.id(1), ui)
        assertEquals(disabled.epoch+1, ui.xoa(token).epoch)
        assertFalse(Files.exists(f.path(1)))
    }
    @Test fun malformedContentMetadataValidStillExpires() {
        val f=fixture(); val note=f.seed(1)
        rewrite(f) { it.add("content", JsonNull.INSTANCE) }
        assertEquals(listOf(UnavailableNote(f.id(1), "chung")), f.store.list("chung").unavailable)
        expectCode("unsafe_content") { f.store.get("chung", f.id(1)) }
        f.now=note.expiresAt
        assertEquals(1, f.store.cleanupExpired())
        assertFalse(Files.exists(f.path(1)))
    }
    @Test fun unsafeCountsTowardsTwentyAndDoesNotBlockUnrelatedSave() {
        val f=fixture(); f.seed(1); f.makeUnsafe(1)
        for (i in 2..20) { f.now++; f.seed(i) }
        val full=f.store.list("chung")
        assertEquals(19, full.notes.size); assertEquals(1, full.unavailable.size)
        f.now++; f.seed(21)
        assertFalse(Files.exists(f.path(1)))
        assertEquals(20, f.store.list("chung").notes.size)
        assertTrue(f.store.list("chung").unavailable.isEmpty())
    }
    @Test fun duplicateSessionOfUnavailableStillRejected() {
        val f=fixture(); val note=f.seed(1); f.makeUnsafe(1)
        expectCode("session_already_saved") {
            f.store.save("chung", f.id(2), note.sessionId, note.content, note.scope,
                f.store.list("chung").state.epoch, 0, true)
        }
        assertFalse(Files.exists(f.path(2)))
    }
    @Test fun badEnvelopeIsNotHiddenAsContentOrDeletedByTtl() {
        for (attack in listOf("profile", "id", "version", "confirmed", "scope", "expiry")) {
            val f=fixture(); val note=f.seed(1); f.makeUnsafe(1)
            rewrite(f) { m -> when(attack) {
                "profile" -> m.addProperty("profile_id", "code")
                "id" -> m.addProperty("id", f.id(2))
                "version" -> m.addProperty("version", 2)
                "confirmed" -> m.addProperty("confirmed", false)
                "scope" -> m.getAsJsonObject("scope").addProperty("kind", "unknown")
                else -> m.addProperty("expires_at", note.expiresAt+1)
            } }
            val before=Files.readAllBytes(f.path(1))
            expectCode(if(attack=="scope") "invalid_scope" else "invalid_file") { f.store.list("chung") }
            f.now=note.expiresAt+10
            expectCode(if(attack=="scope") "invalid_scope" else "invalid_file") { f.store.cleanupExpired() }
            assertArrayEquals(before, Files.readAllBytes(f.path(1)))
        }
    }
    @Test fun fileGuardsApplyBeforeClassificationOrRemoval() {
        for (attack in listOf("symlink", "hardlink", "mode", "large")) {
            val f=fixture(); val note=f.seed(1); f.makeUnsafe(1); val file=f.path(1)
            when(attack) {
                "symlink" -> { val dest=file.parent.resolve("outside"); Files.move(file,dest); Files.createSymbolicLink(file,dest) }
                "hardlink" -> Files.createLink(file.parent.resolve("alias"), file)
                "mode" -> Files.setPosixFilePermissions(file, PosixFilePermissions.fromString("rw-r--r--"))
                else -> Files.write(file, ByteArray(MAX_NOTE_BYTES+1))
            }
            val code=if(attack=="large") "file_too_large" else "unsafe_file"
            expectCode(code) { f.store.list("chung") }
            f.now=note.expiresAt
            expectCode(code) { f.store.cleanupExpired() }
            assertTrue(Files.exists(file))
        }
    }
    @Test fun controllerRejectsWrongProfileAndMissingIdInUnavailable() {
        val f=fixture(); f.seed(1); f.makeUnsafe(1); val rows=f.store.list("chung")
        expectCode("invalid_profile") { f.ui.batDauXoa("chung", rows.copy(unavailable=listOf(UnavailableNote(f.id(1), "code")))) }
        expectCode("not_found") { f.ui.batDauXoa("chung", rows, f.id(2)) }
    }
}
