package vn.live.assistant.giong

import org.junit.Test
import org.junit.Assert.*
import org.junit.runner.RunWith
import org.junit.runners.Parameterized
import java.net.ServerSocket
import java.net.InetAddress
import java.security.MessageDigest
import java.util.Base64
import java.util.concurrent.CompletableFuture
import java.util.concurrent.TimeUnit

// Fixture của la-brain d476d38 (server/brain/reviews/WsHandshakeReviewProbe.kt), lead 22:42: đưa vào suite làm test hồi quy
// bắt tay KetNoiWs. Chỉ đổi package và tên lớp; server TCP giả 127.0.0.1 cổng tạm.
private fun traoDoiBatTay(status: String, extra: String, acceptMode: String = "good"): Pair<Boolean,String> {
    val captured = CompletableFuture<String>()
    ServerSocket(0, 1, InetAddress.getByAddress(byteArrayOf(127,0,0,1))).use { server ->
        val worker = Thread {
            try {
                server.accept().use { s ->
                    s.soTimeout = 3000
                    val input = s.getInputStream().bufferedReader(Charsets.ISO_8859_1)
                    val lines = mutableListOf<String>()
                    while (true) { val line = input.readLine() ?: error("EOF"); if (line.isEmpty()) break; lines.add(line) }
                    val key = lines.first { it.startsWith("Sec-WebSocket-Key:") }.substringAfter(':').trim()
                    check(lines.first() == "GET /stt HTTP/1.1")
                    check(lines.contains("Sec-WebSocket-Version: 13"))
                    check(lines.none { it.startsWith("Sec-WebSocket-Extensions:") || it.startsWith("Sec-WebSocket-Protocol:") })
                    captured.complete(key)
                    val good = Base64.getEncoder().encodeToString(MessageDigest.getInstance("SHA-1")
                        .digest((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").toByteArray(Charsets.US_ASCII)))
                    val acc = when(acceptMode) {
                        "missing" -> ""
                        "wrong" -> "Sec-WebSocket-Accept: wrong\r\n"
                        "duplicate" -> "Sec-WebSocket-Accept: $good\r\nSec-WebSocket-Accept: wrong\r\n"
                        else -> "sEc-WeBsOcKeT-aCcEpT: $good\r\n"
                    }
                    s.getOutputStream().write(("$status\r\n$extra$acc\r\n").toByteArray(Charsets.ISO_8859_1))
                    s.getOutputStream().flush()
                }
            } catch(e: Throwable) { captured.completeExceptionally(e) }
        }.apply { isDaemon=true; start() }
        var ws: KetNoiWs? = null
        val accepted = try { ws=KetNoiWs.noiCong(server.localPort, emptyMap(), 1000, 2000); true }
            catch(e: LoiKetNoi) { false }
        finally { ws?.dong() }
        worker.join(4000)
        check(!worker.isAlive)
        return accepted to captured.get(1,TimeUnit.SECONDS)
    }
}

@RunWith(Parameterized::class)
class KetNoiWsBatTayTest(private val label:String, private val status:String,
    private val headers:String, private val mode:String, private val expected:Boolean) {
    companion object {
        private const val OK="HTTP/1.1 101 Switching Protocols"
        private const val H="Upgrade: websocket\r\nConnection: Upgrade\r\n"
        @JvmStatic @Parameterized.Parameters(name="{0}") fun cases(): List<Array<Any>> = listOf(
            arrayOf("valid",OK,H,"good",true),
            arrayOf("mixed_case_token_list",OK,"uPgRaDe: WebSocket\r\ncOnNeCtIoN: keep-alive, uPgRaDe\r\n","good",true),
            arrayOf("status200","HTTP/1.1 200 OK",H,"good",false),
            arrayOf("missing_accept",OK,H,"missing",false),
            arrayOf("wrong_accept",OK,H,"wrong",false),
            arrayOf("missing_upgrade",OK,"Connection: Upgrade\r\n","good",false),
            arrayOf("wrong_upgrade",OK,"Upgrade: h2c\r\nConnection: Upgrade\r\n","good",false),
            arrayOf("missing_connection",OK,"Upgrade: websocket\r\n","good",false),
            arrayOf("wrong_connection",OK,"Upgrade: websocket\r\nConnection: close\r\n","good",false),
            arrayOf("unsolicited_extension",OK,H+"Sec-WebSocket-Extensions: permessage-deflate\r\n","good",false),
            arrayOf("unsolicited_protocol",OK,H+"Sec-WebSocket-Protocol: unexpected\r\n","good",false),
            arrayOf("malformed_status","NOTHTTP 101 arbitrary",H,"good",false),
            arrayOf("duplicate_accept",OK,H,"duplicate",false)
        )
    }
    @Test fun handshakeContract() { assertEquals(label,expected,traoDoiBatTay(status,headers,mode).first) }
}

class KetNoiWsNonceTest {
    @Test fun fresh16ByteNonceAndRfcVector() {
        assertEquals("s3pPLMBiTxaQ9kYGzzhZRbK+xOo=",KetNoiWs.accept("dGhlIHNhbXBsZSBub25jZQ=="))
        val keys=(1..8).map {
            val (ok,key)=traoDoiBatTay("HTTP/1.1 101 Switching Protocols","Upgrade: websocket\r\nConnection: Upgrade\r\n")
            assertTrue(ok); assertEquals(16,Base64.getDecoder().decode(key).size);key
        }
        assertEquals(8,keys.toSet().size)
    }
}
