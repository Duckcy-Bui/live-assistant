package vn.live.assistant.brain.memory

import java.nio.ByteBuffer
import java.nio.channels.FileChannel
import java.nio.file.Files
import java.nio.file.LinkOption.NOFOLLOW_LINKS
import java.nio.file.Path
import java.nio.file.StandardCopyOption.*
import java.nio.file.StandardOpenOption.*
import java.nio.file.attribute.PosixFileAttributes
import java.nio.file.attribute.PosixFilePermissions as P
import java.util.UUID

/** Adapter test JVM dùng tệp POSIX tạm. Không thay thế kiểm Os/PFD/SELinux Android thật. */
internal class JvmNoteFiles(val filesDir: Path) : NoteFiles {
    val root: Path get() = filesDir.resolve("memory/v1")
    var beforeReplace: (String) -> Unit = {}
    var afterReplace: (String) -> Unit = {}
    var beforeDelete: (String) -> Unit = {}
    companion object { private val lock = Any() }
    private val owner = Files.getOwner(filesDir)
    private val p700 = P.fromString("rwx------")
    private val p600 = P.fromString("rw-------")
    override fun <T> access(create: Boolean, block: (NoteDirectory) -> T): T? = synchronized(lock) {
        var p = filesDir
        for (name in listOf("memory", "v1")) {
            p = p.resolve(name)
            if (!Files.exists(p, NOFOLLOW_LINKS)) {
                if (!create) return@synchronized null
                Files.createDirectory(p, P.asFileAttribute(p700))
            }
            checkDir(p)
        }
        val l = p.resolve(".lock")
        if (!Files.exists(l, NOFOLLOW_LINKS)) {
            need(create, "unsafe_file"); Files.createFile(l, P.asFileAttribute(p600))
        }
        checkFile(l)
        FileChannel.open(l, WRITE, NOFOLLOW_LINKS).use { c -> c.lock().use { block(Dir(p)) } }
    }
    private fun checkDir(p: Path) {
        val a = Files.readAttributes(p, PosixFileAttributes::class.java, NOFOLLOW_LINKS)
        need(a.isDirectory && a.owner() == owner && a.permissions() == p700, "unsafe_directory")
    }
    private fun checkFile(p: Path) {
        val a = Files.readAttributes(p, PosixFileAttributes::class.java, NOFOLLOW_LINKS)
        need(a.isRegularFile && a.owner() == owner && a.permissions() == p600 && (Files.getAttribute(p,"unix:nlink", NOFOLLOW_LINKS) as Number).toInt() == 1, "unsafe_file")
    }
    private fun sync(p: Path) = FileChannel.open(p, READ).use { it.force(true) }
    private inner class Dir(val p: Path) : NoteDirectory {
        private fun file(name: String): Path {
            checkDir(p); need(Regex("[a-zA-Z0-9._-]+").matches(name) && name !in listOf(".",".."), "unsafe_path")
            return p.resolve(name)
        }
        override fun child(name: String, create: Boolean): NoteDirectory? {
            val f = file(name)
            if (!Files.exists(f, NOFOLLOW_LINKS)) { if (!create) return null; Files.createDirectory(f, P.asFileAttribute(p700)); sync(p) }
            checkDir(f); return Dir(f)
        }
        override fun names(): List<String> { checkDir(p); return Files.newDirectoryStream(p).use { ds -> ds.map { it.fileName.toString() } } }
        override fun read(name: String): ByteArray? {
            val f = file(name); if (!Files.exists(f, NOFOLLOW_LINKS)) return null
            checkFile(f); need(Files.size(f) <= MAX_NOTE_BYTES, "file_too_large")
            FileChannel.open(f, READ, NOFOLLOW_LINKS).use { c ->
                val b = ByteBuffer.allocate(MAX_NOTE_BYTES + 1)
                while (b.hasRemaining() && c.read(b) > 0) {}
                need(b.position() <= MAX_NOTE_BYTES, "file_too_large"); return b.array().copyOf(b.position())
            }
        }
        override fun replace(name: String, bytes: ByteArray) {
            val f = file(name); if (Files.exists(f, NOFOLLOW_LINKS)) checkFile(f)
            need(bytes.size <= MAX_NOTE_BYTES, "file_too_large")
            beforeReplace(name)
            val tmp = file(".tmp-${UUID.randomUUID().toString().replace("-", "")}")
            Files.createFile(tmp, P.asFileAttribute(p600))
            try {
                FileChannel.open(tmp, WRITE, NOFOLLOW_LINKS).use { c -> val b=ByteBuffer.wrap(bytes); while(b.hasRemaining()) c.write(b); c.force(true) }
                Files.move(tmp, f, ATOMIC_MOVE, REPLACE_EXISTING); sync(p)
                afterReplace(name)
                need(read(name)?.contentEquals(bytes) == true, "verify_failed")
            } finally { Files.deleteIfExists(tmp) }
        }
        override fun delete(name: String) {
            val f = file(name); if (!Files.exists(f, NOFOLLOW_LINKS)) return
            checkFile(f); beforeDelete(name); Files.delete(f); sync(p)
            need(!Files.exists(f, NOFOLLOW_LINKS), "delete_failed")
        }
        override fun close() {}
    }
}
