package vn.live.assistant.giong

import java.io.File
import java.nio.ByteBuffer
import java.nio.file.Files
import java.nio.file.LinkOption
import java.nio.file.StandardOpenOption
import java.nio.file.attribute.BasicFileAttributes

/** Điểm nối Q6: cờ riêng của A2 nút 5. Không phải GO, không tự biểu thị owner đã đồng ý.
 *  Server vẫn kiểm enabled + owner_q6_approved + kho an toàn. Không dùng trong phiên A3. */
object GhiAmBaiCap {
    const val TEP_CO = "a2/in/record-test.json"
    private const val TOI_DA_BYTE = 256
    // Android dùng ICU: cả hai ngoặc JSON literal phải escape (JVM chấp nhận dấu đóng trần).
    private val CO = Regex("""\s*\{\s*"record_test"\s*:\s*(true|false)\s*\}\s*""")
    private val CA = Regex("W(0[1-9]|[12][0-9]|30)")

    /** Chỉ đúng một field boolean, không nhận duplicate/field lạ/chuỗi "true"; thiếu/sai luôn tắt. */
    fun docCo(text: String?): Boolean = text != null && text.length <= TOI_DA_BYTE &&
        CO.matchEntire(text)?.groupValues?.get(1) == "true"

    /** Đường gọi cố định filesDir/TEP_CO; không theo symlink/FIFO, không đọc tệp lớn hay ghi/chmod cờ. */
    fun docCoTep(tep: File): Boolean = runCatching {
        val path = tep.toPath()
        val a = Files.readAttributes(path, BasicFileAttributes::class.java, LinkOption.NOFOLLOW_LINKS)
        if (!a.isRegularFile || a.size() > TOI_DA_BYTE) return@runCatching false
        Files.newByteChannel(path, setOf(StandardOpenOption.READ, LinkOption.NOFOLLOW_LINKS)).use { channel ->
            val buf = ByteBuffer.allocate(TOI_DA_BYTE + 1)
            while (buf.hasRemaining() && channel.read(buf) > 0) { /* đọc tối đa 257 byte */ }
            if (buf.position() > TOI_DA_BYTE) false else docCo(String(buf.array(), 0, buf.position(), Charsets.UTF_8))
        }
    }.getOrDefault(false)

    fun hello(hoSo: String, recordTest: Boolean = false): Map<String, Any?> =
        linkedMapOf<String, Any?>("type" to "hello", "proto" to 1, "profile" to hoSo, "client" to "a3").apply {
            if (recordTest) put("record_test", true)
        }

    /** ACK chỉ nói armed; không có ACK ghi từng tệp. Không opt-in thì bỏ qua record_test do server gửi. */
    fun armed(recordTest: Boolean, ready: Map<String, Any?>): Boolean = recordTest &&
        ready["type"] == "ready" && ready["proto"] == 1L && ready["record_test"] == true

    fun caHopLe(id: String): Boolean = CA.matches(id)

    fun boCauHopLe(cau: List<CauThu>): Boolean = cau.isNotEmpty() &&
        cau.all { caHopLe(it.id) } && cau.map { it.id }.distinct().size == cau.size
}
