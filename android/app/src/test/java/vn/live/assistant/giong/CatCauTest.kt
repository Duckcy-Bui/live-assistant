package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

// Kiểm chéo với CHÍNH server/voice/textnorm.py SentenceSplitter: test/resources/cat-cau-mau.txt do
// android/tools/sinh_mau_cat_cau.py sinh (321 chữ × đưa theo mẩu 1/3/7 ký tự và nguyên khối).
class CatCauTest {
    private data class Ca(val buoc: Int, val chu: String, val doan: List<String>)

    private fun unesc(s: String): String {
        val sb = StringBuilder()
        var i = 0
        while (i < s.length) {
            if (s[i] == '\\' && i + 1 < s.length) {
                sb.append(if (s[i + 1] == 'n') '\n' else s[i + 1]); i += 2
            } else { sb.append(s[i]); i++ }
        }
        return sb.toString()
    }

    private fun docMau(): List<Ca> {
        val dong = javaClass.classLoader!!.getResourceAsStream("cat-cau-mau.txt")!!.bufferedReader(Charsets.UTF_8).readLines()
        val out = mutableListOf<Ca>()
        var i = 0
        while (i < dong.size) {
            if (dong[i].startsWith("#CASE ")) {
                val buoc = dong[i].removePrefix("#CASE ").toInt()
                val chu = unesc(dong[i + 1])
                val doan = mutableListOf<String>()
                var j = i + 2
                while (j < dong.size && dong[j].startsWith("=")) { doan += unesc(dong[j].substring(1)); j++ }
                out += Ca(buoc, chu, doan)
                i = j
            } else i++
        }
        return out
    }

    private fun chay(chu: String, buoc: Int): List<String> {
        val c = CatCau()
        val out = mutableListOf<String>()
        if (buoc > 0) {
            var i = 0
            while (i < chu.length) { out += c.feed(chu.substring(i, minOf(i + buoc, chu.length))); i += buoc }
        } else out += c.feed(chu)
        return out + c.flush()
    }

    @Test
    fun khopPythonTrenMoiMau() {
        val mau = docMau()
        assertTrue("đọc được mẫu", mau.size >= 1000)
        val sai = mau.filter { chay(it.chu, it.buoc) != it.doan }
        assertEquals("số ca lệch so với Python: " + sai.take(3).joinToString { "${it.buoc}|${it.chu.take(60)}" }, 0, sai.size)
    }

    @Test
    fun lyDoCatDungNhanh() {
        val c = CatCau()
        assertEquals(listOf("Một mệnh đề đủ dài hơn hai lăm ký tự,"), c.feed("Một mệnh đề đủ dài hơn hai lăm ký tự, rồi tiếp"))
        assertEquals("first_comma", c.lyDo)
        assertEquals(listOf("Câu một."), CatCau().feed("Câu một. Câu hai"))
        assertEquals(emptyList<String>(), CatCau().feed("Chờ 3.5"))
    }
}
