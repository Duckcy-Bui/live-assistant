package vn.live.assistant.xemanh

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import vn.live.assistant.chup.KhungChup
import java.io.File

class HieuChinhA4Test {
    private val g01 = BoAnhA4.CA.first { it.id == "A4-G01" }
    private val g02 = BoAnhA4.CA.first { it.id == "A4-G02" }

    @Test fun ghiMotDongMoiKhiKhungHoacAnhDoi() {
        var k: KhungChup? = null
        var a: AnhDangHien? = null
        val log = mutableListOf<String>()
        val so = mutableListOf<String>()
        val hc = HieuChinhA4({ k }, { a }, { 5000L }, { _, anh -> so += anh; "khop_anh=0.5 hoa=0" }) { log += it }
        assertTrue(hc.lan())                                           // chưa có khung, chưa có ảnh: ghi một lần
        assertFalse(hc.lan())                                          // không đổi: không ghi lặp
        a = AnhDangHien(g01, null); assertTrue(hc.lan())
        a = AnhDangHien(g01, 4000L); assertTrue(hc.lan())              // mốc đã vẽ đổi
        k = KhungChup(byteArrayOf(1), 4500L, 7L); assertTrue(hc.lan())
        assertFalse(hc.lan())
        a = AnhDangHien(g02, 4800L); assertTrue(hc.lan())              // đổi ảnh, cùng khung 7: khung cũ hơn mốc vẽ
        assertEquals(listOf(
            "hieu_chinh lan=1 seq=- ca=- anh=- khung_tuoi_ms=- khung_sau_doi_anh_ms=-",
            "hieu_chinh lan=2 seq=- ca=A4-G01 anh=general-01 khung_tuoi_ms=- khung_sau_doi_anh_ms=-",
            "hieu_chinh lan=3 seq=- ca=A4-G01 anh=general-01 khung_tuoi_ms=- khung_sau_doi_anh_ms=-",
            "hieu_chinh lan=4 seq=7 ca=A4-G01 anh=general-01 khung_tuoi_ms=500 khung_sau_doi_anh_ms=500 khop_anh=0.5 hoa=0",
            "hieu_chinh lan=5 seq=7 ca=A4-G02 anh=general-05 khung_tuoi_ms=500 khung_sau_doi_anh_ms=-300 khop_anh=0.5 hoa=0",
        ), log)
        assertEquals(listOf("general-01", "general-05"), so)
    }

    @Test fun khongSoDuocThiGhiKhopAnhGach() {
        val log = mutableListOf<String>()
        HieuChinhA4({ KhungChup(byteArrayOf(1), 10L, 1L) }, { AnhDangHien(g01, 5L) }, { 20L }, { _, _ -> null }) { log += it }.lan()
        assertTrue(log.single().endsWith("khung_sau_doi_anh_ms=5 khop_anh=-"))
    }

    /** Như BaiDocCapTest: đường hiệu chỉnh không chạm brain/phiên/ShopAIKey/HTTP. */
    @Test fun duongHieuChinhKhongChamBrainHayShop() {
        val goc = File("src/main/java/vn/live/assistant")             // thư mục làm việc của unit test = android/app
        val tep = listOf("xemanh/HieuChinhA4.kt", "xemanh/BangChungKhung.kt", "xemanh/SoAnh.kt", "xemanh/SoKhungAndroid.kt",
                         "xemanh/XemAnhActivity.kt", "xemanh/BoAnhA4.kt", "chup/KhungChup.kt").map { File(goc, it) }
        assertTrue(tep.all { it.isFile })
        val cam = listOf("vn.live.assistant.brain", "vn.live.assistant.phien", "ShopMessagesClient", "NguonShop",
                         "MessagesCall", "HttpURLConnection", "java.net.URL", "URL(", "https://", "Socket")
        for (f in tep) {
            val s = f.readText()
            for (t in cam) assertFalse("${f.name} chứa $t", t in s)
        }
    }
}
