package vn.live.assistant.giong

import java.io.ByteArrayOutputStream
import java.io.EOFException
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.Socket
import java.security.MessageDigest
import java.security.SecureRandom
import java.util.Base64

// L-61 (la-voice, docs/spike/android-stt-usb.md): client WebSocket tối giản (RFC 6455) trên java.net.Socket, không
// thêm thư viện. Điều kiện mạng (lead 11:13): CHỈ nối 127.0.0.1:8771/stt qua adb reverse — địa chỉ, cổng, đường cố định
// bên trong lớp này, bên gọi không truyền host; nối bằng địa chỉ IP (không phân giải tên), kiểm lại địa chỉ loopback sau
// khi nối. Không TLS. Khung gửi có mask; khung nhận không mask.
// Gửi đồng bộ (synchronized); đọc trên một luồng riêng, callback chạy trên luồng đọc (bên dùng tự chuyển luồng).

class LoiKetNoi(val ma: String) : IOException(ma)

class KetNoiWs private constructor(private val sock: Socket, private val vao: InputStream, private val ra: OutputStream) {
    private val ngauNhien = SecureRandom()
    @Volatile private var daDong = false

    companion object {
        // RFC 6455 mục 1.3. Bản trước chép sai 4 ký tự cuối (…C11B65) và server giả trong test cũng sai theo, nên test
        // vẫn pass; A06 22:31 mọi lần nối /stt đều 'bat_tay'. Test acceptChuanRfc6455 ghim vector mẫu của RFC.
        private const val GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

        /** Giá trị Sec-WebSocket-Accept đúng cho [key] (RFC 6455). */
        internal fun accept(key: String): String = Base64.getEncoder().encodeToString(
            MessageDigest.getInstance("SHA-1").digest((key + GUID).toByteArray(Charsets.ISO_8859_1)))
        const val TOI_DA_KHUNG = 64 * 1024
        const val CONG_STT = 8771
        private const val DUONG_STT = "/stt"
        private val LOOPBACK: InetAddress = InetAddress.getByAddress("127.0.0.1", byteArrayOf(127, 0, 0, 1))

        /** Nối 127.0.0.1:8771/stt và bắt tay. Ném LoiKetNoi("tu_choi" | "het_han" | "http_<mã>" | "bat_tay") — không chứa
         *  header/token. Không có tham số host/cổng/đường. */
        fun noi(header: Map<String, String>, hanNoiMs: Int, hanBatTayMs: Int): KetNoiWs =
            noiCong(CONG_STT, header, hanNoiMs, hanBatTayMs)

        /** Chỉ cho test JVM (server giả ở cổng tạm). Vẫn 127.0.0.1 và /stt cố định. */
        internal fun noiCong(port: Int, header: Map<String, String>, hanNoiMs: Int, hanBatTayMs: Int): KetNoiWs {
            require(port in 1024..65535)
            val host = "127.0.0.1"
            val duong = DUONG_STT
            val s = Socket()
            try {
                s.tcpNoDelay = true
                try { s.connect(InetSocketAddress(LOOPBACK, port), hanNoiMs) } catch (e: java.net.SocketTimeoutException) {
                    throw LoiKetNoi("het_han")
                } catch (e: IOException) { throw LoiKetNoi("tu_choi") }
                if (!s.inetAddress.isLoopbackAddress || s.port != port) throw LoiKetNoi("bat_tay")
                s.soTimeout = hanBatTayMs
                val key = Base64.getEncoder().encodeToString(ByteArray(16).also { SecureRandom().nextBytes(it) })
                val yeuCau = buildString {
                    append("GET $duong HTTP/1.1\r\nHost: $host:$port\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n")
                    append("Sec-WebSocket-Key: $key\r\nSec-WebSocket-Version: 13\r\n")
                    for ((k, v) in header) append("$k: $v\r\n")
                    append("\r\n")
                }
                val ra = s.getOutputStream()
                ra.write(yeuCau.toByteArray(Charsets.ISO_8859_1)); ra.flush()
                val vao = s.getInputStream().buffered()
                val dong = try { docHeaderHttp(vao) } catch (e: java.net.SocketTimeoutException) { throw LoiKetNoi("het_han") }
                kiemPhanHoi(dong, key)
                s.soTimeout = 0
                return KetNoiWs(s, vao, ra)
            } catch (e: Exception) {
                runCatching { s.close() }
                throw if (e is LoiKetNoi) e else LoiKetNoi("bat_tay")
            }
        }

        private val DONG_TRANG_THAI = Regex("^HTTP/1\\.1 (\\d{3})(?: .*)?$")

        /** Kiểm phản hồi bắt tay (RFC 6455 mục 4.1, review la-brain d476d38): Status-Line "HTTP/1.1 101"; đúng một
         *  Upgrade = websocket; Connection có token Upgrade (tách theo dấu phẩy, không so chuỗi con); đúng một
         *  Sec-WebSocket-Accept khớp [key]; không có Sec-WebSocket-Extensions/Protocol (request không đề nghị). Tên và giá
         *  trị không phân biệt hoa thường (trừ Accept). Sai → LoiKetNoi("http_<mã>") nếu mã khác 101, còn lại "bat_tay". */
        internal fun kiemPhanHoi(dong: List<String>, key: String) {
            val m = DONG_TRANG_THAI.matchEntire(dong.firstOrNull() ?: "") ?: throw LoiKetNoi("bat_tay")
            if (m.groupValues[1] != "101") throw LoiKetNoi("http_${m.groupValues[1]}")
            val h = dong.drop(1).map {
                val i = it.indexOf(':')
                if (i <= 0) throw LoiKetNoi("bat_tay")
                it.substring(0, i).trim().lowercase() to it.substring(i + 1).trim()
            }
            fun cua(ten: String) = h.filter { it.first == ten }.map { it.second }
            val upgrade = cua("upgrade")
            if (upgrade.size != 1 || !upgrade[0].equals("websocket", ignoreCase = true)) throw LoiKetNoi("bat_tay")
            if (cua("connection").flatMap { it.split(',') }.none { it.trim().equals("upgrade", ignoreCase = true) })
                throw LoiKetNoi("bat_tay")
            if (cua("sec-websocket-extensions").isNotEmpty() || cua("sec-websocket-protocol").isNotEmpty())
                throw LoiKetNoi("bat_tay")
            val acc = cua("sec-websocket-accept")
            if (acc.size != 1 || acc[0] != accept(key)) throw LoiKetNoi("bat_tay")
        }

        private fun docHeaderHttp(vao: InputStream): List<String> {
            val dong = mutableListOf<String>()
            val cur = StringBuilder()
            var tong = 0
            while (true) {
                val b = vao.read()
                if (b < 0) throw EOFException()
                if (++tong > 8192) throw LoiKetNoi("bat_tay")
                if (b == '\n'.code) {
                    val s = cur.toString().trimEnd('\r'); cur.setLength(0)
                    if (s.isEmpty()) return dong
                    dong += s
                } else cur.append(b.toChar())
            }
        }
    }

    fun guiChu(s: String) = guiKhung(0x1, s.toByteArray(Charsets.UTF_8))
    fun guiBin(b: ByteArray) = guiKhung(0x2, b)

    /** Đóng chủ động (gửi khung close nếu còn được). */
    fun dong(ma: Int = 1000) {
        if (daDong) return
        runCatching { guiKhung(0x8, byteArrayOf((ma shr 8).toByte(), ma.toByte())) }
        daDong = true
        runCatching { sock.close() }
    }

    @Synchronized
    private fun guiKhung(op: Int, du: ByteArray) {
        if (daDong) throw LoiKetNoi("da_dong")
        val n = du.size
        val dau = ByteArrayOutputStream(14)
        dau.write(0x80 or op)
        when {
            n < 126 -> dau.write(0x80 or n)
            n < 65536 -> { dau.write(0x80 or 126); dau.write(n shr 8); dau.write(n and 0xff) }
            else -> { dau.write(0x80 or 127); for (i in 7 downTo 0) dau.write(((n.toLong() shr (8 * i)) and 0xff).toInt()) }
        }
        val mask = ByteArray(4).also { ngauNhien.nextBytes(it) }
        dau.write(mask)
        val bd = ByteArray(n) { (du[it].toInt() xor mask[it and 3].toInt()).toByte() }
        ra.write(dau.toByteArray()); ra.write(bd); ra.flush()
    }

    /** Đọc tới khi đóng: [chu] cho khung text, [dong] đúng một lần với mã đóng (1006 nếu mất kết nối). Chặn luồng gọi. */
    fun docMai(chu: (String) -> Unit, dong: (Int) -> Unit) {
        var ma = 1006
        try {
            val manh = ByteArrayOutputStream()
            var opManh = 0
            while (true) {
                val b0 = docByte(); val b1 = docByte()
                val fin = b0 and 0x80 != 0
                val op = b0 and 0x0f
                if (b1 and 0x80 != 0) throw LoiKetNoi("khung_mask")     // máy chủ không được mask
                var n = (b1 and 0x7f).toLong()
                if (n == 126L) n = ((docByte() shl 8) or docByte()).toLong()
                else if (n == 127L) { n = 0; repeat(8) { n = (n shl 8) or docByte().toLong() } }
                if (n > TOI_DA_KHUNG) throw LoiKetNoi("khung_lon")
                val du = ByteArray(n.toInt()).also { docDu(it) }
                when (op) {
                    0x8 -> { ma = if (du.size >= 2) ((du[0].toInt() and 0xff) shl 8) or (du[1].toInt() and 0xff) else 1005; break }
                    0x9 -> runCatching { guiKhung(0xA, du) }
                    0xA -> {}
                    0x1, 0x2, 0x0 -> {
                        if (op != 0) { opManh = op; manh.reset() }
                        manh.write(du)
                        if (manh.size() > TOI_DA_KHUNG) throw LoiKetNoi("khung_lon")
                        if (fin) { if (opManh == 0x1) chu(manh.toString(Charsets.UTF_8.name())); manh.reset() }
                    }
                }
            }
        } catch (_: Exception) {
        } finally {
            daDong = true
            runCatching { sock.close() }
            dong(ma)
        }
    }

    private fun docByte(): Int { val b = vao.read(); if (b < 0) throw EOFException(); return b }
    private fun docDu(b: ByteArray) {
        var i = 0
        while (i < b.size) { val n = vao.read(b, i, b.size - i); if (n < 0) throw EOFException(); i += n }
    }
}

/** JSON phẳng cho giao thức /stt: object một tầng, giá trị là chuỗi / số / bool / null / mảng chuỗi. */
object JsonPhang {
    fun chuoi(s: String): String = buildString {
        append('"')
        for (c in s) when (c) {
            '"' -> append("\\\""); '\\' -> append("\\\\"); '\n' -> append("\\n"); '\r' -> append("\\r"); '\t' -> append("\\t")
            else -> if (c < ' ') append("\\u%04x".format(c.code)) else append(c)
        }
        append('"')
    }

    fun viet(m: Map<String, Any?>): String = m.entries.joinToString(",", "{", "}") { (k, v) ->
        chuoi(k) + ":" + when (v) {
            null -> "null"; is String -> chuoi(v); is Boolean, is Int, is Long -> v.toString()
            else -> throw IllegalArgumentException("kiểu không hỗ trợ")
        }
    }

    /** Trả null nếu không phải object JSON hợp lệ theo phạm vi trên. */
    fun doc(s: String): Map<String, Any?>? = runCatching { Doc(s).object_() }.getOrNull()

    private class Doc(val s: String) {
        var i = 0
        fun object_(): Map<String, Any?> {
            khoang(); ky('{'); val m = LinkedHashMap<String, Any?>()
            khoang()
            if (s[i] == '}') { i++; return het(m) }
            while (true) {
                khoang(); val k = chuoi_(); khoang(); ky(':'); khoang()
                m[k] = gia()
                khoang()
                if (s[i] == ',') { i++; continue }
                ky('}'); return het(m)
            }
        }
        fun het(m: Map<String, Any?>): Map<String, Any?> { khoang(); require(i == s.length); return m }
        fun gia(): Any? = when (s[i]) {
            '"' -> chuoi_()
            '[' -> { i++; val ds = mutableListOf<String>(); khoang()
                if (s[i] == ']') { i++ } else while (true) { khoang(); ds += chuoi_(); khoang(); if (s[i] == ',') { i++; continue }; ky(']'); break }
                ds }
            't' -> { tu("true"); true }
            'f' -> { tu("false"); false }
            'n' -> { tu("null"); null }
            else -> so()
        }
        fun so(): Number {
            val bd = i
            while (i < s.length && (s[i].isDigit() || s[i] in "+-.eE")) i++
            val t = s.substring(bd, i)
            return t.toLongOrNull() ?: t.toDouble()
        }
        fun chuoi_(): String {
            ky('"'); val b = StringBuilder()
            while (true) {
                val c = s[i++]
                when {
                    c == '"' -> return b.toString()
                    c == '\\' -> when (val e = s[i++]) {
                        '"', '\\', '/' -> b.append(e); 'b' -> b.append('\b'); 'f' -> b.append('\u000c')
                        'n' -> b.append('\n'); 'r' -> b.append('\r'); 't' -> b.append('\t')
                        'u' -> { b.append(s.substring(i, i + 4).toInt(16).toChar()); i += 4 }
                        else -> throw IllegalArgumentException()
                    }
                    c < ' ' -> throw IllegalArgumentException()
                    else -> b.append(c)
                }
            }
        }
        fun tu(w: String) { require(s.startsWith(w, i)); i += w.length }
        fun ky(c: Char) { require(s[i] == c); i++ }
        fun khoang() { while (i < s.length && s[i] in " \t\r\n") i++ }
    }
}
