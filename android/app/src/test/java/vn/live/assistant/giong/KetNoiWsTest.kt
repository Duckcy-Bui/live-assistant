package vn.live.assistant.giong

import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.io.OutputStream
import java.net.InetAddress
import java.net.ServerSocket
import java.net.Socket
import java.security.MessageDigest
import java.util.Base64
import java.util.concurrent.CountDownLatch
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

/** Máy chủ WebSocket giả trên 127.0.0.1 cổng tạm: kiểm bắt tay của client, đọc khung có mask, gửi khung không mask. */
class MayChuWsGia(private val tuChoi: Int? = null, private val acceptSai: Boolean = false) : AutoCloseable {
    private val ss = ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))
    val cong get() = ss.localPort
    val header = LinkedBlockingQueue<Map<String, String>>()
    val dongDau = LinkedBlockingQueue<String>()
    val chu = LinkedBlockingQueue<String>()
    val bin = LinkedBlockingQueue<ByteArray>()
    val pong = LinkedBlockingQueue<ByteArray>()
    val dongMa = LinkedBlockingQueue<Int>()
    @Volatile private var s: Socket? = null
    private lateinit var ra: OutputStream
    private val daBatTay = CountDownLatch(1)

    init { Thread({ chay() }, "ws-gia").apply { isDaemon = true }.start() }

    private fun chay() = runCatching {
        val k = ss.accept(); s = k
        val vao = k.getInputStream(); ra = k.getOutputStream()
        val dong = docDong(vao)
        dongDau.put(dong.firstOrNull() ?: "")
        header.put(dong.drop(1).associate { it.substringBefore(':').lowercase() to it.substringAfter(':').trim() })
        if (tuChoi != null) { ra.write("HTTP/1.1 $tuChoi Forbidden\r\nContent-Length: 0\r\n\r\n".toByteArray()); k.close(); return@runCatching }
        val key = header.peek()!!["sec-websocket-key"]!!
        val acc = if (acceptSai) "sai" else Base64.getEncoder().encodeToString(MessageDigest.getInstance("SHA-1")
            .digest((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").toByteArray()))
        ra.write("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: $acc\r\n\r\n".toByteArray())
        daBatTay.countDown()
        while (true) {
            val b0 = vao.read(); if (b0 < 0) break
            val b1 = vao.read()
            check(b1 and 0x80 != 0) { "client phải mask" }
            var n = (b1 and 0x7f).toLong()
            if (n == 126L) n = ((vao.read() shl 8) or vao.read()).toLong()
            else if (n == 127L) { n = 0; repeat(8) { n = (n shl 8) or vao.read().toLong() } }
            val mask = ByteArray(4).also { doc(vao, it) }
            val du = ByteArray(n.toInt()).also { doc(vao, it) }.let { d -> ByteArray(d.size) { (d[it].toInt() xor mask[it and 3].toInt()).toByte() } }
            when (b0 and 0x0f) {
                1 -> chu.put(String(du, Charsets.UTF_8)); 2 -> bin.put(du); 0xA -> pong.put(du)
                8 -> { dongMa.put(((du[0].toInt() and 0xff) shl 8) or (du[1].toInt() and 0xff)); break }
            }
        }
    }

    private fun docDong(vao: InputStream): List<String> {
        val ds = mutableListOf<String>(); val cur = StringBuilder()
        while (true) {
            val b = vao.read(); if (b < 0) return ds
            if (b == '\n'.code) { val x = cur.toString().trimEnd('\r'); cur.setLength(0); if (x.isEmpty()) return ds; ds += x } else cur.append(b.toChar())
        }
    }
    private fun doc(vao: InputStream, b: ByteArray) { var i = 0; while (i < b.size) { val n = vao.read(b, i, b.size - i); check(n > 0); i += n } }

    private fun khung(op: Int, du: ByteArray) {
        daBatTay.await(2, TimeUnit.SECONDS)
        val o = ByteArrayOutputStream(); o.write(0x80 or op)
        when { du.size < 126 -> o.write(du.size); du.size < 65536 -> { o.write(126); o.write(du.size shr 8); o.write(du.size and 0xff) }
            else -> { o.write(127); for (i in 7 downTo 0) o.write(((du.size.toLong() shr (8 * i)) and 0xff).toInt()) } }
        o.write(du); synchronized(this) { ra.write(o.toByteArray()); ra.flush() }
    }
    fun guiChu(s: String) = khung(1, s.toByteArray(Charsets.UTF_8))
    fun guiPing(b: ByteArray) = khung(9, b)
    fun guiDong(ma: Int) = khung(8, byteArrayOf((ma shr 8).toByte(), ma.toByte()))
    fun catNgang() { s?.close() }
    override fun close() { runCatching { s?.close() }; ss.close() }
}

class KetNoiWsTest {
    private val mayChu = mutableListOf<MayChuWsGia>()
    @After fun don() { mayChu.forEach { it.close() } }
    private fun may(tuChoi: Int? = null, acceptSai: Boolean = false) = MayChuWsGia(tuChoi, acceptSai).also { mayChu += it }
    private fun noi(m: MayChuWsGia) = KetNoiWs.noiCong(m.cong, mapOf("X-LA-STT-Token" to "tk-123"), 500, 1000)

    /** Chạy docMai trên luồng riêng, gom kết quả. */
    private class Doc(ws: KetNoiWs) {
        val chu = LinkedBlockingQueue<String>(); val ma = LinkedBlockingQueue<Int>()
        init { Thread({ ws.docMai({ chu.put(it) }, { ma.put(it) }) }).apply { isDaemon = true }.start() }
    }

    @Test fun batTayCoTokenVaHaiChieuKhung() {
        val m = may()
        val ws = noi(m)
        val h = m.header.poll(2, TimeUnit.SECONDS)!!
        assertEquals("tk-123", h["x-la-stt-token"])
        assertEquals("127.0.0.1:${m.cong}", h["host"])
        assertNull("app native không gửi Origin", h["origin"])
        val d = Doc(ws)
        ws.guiChu("""{"type":"hello","proto":1}""")
        assertEquals("""{"type":"hello","proto":1}""", m.chu.poll(2, TimeUnit.SECONDS))
        val am = ByteArray(3200) { it.toByte() }                     // độ dài 2 byte (126)
        ws.guiBin(am)
        assertArrayEquals(am, m.bin.poll(2, TimeUnit.SECONDS))
        val dai = "chữ Việt ".repeat(40)                             // khung máy chủ dài > 125 byte
        m.guiChu(dai)
        assertEquals(dai, d.chu.poll(2, TimeUnit.SECONDS))
        m.guiPing(byteArrayOf(1, 2, 3))
        assertArrayEquals(byteArrayOf(1, 2, 3), m.pong.poll(2, TimeUnit.SECONDS))
        m.guiDong(4409)
        assertEquals(4409, d.ma.poll(2, TimeUnit.SECONDS))
    }

    @Test fun matKetNoiLa1006VaDongChuDong() {
        val m = may(); val ws = noi(m); val d = Doc(ws)
        m.header.poll(2, TimeUnit.SECONDS)
        m.catNgang()
        assertEquals(1006, d.ma.poll(2, TimeUnit.SECONDS))
        val m2 = may(); val ws2 = noi(m2); Doc(ws2)
        ws2.dong(1000)
        assertEquals(1000, m2.dongMa.poll(2, TimeUnit.SECONDS))
        try { ws2.guiChu("x"); fail() } catch (e: LoiKetNoi) { assertEquals("da_dong", e.ma) }
    }

    @Test fun chiNoi127VaDuongStt() {
        // lead 11:13: không có tham số host/đường; đường bắt tay luôn /stt, Host 127.0.0.1:<cổng>; noi() chỉ cổng 8771
        val m = may(); noiThu(m)
        val dong = m.dongDau.poll(2, TimeUnit.SECONDS)!!
        assertEquals("GET /stt HTTP/1.1", dong)
        assertEquals(8771, KetNoiWs.CONG_STT)
        val tham = KetNoiWs.Companion::class.java.declaredMethods.filter { it.name == "noi" }.flatMap { it.parameterTypes.toList() }
        assertTrue("noi() không nhận String host/đường ngoài header", tham.none { it == String::class.java })
        try { KetNoiWs.noiCong(80, emptyMap(), 100, 100); fail() } catch (_: IllegalArgumentException) {}
    }
    private fun noiThu(m: MayChuWsGia) = runCatching { noi(m) }

    @Test fun acceptChuanRfc6455() {
        // vector mẫu RFC 6455 mục 1.3: độc lập với GUID trong mã (A06 22:31: GUID chép sai, server giả sai theo)
        assertEquals("s3pPLMBiTxaQ9kYGzzhZRbK+xOo=", KetNoiWs.accept("dGhlIHNhbXBsZSBub25jZQ=="))
    }

    @Test fun loiBatTay() {
        fun ma(f: () -> Unit) = try { f(); null } catch (e: LoiKetNoi) { e.ma }
        assertEquals("http_403", ma { noi(may(tuChoi = 403)) })
        assertEquals("bat_tay", ma { noi(may(acceptSai = true)) })
        val dong = ServerSocket(0, 1, InetAddress.getByName("127.0.0.1")); val cong = dong.localPort; dong.close()
        assertEquals("tu_choi", ma { KetNoiWs.noiCong(cong, emptyMap(), 500, 1000) })
    }
}

class JsonPhangTest {
    @Test fun vietVaDoc() {
        val s = JsonPhang.viet(mapOf("type" to "hello", "proto" to 1, "on" to true, "x" to null, "t" to "a\"b\\c\nđ"))
        assertEquals("""{"type":"hello","proto":1,"on":true,"x":null,"t":"a\"b\\c\nđ"}""", s)
        assertEquals(mapOf("type" to "hello", "proto" to 1L, "on" to true, "x" to null, "t" to "a\"b\\c\nđ"), JsonPhang.doc(s))
        assertEquals(mapOf("w" to listOf("xong", "hết"), "u" to "é"), JsonPhang.doc("""{ "w" : ["xong","hết"], "u":"é" }"""))
        for (sai in listOf("", "[]", "{", """{"a":1,}""", """{"a":{"b":1}}""", """{"a":1} x""")) assertNull(sai, JsonPhang.doc(sai))
    }

    @Test fun suKienCapTuJson() {
        assertEquals(SuKienCap.Chot("Mở README.", "word"), SuKienCap.tuJson("""{"type":"final","turn":3,"text":"Mở README.","by":"word","stt_ms":412.5}"""))
        assertEquals(SuKienCap.Cho(null), SuKienCap.tuJson("""{"type":"pending","turn":3,"remaining_ms":null}"""))
        assertEquals(SuKienCap.Cho(4550), SuKienCap.tuJson("""{"type":"pending","turn":3,"remaining_ms":4550}"""))
        assertEquals(SuKienCap.CoTieng(2), SuKienCap.tuJson("""{"type":"speech","turn":2}"""))
        assertEquals(SuKienCap.ThongBao("stt_recovering"), SuKienCap.tuJson("""{"type":"notice","code":"stt_recovering"}"""))
        assertNull(SuKienCap.tuJson("""{"type":"ready","proto":1}"""))
        assertNull(SuKienCap.tuJson("""{"type":"final"}"""))
        assertTrue(SuKienCap.tuJson("""{"type":"rejected","turn":1,"reason":"hallucination"}""") is SuKienCap.BoQua)
    }
}
