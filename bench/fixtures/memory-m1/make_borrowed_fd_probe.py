"""Trích nguyên locked() Kotlin; chỉ thay dependency bằng fake hợp đồng FD Android.

Không sửa production. JDK FileOutputStream đóng FD nên không dùng nó để giả Android:
https://developer.android.com/reference/java/io/FileOutputStream#FileOutputStream(java.io.FileDescriptor)
"""
import argparse
import hashlib
from pathlib import Path

TEMPLATE = r'''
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

@BODY@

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
'''


def main():
    p = argparse.ArgumentParser()
    p.add_argument('archive', type=Path)
    args = p.parse_args()
    source = args.archive / 'android/app/src/main/java/vn/live/assistant/brain/memory/AndroidNoteFiles.kt'
    text = source.read_text()
    start = text.index('        fun <T> locked(')
    brace = text.index('{', start)
    level = 1
    end = brace + 1
    while level:
        level += (text[end] == '{') - (text[end] == '}')
        end += 1
    body = text[start:end]
    destination = args.archive / 'android/app/src/test/java/vn/live/assistant/brain/memory/VoiceMemoryBorrowedFdReviewTest.kt'
    destination.write_text(TEMPLATE.replace('@BODY@', body))
    print('LOCKED_BODY_SHA256=' + hashlib.sha256(body.encode()).hexdigest())
    print('SOURCE_SHA256=' + hashlib.sha256(source.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
