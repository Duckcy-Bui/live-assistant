package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ChonGiongTest {
    // Danh sách thật A06 22:43 (A2): 11 giọng vi-VN, 6 không cần mạng, 5 *-network; tất cả đã cài
    private val a06 = listOf("vi-VN-language" to false) +
        listOf("gft", "vic", "vid", "vie", "vif").flatMap { listOf("vi-vn-x-$it-local" to false, "vi-vn-x-$it-network" to true) }

    private fun ds() = a06.map { (ma, mang) -> GiongInfo(ma, "vi-VN", mang, false, 400) } +
        GiongInfo("en-us-x-sfg-local", "en-US", false, false) + GiongInfo("vi-vn-x-moi-local", "vi-VN", false, true)

    @Test
    fun chiGiongViTrenMayDaCai() {
        val g = ChonGiong.trenMay(ds())
        assertEquals(6, g.size)
        assertEquals(listOf("Giọng 1", "Giọng 2", "Giọng 3", "Giọng 4", "Giọng 5", "Giọng 6"), g.map { it.ten })
        assertEquals(listOf("vi-VN-language", "vi-vn-x-gft-local", "vi-vn-x-vic-local", "vi-vn-x-vid-local",
            "vi-vn-x-vie-local", "vi-vn-x-vif-local"), g.map { it.ma })
    }

    @Test
    fun giuGiongDaLuuNeuConHopLe() {
        val g = ChonGiong.trenMay(ds())
        assertEquals("vi-vn-x-vic-local", ChonGiong.chon(g, "vi-vn-x-vic-local")?.ma)
        assertEquals("vi-VN-language", ChonGiong.chon(g, "vi-vn-x-vic-network")?.ma, )
        assertNull(ChonGiong.chon(emptyList(), null))
    }
}
