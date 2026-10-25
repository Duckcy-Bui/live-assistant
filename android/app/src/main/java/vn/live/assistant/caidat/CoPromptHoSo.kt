package vn.live.assistant.caidat

import vn.live.assistant.brain.StreamJson
import java.nio.ByteBuffer
import java.nio.file.Files
import java.nio.file.LinkOption.NOFOLLOW_LINKS
import java.nio.file.Path
import java.nio.file.StandardOpenOption.READ
import java.nio.file.attribute.PosixFileAttributes
import java.nio.file.attribute.PosixFilePermissions

/** Opt-in riêng cho thử hồ sơ; không phải GO tiền, không tự tạo/ghi cờ. */
object CoPromptHoSo {
    const val TEP = "a5/in/profile-prompt.json"
    fun doc(text: String?): Boolean = runCatching {
        require(text != null && text.toByteArray(Charsets.UTF_8).size <= 256)
        val d = StreamJson.parse(text) as Map<*, *>
        d.keys == setOf("profile_prompt") && d["profile_prompt"] == true
    }.getOrDefault(false)
    fun docTep(files: Path): Boolean = runCatching {
        for (parent in listOf(files.resolve("a5"), files.resolve("a5/in")))
            require(!Files.isSymbolicLink(parent) && Files.isDirectory(parent, NOFOLLOW_LINKS))
        val path = files.resolve(TEP)
        fun attrs(): PosixFileAttributes {
            val a = Files.readAttributes(path, PosixFileAttributes::class.java, NOFOLLOW_LINKS)
            require(a.isRegularFile && a.size() in 1..256 && a.owner() == Files.getOwner(files, NOFOLLOW_LINKS) &&
                a.permissions() == PosixFilePermissions.fromString("rw-------") &&
                (Files.getAttribute(path, "unix:nlink", NOFOLLOW_LINKS) as Number).toInt() == 1)
            return a
        }
        val a = attrs()
        val buf = ByteBuffer.allocate(257)
        Files.newByteChannel(path, setOf(READ, NOFOLLOW_LINKS)).use { c -> while (buf.hasRemaining() && c.read(buf) > 0) {} }
        val b = attrs()
        require(a.fileKey() == b.fileKey() && a.size() == b.size() && a.lastModifiedTime() == b.lastModifiedTime() && buf.position() <= 256)
        doc(String(buf.array(), 0, buf.position(), Charsets.UTF_8))
    }.getOrDefault(false)
}
