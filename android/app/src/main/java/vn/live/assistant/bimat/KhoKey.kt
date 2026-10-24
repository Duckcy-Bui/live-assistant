package vn.live.assistant.bimat

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.DataOutputStream
import java.io.File

// A3 (lead 10:16, android-a3-go-request.md mục 2): kho key dịch vụ trả lời. Key chỉ lưu dạng đã mã hoá AES-GCM bằng
// khoá trong Android Keystore (MaHoaKey), tệp nằm trong noBackupFilesDir của app. Không log key, không trả mẩu key,
// mã băm hay độ dài ra ngoài; nhãn phiên bản do chủ dự án đặt là thứ duy nhất được hiện/ghi vào GO.

/** Mã hoá/giải mã bằng một khoá không xuất ra được (Android: KeystoreAesGcm). AAD gắn nhãn + phiên bản tệp. */
interface MaHoaKey {
    fun maHoa(ro: ByteArray, aad: ByteArray): Pair<ByteArray, ByteArray>   // (iv, bản mã kèm tag)
    fun giaiMa(iv: ByteArray, ma: ByteArray, aad: ByteArray): ByteArray
    fun xoaKhoa()
}

object KiemKey {
    /** Cùng luật client brain kiểm trước khi gửi: 1–512 ký tự ASCII in được, không khoảng trắng. */
    fun loiKey(key: CharArray): String? = when {
        key.isEmpty() -> "rong"
        key.size > 512 -> "qua_dai"
        key.any { it.code !in 33..126 } -> "ky_tu_khong_hop_le"
        else -> null
    }

    /** Nhãn phiên bản: 1–32 ký tự [A-Za-z0-9._-]; không được lộ key: không chứa cả key (kể cả key 1–3 ký tự, QA R1),
     *  và không là mẩu ≥4 ký tự của key. Nhãn được ghi rõ trong tệp và hiện trên màn hình. */
    fun loiNhan(nhan: String, key: CharArray): String? {
        if (!Regex("[A-Za-z0-9._-]{1,32}").matches(nhan)) return "nhan_khong_hop_le"
        val k = String(key)
        return if (nhan.contains(k) || (nhan.length >= 4 && k.contains(nhan))) "nhan_trung_key" else null
    }
}

class KhoKey(val thuMuc: File, private val maHoa: MaHoaKey) {
    private val tep get() = File(thuMuc, TEN_TEP)

    fun coKey(): Boolean = tep.isFile

    /** Nhãn phiên bản của key đang lưu, hoặc null. Không cần giải mã. */
    fun nhan(): String? = runCatching { docTep()?.first }.getOrNull()

    /** Lưu key (đã kiểm) với nhãn; mảng [key] bị xoá về 0 sau khi lưu dù thành công hay lỗi. Trả mã lỗi hoặc null. */
    fun luu(key: CharArray, nhan: String): String? {
        try {
            KiemKey.loiKey(key)?.let { return it }
            KiemKey.loiNhan(nhan, key)?.let { return it }
            val tam = File(thuMuc, "$TEN_TEP.tam")
            // Lỗi Keystore/mã hóa/ghi tệp → mã lỗi, không ném ra callback của màn (QA R2); key cũ (nếu có) giữ nguyên
            // vì chỉ thay bằng đổi tên tệp tạm khi mọi bước đã xong.
            return try {
                val ro = String(key).toByteArray(Charsets.US_ASCII)
                val (iv, ma) = try { maHoa.maHoa(ro, aad(nhan)) } finally { ro.fill(0) }
                val buf = ByteArrayOutputStream()
                DataOutputStream(buf).use { o ->
                    o.writeInt(MAGIC); o.writeUTF(nhan)
                    o.writeShort(iv.size); o.write(iv)
                    o.writeInt(ma.size); o.write(ma)
                }
                thuMuc.mkdirs()
                // Ghi nguyên tử: tệp tạm cùng thư mục rồi đổi tên
                tam.writeBytes(buf.toByteArray())
                if (tam.renameTo(tep)) null else { tam.delete(); "ghi_loi" }
            } catch (e: Exception) {
                runCatching { if (tam.isFile) tam.delete() }
                "ghi_loi"
            }
        } finally {
            key.fill('\u0000')
        }
    }

    /** Key đã giải mã để đưa cho keyProvider của client (gọi ở luồng nền, sau khi đã giữ chỗ). Null nếu không có
     *  hoặc không giải mã được (khoá Keystore mất, tệp hỏng, nhãn bị sửa). */
    fun doc(): String? {
        val (nhan, iv, ma) = docTep() ?: return null
        return runCatching {
            val ro = maHoa.giaiMa(iv, ma, aad(nhan))
            try { String(ro, Charsets.US_ASCII) } finally { ro.fill(0) }
        }.getOrNull()
    }

    /** Xoá tệp key và khoá Keystore. Trả true chỉ khi bản key lưu trong app đã không còn (6.4: chỉ báo đã xóa khi xóa xong). */
    fun xoa(): Boolean {
        runCatching { tep.delete() }
        runCatching { File(thuMuc, "$TEN_TEP.tam").delete() }
        runCatching { maHoa.xoaKhoa() }
        return runCatching { !tep.exists() }.getOrDefault(false)
    }

    private fun docTep(): Triple<String, ByteArray, ByteArray>? {
        val f = tep
        if (!f.isFile) return null
        return runCatching {
            DataInputStream(ByteArrayInputStream(f.readBytes())).use { i ->
                require(i.readInt() == MAGIC)
                val nhan = i.readUTF()
                val iv = ByteArray(i.readUnsignedShort()).also { i.readFully(it) }
                val n = i.readInt(); require(n in 1..4096)
                val ma = ByteArray(n).also { i.readFully(it) }
                Triple(nhan, iv, ma)
            }
        }.getOrNull()
    }

    private fun aad(nhan: String) = "la-key-v1:$nhan".toByteArray(Charsets.UTF_8)

    companion object {
        const val TEN_TEP = "shopaikey.v1.bin"
        private const val MAGIC = 0x4C414B31   // "LAK1"
    }
}
