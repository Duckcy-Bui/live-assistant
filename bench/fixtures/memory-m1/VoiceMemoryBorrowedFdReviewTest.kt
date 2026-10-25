
package vn.live.assistant.brain.memory

import java.io.Closeable
import java.io.RandomAccessFile
import java.nio.channels.OverlappingFileLockException
import org.junit.After
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

/** Body locked() nguyên nguồn; Os/FOS giả, FileLock JVM trên file fixture thật.
 * Android FOS(fd) mượn FD; đóng stream không đóng FD caller. Không chạy Android OS. */
class VoiceMemoryBorrowedFdReviewTest {
    @get:Rule val tmp = TemporaryFolder()
    private data class Lease(val raw: RandomAccessFile)
    private val handles = mutableListOf<Lease>()
    private var latest: Lease? = null
    private var opens = 0
    private var closes = 0
    private var streamCloses = 0
    private var failConstructor = false
    private val O_RDWR = 2
    private val O_CREAT = 64
    private val Os = object {
        fun fstat(fd: Lease): Lease { assertTrue(fd.raw.fd.valid()); return fd }
        fun close(fd: Lease) { fd.raw.close(); handles.remove(fd); closes++ }
    }
    private fun open(name: String, flags: Int): Lease {
        assertEquals(".lock", name)
        assertEquals(O_RDWR or O_CREAT, flags)
        val fd = Lease(RandomAccessFile(tmp.newFile(), "rw"))
        opens++; handles.add(fd); latest = fd
        return fd
    }
    private fun stat(name: String): Lease? { assertEquals(".lock", name); return latest }
    private fun same(a: Lease, b: Lease) { assertSame(a, b) }
    private fun regular(fd: Lease) { assertTrue(fd.raw.fd.valid()) }
    private fun check() {}
    private inner class FileOutputStream(fd: Lease) : Closeable {
        init { if (failConstructor) throw java.io.IOException("fixture constructor") }
        val channel = fd.raw.channel
        override fun close() { streamCloses++ } // borrowed FD: caller phải Os.close
    }

        fun <T> locked(create: Boolean, action: () -> T): T {
            val lock = open(".lock", O_RDWR or if (create) O_CREAT else 0)
            return FileOutputStream(lock).use { stream ->
                val end = System.nanoTime() + 2_000_000_000L
                var acquired: java.nio.channels.FileLock? = null
                while (acquired == null) {
                    acquired = try { stream.channel.tryLock() } catch (_: OverlappingFileLockException) { null }
                    if (acquired == null) { need(System.nanoTime() < end, "store_busy"); Thread.sleep(10) }
                }
                acquired.use {
                    check(); same(Os.fstat(lock), stat(".lock") ?: throw NoteError("file_changed"))
                    val result = action()
                    check(); regular(Os.fstat(lock)); same(Os.fstat(lock), stat(".lock") ?: throw NoteError("file_changed"))
                    result
                }
            }
        }

    private fun assertBalanced(name: String) {
        println("FD_CASE=$name open=$opens close=$closes live=${handles.size} stream_close=$streamCloses")
        assertEquals(1, opens)
        assertEquals("FD caller phải được đóng trên $name", 0, handles.size)
        assertEquals(1, closes)
    }
    @Test fun successfulActionClosesOwnedDescriptor() {
        assertEquals("ok", locked(true) { "ok" })
        assertBalanced("success")
    }
    @Test fun exceptionalActionClosesOwnedDescriptor() {
        val e = try { locked(true) { throw java.io.IOException("fixture action") }; null }
            catch (e: java.io.IOException) { e }
        assertNotNull(e)
        assertBalanced("action_error")
    }
    @Test fun streamConstructorErrorClosesOwnedDescriptor() {
        failConstructor = true
        val e = try { locked(true) { "unused" }; null }
            catch (e: java.io.IOException) { e }
        assertNotNull(e)
        assertBalanced("constructor_error")
    }
    @After fun cleanupRealFixtureHandles() {
        // Probe có thể FAIL, nhưng mọi FD thật của fixture vẫn được đóng sau mỗi ca.
        handles.toList().forEach { it.raw.close() }; handles.clear()
    }
}
