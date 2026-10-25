package vn.live.assistant.pin

import java.nio.ByteBuffer
import java.nio.file.Files
import java.nio.file.LinkOption.NOFOLLOW_LINKS
import java.nio.file.Path
import java.nio.file.StandardOpenOption.READ
import java.nio.file.attribute.PosixFileAttributes
import java.nio.file.attribute.PosixFilePermissions
import java.time.OffsetDateTime
import vn.live.assistant.brain.StreamJson

/** GO riêng cho đo pin 0đ, không đọc/ghi GO trả tiền hoặc key. */
data class GoPinNhiet(val runId: String, val goRef: String, val hetHan: Long) {
    init { require(ID.matches(runId) && ID.matches(goRef) && hetHan > 0) }
    companion object {
        const val TEP = "go/pin-nhiet.json"
        const val TOI_DA_MS = 2 * 60 * 60 * 1000L
        private val ID = Regex("[A-Za-z0-9_-]{1,64}")
        fun doc(text: String, now: Long): GoPinNhiet? = try {
            require(now > 0 && text.toByteArray(Charsets.UTF_8).size <= 4096)
            val d = StreamJson.parse(text) as? Map<*, *> ?: error("invalid_pin_go")
            require(d.keys == setOf("version", "enabled", "run_id", "go_ref", "het_han"))
            require((d["version"] as? StreamJson.Number)?.raw == "1" && d["enabled"] == true)
            val run = d["run_id"] as String; val ref = d["go_ref"] as String
            require(ID.matches(run) && ID.matches(ref))
            val end = OffsetDateTime.parse(d["het_han"] as String).toInstant().toEpochMilli()
            require(end > now && end - now <= TOI_DA_MS)
            GoPinNhiet(run, ref, end)
        } catch (_: Exception) { null }

        /** Chỉ file thường600/cùngUID/1link, parent go không symlink; không tạo file/cờ. */
        fun docTep(files: Path, now: Long): GoPinNhiet? = runCatching {
            val parent = files.resolve("go")
            require(!Files.isSymbolicLink(parent) && Files.isDirectory(parent, NOFOLLOW_LINKS))
            val path = files.resolve(TEP)
            val before = tepRieng(path, files)
            require(before.size() in 1..4096)
            val buf = ByteBuffer.allocate(4097)
            Files.newByteChannel(path, setOf(READ, NOFOLLOW_LINKS)).use { channel ->
                while (buf.hasRemaining() && channel.read(buf) > 0) { }
            }
            val after = tepRieng(path, files)
            require(buf.position() <= 4096 && before.fileKey() == after.fileKey() &&
                before.size() == after.size() && before.lastModifiedTime() == after.lastModifiedTime())
            doc(String(buf.array(), 0, buf.position(), Charsets.UTF_8), now)
        }.getOrNull()
    }
}

internal fun tepRieng(path: Path, files: Path): PosixFileAttributes {
    val a = Files.readAttributes(path, PosixFileAttributes::class.java, NOFOLLOW_LINKS)
    require(a.isRegularFile && a.permissions() == PosixFilePermissions.fromString("rw-------"))
    require(a.owner() == Files.getOwner(files, NOFOLLOW_LINKS))
    require((Files.getAttribute(path, "unix:nlink", NOFOLLOW_LINKS) as Number).toInt() == 1)
    return a
}
