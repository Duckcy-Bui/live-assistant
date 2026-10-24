package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Test

/** Ca thuần cho KetNoiWs.kiemPhanHoi ngoài fixture la-brain d476d38: token Connection không so chuỗi con, Upgrade trùng,
 *  dòng header hỏng, phiên bản HTTP khác, mã khác 101 giữ dạng http_<mã>. */
class KetNoiWsKiemPhanHoiTest {
    private val key = "dGhlIHNhbXBsZSBub25jZQ=="
    private val acc = "Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo="
    private fun ma(vararg dong: String): String =
        try { KetNoiWs.kiemPhanHoi(dong.toList(), key); "ok" } catch (e: LoiKetNoi) { e.ma }

    @Test fun cacCa() {
        val ok = "HTTP/1.1 101 Switching Protocols"
        assertEquals("ok", ma(ok, "Upgrade: websocket", "Connection: Upgrade", acc))
        assertEquals("ok", ma("HTTP/1.1 101", "UPGRADE: WEBSOCKET", "Connection: keep-alive", "connection: upgrade", acc))
        assertEquals("bat_tay", ma(ok, "Upgrade: websocket", "Connection: notupgrade", acc))
        assertEquals("bat_tay", ma(ok, "Upgrade: websocket", "Upgrade: websocket", "Connection: Upgrade", acc))
        assertEquals("bat_tay", ma(ok, "Upgrade: websocket", "Connection: Upgrade", "rác không có hai chấm", acc))
        assertEquals("bat_tay", ma("HTTP/1.0 101 Switching Protocols", "Upgrade: websocket", "Connection: Upgrade", acc))
        assertEquals("bat_tay", ma("HTTP/1.1 1010 x", "Upgrade: websocket", "Connection: Upgrade", acc))
        assertEquals("http_403", ma("HTTP/1.1 403 Forbidden"))
        assertEquals("bat_tay", ma(ok, "Upgrade: websocket", "Connection: Upgrade", "sec-websocket-protocol: x", acc))
    }
}
