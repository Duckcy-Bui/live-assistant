package vn.live.assistant.brain.memory

import android.content.Context
import android.os.ParcelFileDescriptor
import android.system.ErrnoException
import android.system.Os
import android.system.OsConstants.*
import android.system.StructStat
import java.io.File
import java.io.FileOutputStream
import java.nio.channels.OverlappingFileLockException
import java.util.UUID
import java.util.concurrent.locks.ReentrantLock
import kotlin.concurrent.withLock

/** Tệp thật Android: chỉ Context.filesDir, handle neo thư mục; tên con luôn một component.
 * /proc/self/fd là neo tới descriptor đang giữ, không phải đường dẫn caller cung cấp.
 * O_NONBLOCK trước fstat tránh treo FIFO; không sửa quyền file lạ. Chưa là proof filesystem/A06. */
internal class AndroidNoteFiles(context: Context) : NoteFiles {
    private val filesDir = context.applicationContext.filesDir
    companion object { private val processLock = ReentrantLock() }
    override fun <T> access(create: Boolean, block: (NoteDirectory) -> T): T? = processLock.withLock {
        try {
            val fd = Os.open(filesDir.absolutePath, O_RDONLY or O_NONBLOCK or O_NOFOLLOW or O_CLOEXEC, 0)
            val anchor = try { ParcelFileDescriptor.dup(fd) } finally { Os.close(fd) }
            anchor.use { app ->
                val stat = Os.fstat(app.fileDescriptor)
                need(S_ISDIR(stat.st_mode) && stat.st_uid == Os.getuid(), "unsafe_directory")
                Dir(app, privateMode = false, owns = false).child("memory", create)?.use { memory ->
                    memory.child("v1", create)?.use { root ->
                        val dir = root as Dir
                        dir.locked(create) { block(root) }
                    }
                }
            }
        } catch (e: NoteError) { throw e }
        catch (_: Exception) { throw NoteError("storage_error") }
    }

    private class Dir(private val fd: ParcelFileDescriptor, private val privateMode: Boolean = true,
                      private val owns: Boolean = true, private val parentCheck: (() -> Unit)? = null) : NoteDirectory {
        private val base = "/proc/self/fd/${fd.fd}"
        private fun check() {
            parentCheck?.invoke()
            val s = Os.fstat(fd.fileDescriptor)
            need(S_ISDIR(s.st_mode) && s.st_uid == Os.getuid() && (!privateMode || s.st_mode and 4095 == 448), "unsafe_directory")
        }
        private fun path(name: String): String {
            check(); need(Regex("[a-zA-Z0-9._-]+").matches(name) && name != "." && name != "..", "unsafe_path")
            return "$base/$name"
        }
        private fun stat(name: String): StructStat? = try { Os.lstat(path(name)) }
            catch (e: ErrnoException) { if (e.errno == ENOENT) null else throw e }
        private fun regular(s: StructStat) {
            need(S_ISREG(s.st_mode) && s.st_uid == Os.getuid() && s.st_nlink == 1L && s.st_mode and 4095 == 384, "unsafe_file")
        }
        private fun same(a: StructStat, b: StructStat) { need(a.st_dev == b.st_dev && a.st_ino == b.st_ino, "file_changed") }
        override fun child(name: String, create: Boolean): NoteDirectory? {
            val p = path(name)
            if (stat(name) == null) {
                if (!create) return null
                try { Os.mkdir(p, 448) } catch (e: ErrnoException) { if (e.errno != EEXIST) throw e }
                Os.fsync(fd.fileDescriptor)
            }
            val childFd = Os.open(p, O_RDONLY or O_NONBLOCK or O_NOFOLLOW or O_CLOEXEC, 0)
            val child = try { ParcelFileDescriptor.dup(childFd) } finally { Os.close(childFd) }
            try { return Dir(child, parentCheck = { same(Os.fstat(child.fileDescriptor), stat(name) ?: throw NoteError("file_changed")) }).also { it.check() } }
            catch (e: Exception) { child.close(); throw e }
        }
        override fun names(): List<String> { check(); return File(base).list()?.toList() ?: throw NoteError("storage_error") }
        private fun open(name: String, flags: Int): java.io.FileDescriptor {
            val f = Os.open(path(name), flags or O_NOFOLLOW or O_NONBLOCK or O_CLOEXEC, 384)
            try {
                val s = Os.fstat(f); regular(s); same(s, stat(name) ?: throw NoteError("file_changed")); return f
            } catch (e: Exception) { Os.close(f); throw e }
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
        override fun read(name: String): ByteArray? {
            val before = stat(name) ?: return null
            regular(before)
            val f = open(name, O_RDONLY)
            try {
                same(before, Os.fstat(f)); need(Os.fstat(f).st_size <= MAX_NOTE_BYTES, "file_too_large")
                val b = ByteArray(MAX_NOTE_BYTES + 1); var used = 0
                while (used < b.size) { val n = Os.read(f, b, used, b.size - used); if (n == 0) break; used += n }
                need(used <= MAX_NOTE_BYTES, "file_too_large")
                same(before, stat(name) ?: throw NoteError("file_changed")); regular(Os.fstat(f)); check()
                return b.copyOf(used)
            } finally { Os.close(f) }
        }
        override fun replace(name: String, bytes: ByteArray) {
            need(bytes.size <= MAX_NOTE_BYTES, "file_too_large")
            stat(name)?.let(::regular)
            val tmp = ".tmp-${UUID.randomUUID().toString().replace("-", "")}"
            val f = open(tmp, O_WRONLY or O_CREAT or O_EXCL)
            val original = Os.fstat(f)
            try {
                var at = 0
                while (at < bytes.size) { val n = Os.write(f, bytes, at, bytes.size - at); need(n > 0, "write_failed"); at += n }
                Os.fsync(f); check(); same(original, stat(tmp) ?: throw NoteError("file_changed"))
                stat(name)?.let(::regular)
                Os.rename(path(tmp), path(name)); Os.fsync(fd.fileDescriptor)
                need(read(name)?.contentEquals(bytes) == true, "verify_failed")
            } finally {
                Os.close(f)
                stat(tmp)?.let { same(original, it); regular(it); Os.remove(path(tmp)); Os.fsync(fd.fileDescriptor) }
            }
        }
        override fun delete(name: String) {
            val before = stat(name) ?: return
            regular(before); Os.remove(path(name)); Os.fsync(fd.fileDescriptor)
            need(stat(name) == null, "delete_failed")
        }
        override fun close() { if (owns) fd.close() }
    }
}
