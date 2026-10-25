package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** Máy đọc giả: ghi các đoạn được giao; test tự bắn sự kiện. */
class MayDocGia : MayDoc {
    override var nghe: ((SuKienDoc) -> Unit)? = null
    val doan = mutableListOf<Pair<String, String>>()
    var dung = 0
    override fun doc(id: String, doan: String) { this.doan += id to doan }
    override fun dung() { dung++ }
    fun ban(e: SuKienDoc) = nghe?.invoke(e)
}

class DocTheoDoanTest {
    private var gio = 1000L
    private val kq = mutableListOf<KetQuaDoc>()
    private fun moi(may: MayDocGia) = DocTheoDoan(7, may, { gio }) { kq += it }

    @Test
    fun catTheoDoanLamSachVaHoanThanh() {
        val may = MayDocGia()
        val d = moi(may)
        gio += 40
        for (m in listOf("Bạn mở **README** ", "trước nhé. Sau đó ", "chạy `npm install`.\n```\nrm -rf x\n```")) d.feed(m)
        d.end()
        // Như bản máy tính (test_speech_telemetry: 3 đoạn, đoạn 3 "rm gạch rf x"): splitter cắt ở xuống dòng, dòng ```
        // không có chữ bị bỏ, dòng lệnh vẫn được đọc. Bản Android chưa đổi "-" thành "gạch" (LamSach chỉ phần cơ bản).
        assertEquals(listOf("7-0" to "Bạn mở README trước nhé.", "7-1" to "Sau đó chạy npm install.", "7-2" to "rm -rf x"), may.doan)
        gio += 100; may.ban(SuKienDoc.CoAm("7-0"))
        for (id in listOf("7-0", "7-1")) may.ban(SuKienDoc.Xong(id))
        assertEquals("chưa xong khi còn đoạn chưa đọc", 0, kq.size)
        may.ban(SuKienDoc.Xong("7-2"))
        assertEquals(KetQuaDoc(true, 3, 3, null, 40L, 140L, 40L, "Bạn mở **README** trước nhé. Sau đó chạy `npm install`. rm -rf x"), kq.single())
    }

    @Test
    fun loiMotDoanThiDungPhanConLai() {
        val may = MayDocGia()
        val d = moi(may)
        d.feed("Câu một. Câu hai. Câu ba. ")
        may.ban(SuKienDoc.Loi("7-0", "tts_-3"))
        assertEquals(1, may.dung)
        assertEquals("loi:tts_-3", kq.single().lyDo)
        d.feed("Câu bốn. "); may.ban(SuKienDoc.Xong("7-1"))
        assertEquals("sau khi dừng không giao thêm", 3, may.doan.size)
        assertEquals(1, kq.size)
    }

    @Test
    fun huyDungNgayBoSuKienMuon() {
        val may = MayDocGia()
        val d = moi(may)
        d.feed("Câu một. Câu hai. ")
        d.huy()
        may.ban(SuKienDoc.Xong("7-0"))
        assertEquals(KetQuaDoc(false, 2, 0, "huy", 0L, null, 0L), kq.single())
        assertEquals(1, may.dung)
    }

    @Test
    fun doanRongBiBoVaSuKienLaBiBo() {
        val may = MayDocGia()
        val d = moi(may)
        d.feed("**__**\nCâu thật. ")
        d.end()
        assertEquals(listOf("7-0" to "Câu thật."), may.doan)
        may.ban(SuKienDoc.Xong("9-0"))
        assertEquals(0, kq.size)
        may.ban(SuKienDoc.Xong("7-0"))
        assertNull(kq.single().lyDo)
    }
}
