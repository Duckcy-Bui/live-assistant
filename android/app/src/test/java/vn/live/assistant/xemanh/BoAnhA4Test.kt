package vn.live.assistant.xemanh

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class BoAnhA4Test {
    private fun tep(anh: String) = File("src/main/assets/" + BoAnhA4.tep(anh))     // test JVM chạy ở thư mục module

    @Test fun mu14AnhTrongApkDungShaGhim() {
        assertEquals(14, BoAnhA4.SHA256.size)
        for ((anh, sha) in BoAnhA4.SHA256) assertEquals(anh, sha, BoAnhA4.sha256(tep(anh).readBytes()))
        // không đóng ảnh ngoài bộ (contact sheet, ảnh khác) vào assets/a4
        assertEquals(BoAnhA4.SHA256.keys.map { "$it.png" }.toSet(), File("src/main/assets/a4").list()!!.toSet())
    }

    @Test fun thuTu15CauTheoTaiLieu() {
        assertEquals(15, BoAnhA4.CA.size)
        assertEquals(listOf("A4-G01" to "general-01", "A4-G02" to "general-05"), BoAnhA4.CA.take(2).map { it.id to it.anh })
        assertEquals("general-01", BoAnhA4.CA.first { it.id == "A4-L01" }.anh)
        assertEquals("limit-black", BoAnhA4.CA.first { it.id == "A4-L04" }.anh)
        assertTrue(BoAnhA4.CA.all { it.anh in BoAnhA4.SHA256 })
    }

    @Test fun lechShaThiKhongNhan() {
        val b = tep("general-01").readBytes()
        assertTrue(BoAnhA4.dungSha("general-01", b))
        assertFalse(BoAnhA4.dungSha("general-05", b))
        assertFalse(BoAnhA4.dungSha("general-01", b.copyOf().also { it[100] = (it[100].toInt() xor 1).toByte() }))
        assertFalse(BoAnhA4.dungSha("contact-sheet", b))
    }
}
