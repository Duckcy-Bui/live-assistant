package vn.live.assistant.brain.memory

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.attribute.PosixFilePermissions as P

/** Probe reviewer: chỉ core nguồn thật + adapter POSIX fixture; không Android OS/thiết bị. */
class VoiceMemoryM1ReviewTest {
    @get:Rule val tmp = TemporaryFolder()
    private val t0 = 1_800_000_000L
    private var now = t0
    private val content = NoteContent("Kiểm độc lập", "Kho fixture", emptyList(), emptyList(), "", emptyList())
    private val scope = NoteScope("manual", 0, 100, 2, 0, 0)
    private fun id(n: Int) = "%032x".format(n)
    private fun disk() = JvmNoteFiles(tmp.newFolder().toPath())
    private fun store(d: JvmNoteFiles, on: Boolean = true) = MemoryNoteStore(d, on) { now }
    private fun enable(s: MemoryNoteStore, p: String = "chung") = s.setProfileEnabled(p, true, s.list(p).state.epoch)
    private fun save(s: MemoryNoteStore, n: Int, p: String = "chung") =
        s.save(p, id(n), "fixture-$n", content, scope, s.list(p).state.epoch, 0, true)
    private fun rejected(code: String, action: () -> Unit) {
        val e = try { action(); null } catch (t: NoteError) { t }
        assertNotNull("expected closed error $code", e)
        assertEquals(code, e!!.code); assertEquals(code, e.message); assertNull(e.cause)
    }
    private fun bytes(root: Path): Map<String, List<Byte>> = Files.walk(root).use { paths ->
        paths.filter { Files.isRegularFile(it) }.toList().associate { root.relativize(it).toString() to Files.readAllBytes(it).toList() }
    }

    @Test fun retentionBoundaryOffCleansEveryProfileAndRollbackCannotResurrect() {
        val d = disk(); val s = store(d)
        for (p in MEMORY_PROFILES) { enable(s, p); save(s, 1, p) }
        now = t0 + RETENTION_SECONDS - 1
        for (p in MEMORY_PROFILES) assertEquals(1, store(d, false).list(p).notes.size)
        now++
        assertEquals(4, store(d, false).cleanupExpired())
        now = t0
        for (p in MEMORY_PROFILES) {
            val v = store(d, false).list(p)
            assertTrue(v.clockRollback); assertTrue(v.notes.isEmpty())
        }
    }

    @Test fun watermarkCrossesProfilesAndNewSavesDuringRollbackUseItsExactValue() {
        val d = disk(); val s = store(d); enable(s); save(s, 1)
        now += 100
        store(d, false).list("code") // chưa tạo code; vẫn tăng watermark chung
        assertFalse(Files.exists(d.root.resolve("code")))
        now = t0 - 100
        val b = save(store(d), 2)
        assertTrue(b.clockRollback)
        assertEquals(t0 + 100, b.note.createdAt)
        val st = b.state
        val c = store(d).save("chung", id(2), "fixture-2", content, scope, st.epoch, 1, true)
        assertEquals(b.note.updatedAt, c.note.updatedAt)
        assertEquals(t0 + 100 + RETENTION_SECONDS, c.note.expiresAt)
        assertEquals(t0, store(d).get("chung", id(1)).note.updatedAt)
    }

    @Test fun quotaRemainsTwentyPerProfileAcrossReopensAndSameTimestamp() {
        val d = disk()
        for (p in MEMORY_PROFILES) {
            enable(store(d), p)
            for (n in 21 downTo 1) {
                val a = save(store(d), n, p)
                assertEquals(a.note, store(d, false).get(p, id(n)).note)
                assertTrue(store(d).list(p).notes.size <= 20)
            }
        }
        for (p in MEMORY_PROFILES) assertEquals(20, store(d, false).list(p).notes.size)
    }

    @Test fun offPruneAdvancesEpochAndOldCallbackCannotRecreateExpiredNote() {
        val d = disk(); val s = store(d); enable(s); val a = save(s, 1)
        now = a.note.expiresAt
        val current = store(d, false).list("chung")
        assertTrue(current.state.epoch > a.state.epoch)
        rejected("stale_epoch") { s.save("chung", id(1), "fixture-1", content, scope, a.state.epoch, 0, true) }
        assertTrue(s.list("chung").notes.isEmpty())
    }

    @Test fun lackOfConfirmationDoesNotCreateStoreOrChangeExistingBytes() {
        val d = disk(); val s = store(d)
        rejected("confirmation_required") { s.save("chung", id(1), "fixture-1", content, scope, 0, 0, false) }
        assertFalse(Files.exists(d.root))
        enable(s); save(s, 1)
        val epoch = s.list("chung").state.epoch
        val before = bytes(d.root)
        now += 100
        rejected("confirmation_required") { s.save("chung", id(2), "fixture-2", content, scope, epoch, 0, false) }
        assertEquals(before, bytes(d.root))
    }

    @Test fun deleteAndDeleteAllWhileOffDoNotConsultBrokenClock() {
        val d = disk(); val s = store(d); enable(s); save(s, 1); val b = save(s, 2)
        val off = MemoryNoteStore(d, false) { throw AssertionError("clock must not be called") }
        val st = off.delete("chung", setOf(id(1)), b.state.epoch, true)
        off.deleteAll("chung", st.epoch, true)
        assertTrue(store(d, false).list("chung").notes.isEmpty())
    }

    @Test fun metadataLoosePermissionFailsClosedWithoutRepairButConfirmedDeleteStillWorks() {
        val d = disk(); val s = store(d); enable(s); val a = save(s, 1)
        val meta = d.root.resolve(".meta.json")
        Files.setPosixFilePermissions(meta, P.fromString("rw-r--r--"))
        rejected("unsafe_file") { store(d, false).list("chung") }
        assertEquals(P.fromString("rw-r--r--"), Files.getPosixFilePermissions(meta))
        store(d, false).deleteAll("chung", a.state.epoch, true)
        assertFalse(Files.exists(d.root.resolve("chung/${id(1)}.json")))
    }

    @Test fun maximumValidClockDoesNotOverflowAndDeleteWorksAboveLimit() {
        val d = disk(); val s = store(d)
        now = Long.MAX_VALUE - RETENTION_SECONDS
        enable(s); val a = save(s, 1)
        assertEquals(Long.MAX_VALUE, a.note.expiresAt)
        now++
        rejected("clock_error") { store(d, false).list("chung") }
        store(d, false).deleteAll("chung", a.state.epoch, true)
        assertFalse(Files.exists(d.root.resolve("chung/${id(1)}.json")))
    }

    @Test fun offEmptyDoesNotUseClockOrCreateDirectoryForAnyOperation() {
        val d = disk()
        val off = MemoryNoteStore(d, false) { throw AssertionError("clock must not be called") }
        assertEquals(0, off.cleanupExpired())
        assertTrue(off.list("chung").notes.isEmpty())
        off.deleteAll("chung", 0, true)
        off.setProfileEnabled("chung", false, 0)
        rejected("not_found") { off.get("chung", id(1)) }
        assertFalse(Files.exists(d.root))
    }

    @Test fun interruptedQuotaDeletionFailsThenOffListRestoresBound() {
        val d = disk(); val s = store(d); enable(s)
        for (n in 1..20) { now++; save(s, n) }
        now++
        d.beforeDelete = { throw java.io.IOException("fixture interruption") }
        rejected("storage_error") { save(s, 21) }
        // Không giả định multi-file atomic: ghi note đã xong, prune hỏng chưa được báo thành công.
        d.beforeDelete = {}
        val repaired = store(d, false).list("chung")
        assertEquals(20, repaired.notes.size)
        assertTrue(repaired.notes.any { it.id == id(21) })
        assertFalse(repaired.notes.any { it.id == id(1) })
        assertTrue(repaired.notes.all { it.expiresAt > now })
    }
}
