package vn.live.assistant.pin

import java.io.Closeable
import java.nio.ByteBuffer
import java.nio.channels.SeekableByteChannel
import java.nio.file.Files
import java.nio.file.LinkOption.NOFOLLOW_LINKS
import java.nio.file.Path
import java.nio.file.StandardOpenOption.CREATE_NEW
import java.nio.file.StandardOpenOption.WRITE
import java.nio.file.attribute.PosixFilePermissions

/** Chỉ bốn chỉ số pin/nhiệt; thiếu giữ null, không thêm text/âm/ảnh/key/bộ nhớ app. */
data class MauPin(val level: Int?, val temperature: Int?, val plugged: Int?, val thermalStatus: Int?) {
    fun json(): String {
        require(level == null || level in 0..100)
        require(plugged == 0) // Chỉ mẫu thực sự không cắm nguồn.
        require(thermalStatus == null || thermalStatus in 0..6)
        return "{\"level\":$level,\"temperature\":$temperature,\"plugged\":$plugged,\"thermal_status\":$thermalStatus}\n"
    }
}

class KhoPinNhiet(private val files: Path) {
    private val dir = files.resolve(THU_MUC)
    private val names = Regex("pin-([0-9]{1,18})-([A-Za-z0-9_-]{1,64})\\.jsonl")
    private fun thuMuc(create: Boolean): Boolean {
        require(!Files.isSymbolicLink(files) && Files.isDirectory(files, NOFOLLOW_LINKS))
        if (!Files.exists(dir, NOFOLLOW_LINKS)) {
            if (!create) return false
            Files.createDirectory(dir, PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")))
        }
        require(!Files.isSymbolicLink(dir) && Files.isDirectory(dir, NOFOLLOW_LINKS))
        require(Files.getPosixFilePermissions(dir, NOFOLLOW_LINKS) == PosixFilePermissions.fromString("rwx------"))
        require(Files.getOwner(dir, NOFOLLOW_LINKS) == Files.getOwner(files, NOFOLLOW_LINKS))
        return true
    }
    fun donQuaHan(now: Long) {
        if (!thuMuc(false)) return
        Files.newDirectoryStream(dir).use { paths -> for (path in paths) {
            val name = names.matchEntire(path.fileName.toString()) ?: continue
            val created = name.groupValues[1].toLongOrNull() ?: continue
            if (now > created && now - created > GIU_MS) runCatching {
                tepRieng(path, files) // Không xóa symlink/hardlink/tệp khác hoặc thư mục khác.
                Files.delete(path)
            }
        } }
    }
    fun daCoRun(runId: String): Boolean {
        if (!thuMuc(false)) return false
        Files.newDirectoryStream(dir).use { paths -> return paths.any { path ->
            names.matchEntire(path.fileName.toString())?.groupValues?.get(2) == runId
        } }
    }
    fun mo(go: GoPinNhiet, now: Long): TepPinNhiet {
        require(now > 0 && now < go.hetHan)
        thuMuc(true)
        require(!daCoRun(go.runId)) // Không nối/ghi đè run cũ sau khi stop hoặc app khởi động lại.
        val path = dir.resolve("pin-$now-${go.runId}.jsonl")
        val channel = Files.newByteChannel(path, setOf(CREATE_NEW, WRITE, NOFOLLOW_LINKS),
            PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")))
        return try { TepPinNhiet(path, files, channel, tepRieng(path, files).fileKey()) }
        catch (e: Exception) { channel.close(); throw e }
    }
    companion object {
        const val THU_MUC = "pin-nhiet"
        const val GIU_MS = 7 * 24 * 60 * 60 * 1000L
    }
}

class TepPinNhiet internal constructor(private val path: Path, private val files: Path,
    private val channel: SeekableByteChannel, private val identity: Any?) : Closeable {
    private var count = 0
    fun ghi(mau: MauPin) {
        require(count < GhiPinNhiet.TOI_DA_MAU)
        require(tepRieng(path, files).fileKey() == identity && channel.size() < 16_384)
        val bytes = ByteBuffer.wrap(mau.json().toByteArray(Charsets.UTF_8))
        while (bytes.hasRemaining()) channel.write(bytes)
        count++
    }
    override fun close() { channel.close() }
}
