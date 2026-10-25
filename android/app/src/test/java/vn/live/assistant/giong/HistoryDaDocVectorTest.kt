package vn.live.assistant.giong

import com.google.gson.Gson
import org.junit.Assert.*
import org.junit.Test

/** Vector sinh từ SpeechStream._spoken PC thật, ACK hết đoạn; không ước played_ms của câu đang đọc. */
class HistoryDaDocVectorTest {
    private data class Ca(val id: String, val deltas: List<String>, val raw_segments: List<String>,
        val ack_count: Int, val finish: String, val spoken_text: String, val played: Int)
    private data class Bo(val schema: Int, val scope: String, val cases: List<Ca>)

    @Test fun khopOraclePython48CaVaBoAckMuonTrungSaiLuot() {
        val json = javaClass.classLoader!!.getResourceAsStream("brain/spoken-history-v1.json")!!
            .bufferedReader(Charsets.UTF_8).use { it.readText() }
        val bo = Gson().fromJson(json, Bo::class.java)
        assertEquals(48, bo.cases.size)
        assertEquals("completed_segments_only_no_played_ms", bo.scope)
        for (ca in bo.cases) {
            val may = MayDocGia()
            val ket = mutableListOf<KetQuaDoc>()
            val history = mutableListOf<KetQuaDoc>()
            val d = DocTheoDoan(7, may, { 0L }) { ket += it; assertEquals(1, history.size) }
            d.khiDocXong { history += it }
            ca.deltas.forEach(d::feed)
            // Hoàn thành giao chữ trước ACK; không được chốt history chỉ vì LLM xong.
            if (ca.finish != "error") d.end()
            assertTrue(ca.id, history.isEmpty())
            may.ban(SuKienDoc.Xong("8-0"))
            for (i in 0 until ca.ack_count) {
                may.ban(SuKienDoc.Xong("7-$i"))
                may.ban(SuKienDoc.Xong("7-$i")) // trùng không thêm chữ
            }
            if (ca.finish == "cancel") {
                may.ban(SuKienDoc.CoAm("7-${ca.ack_count}")); d.huy()
            }
            if (ca.finish == "error") d.onError("first_text_timeout")
            assertEquals(ca.id, ca.spoken_text, ket.single().chuDaDoc)
            assertEquals(ca.id, ca.played, ket.single().daDoc)
            assertEquals(ca.id, ket, history)
            may.ban(SuKienDoc.Xong("7-${ca.ack_count}")); d.onEnd(); d.huy()
            assertEquals(ca.id, 1, history.size)
        }
    }

    @Test fun wrapperChuyenCallbackLenLuongChinhVaLoiTtsGiuDoanTruoc() {
        val hang = ArrayDeque<() -> Unit>()
        val may = MayDocGia()
        val history = mutableListOf<String>()
        val d = DocTheoDoan(7, may, { 0L }) {}
        val g = d.giaoQua { hang.addLast(it) }
        g.khiDocXong { history += it.chuDaDoc }
        g.onText("Câu một. Câu hai. ")
        while (hang.isNotEmpty()) hang.removeFirst()()
        may.ban(SuKienDoc.Xong("7-0")); may.ban(SuKienDoc.Loi("7-1", "fixture"))
        assertEquals(listOf("Câu một."), history)
        may.ban(SuKienDoc.Xong("7-1"))
        assertEquals(1, history.size)
    }
}
