package vn.live.assistant.phien

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import vn.live.assistant.brain.Pricing
import vn.live.assistant.brain.TokenUsage
import java.io.File
import java.math.BigDecimal

class CauHinhTraLoiTest {
    @Test fun hoSoChungTuAssetGiongMayTinh() {
        // test JVM chạy ở thư mục module app
        val json = File("src/main/assets/profiles/catalog.json").readText(Charsets.UTF_8)
        val chung = CauHinhTraLoi.hoSo(json).get()
        assertEquals("chung", chung.id)
        assertTrue(chung.systemPrompt.startsWith("Bạn là Live Assistant"))
        assertTrue(chung.systemPrompt.toByteArray(Charsets.UTF_8).size <= 2400)
        // cùng nguồn đã ghim của la-brain (PROVENANCE.json)
        assertTrue(json.contains("c30a6432ae1ddebf000f1a867972e1cdbab9faece9aeac409f811f4e6748086f"))
    }

    @Test fun giaGhimKhopTestGiaMayTinh() {
        // server/brain/test_t496_prices.py: Usage(1000,10) với giá H5.5 → 3,4125đ
        val e = Pricing.estimate(TokenUsage(1000, 10), CauHinhTraLoi.GIA_HAIKU_55, "3250")!!
        assertEquals(0, e.vnd.compareTo(BigDecimal("3.4125")))
        assertEquals(240, CauHinhTraLoi.MAX_TOKENS)
    }
}
