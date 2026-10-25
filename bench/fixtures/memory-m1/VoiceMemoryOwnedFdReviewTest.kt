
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
class VoiceMemoryOwnedFdReviewTest {
    @get:Rule val tmp = TemporaryFolder()
    private val handles = mutableMapOf<java.io.FileDescriptor, RandomAccessFile>()
    private var latest: java.io.FileDescriptor? = null
    private var opens = 0
    private var closes = 0
    private var streamCloses = 0
    private var failConstructor = false
    private val O_RDWR = 2
    private val O_CREAT = 64
    private val Os = object {
        fun fstat(fd: java.io.FileDescriptor): java.io.FileDescriptor { assertTrue(handles.getValue(fd).fd.valid()); return fd }
        fun close(fd: java.io.FileDescriptor) {
            assertTrue("stream phải đóng trước FD", failConstructor || streamCloses == 1)
            // Lấy được lock lần nữa chứng minh acquired.use đã nhả trước Os.close.
            handles.getValue(fd).channel.tryLock().use { assertNotNull(it) }
            handles.remove(fd)!!.close(); closes++
        }
    }
    private fun open(name: String, flags: Int): java.io.FileDescriptor {
        assertEquals(".lock", name)
        assertEquals(O_RDWR or O_CREAT, flags)
        val raw = RandomAccessFile(tmp.newFile(), "rw")
        val fd = raw.fd
        opens++; handles[fd] = raw; latest = fd
        return fd
    }
    private fun stat(name: String): java.io.FileDescriptor? { assertEquals(".lock", name); return latest }
    private fun same(a: java.io.FileDescriptor, b: java.io.FileDescriptor) { assertSame(a, b) }
    private fun regular(fd: java.io.FileDescriptor) { assertTrue(handles.getValue(fd).fd.valid()) }
    private fun check() {}
    private inner class FileOutputStream(fd: java.io.FileDescriptor) : Closeable {
        init { if (failConstructor) throw java.io.IOException("fixture constructor") }
        val channel = handles.getValue(fd).channel
        override fun close() { streamCloses++ } // borrowed FD: caller phải Os.close
    }

        fun <T> locked(create: Boolean, action: () -> T): T {
            // FileOutputStream(fd) chỉ mượn FD trên Android; caller phải đóng sau stream/lock.
            return withOwnedNoteDescriptor(
                open = { open(".lock", O_RDWR or if (create) O_CREAT else 0) },
                close = { Os.close(it) },
            ) { lock ->
                FileOutputStream(lock).use { stream ->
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
        handles.values.toList().forEach { it.close() }; handles.clear()
    }
}
