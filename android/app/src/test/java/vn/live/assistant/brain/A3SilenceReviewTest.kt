package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.giong.*
import vn.live.assistant.phien.*

/** Review bafdefc: hẹn giờ/nhận dạng/nguồn/TTS giả, không Android hoặc mạng. */
class A3SilenceReviewTest {
    private val questions = listOf(
        "Nhắc tôi ba việc trước khi bắt đầu học: chuẩn bị vở, mở tài liệu và tắt thông báo.",
        "Tôi học hai mươi phút rồi nghỉ năm phút. Hai vòng như vậy hết bao nhiêu phút?",
        "Giải thích trong hai câu: bản sao lưu khác với bản gốc thế nào?",
        "Viết lại cho dễ hiểu: vui lòng hoàn tất tác vụ trước thời điểm mười bảy giờ.",
        "Tôi đang tạm dừng nhìn. Bạn có đọc được chữ trên màn hình hiện tại không?"
    )
    private class Speaker : MayDoc {
        override var nghe: ((SuKienDoc)->Unit)?=null
        val ids=mutableListOf<String>()
        override fun doc(id:String,doan:String) { ids+=id }
        override fun dung() {}
        fun finish() { val saved=ids.toList(); ids.clear(); saved.forEach { nghe?.invoke(SuKienDoc.CoAm(it)); nghe?.invoke(SuKienDoc.Xong(it)) } }
    }
    private class Source : NguonTraLoi {
        val calls=mutableListOf<Pair<Int,String>>()
        var output:GiaoChuTraLoi?=null
        override fun hoi(luot:Int,cau:String,giao:GiaoChuTraLoi) { calls+=luot to cau; output=giao }
        override fun huy(lyDo:String) {}
    }
    private fun five(pause:Long) {
        val bo=BoNhanDangGia(); val time=HenGioGia(); val source=Source(); val speaker=Speaker()
        val logs=mutableListOf<String>()
        val dp=DieuPhien(speaker,source,{time.bayGio},bo,time,khoa=KhoaNhanDang(),nhatKy={logs+=it})
        dp.gui(SuKien.GiongDoc(true)); dp.gui(SuKien.QuyenMic(true)); dp.hoTro(HoTro(coTrenMay=true,daCai=listOf("vi-VN"))); dp.gui(SuKien.BatDau)
        try {
            questions.forEachIndexed { i,q ->
                assertTrue(bo.dangNghe)
                bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Tam(q))
                assertEquals(q,dp.tt.value.chuDangNghe); assertEquals(i,source.calls.size)
                // Hết giọng -> bộ nhận dạng trả kết quả sau 1500 ms (GIẢ ĐỊNH, không đo máy).
                time.chay(1500)
                when(i) {
                    1 -> bo.ban(SuKienNhan.Xong(""))
                    2 -> bo.ban(SuKienNhan.Loi("no_match"))
                    3 -> bo.ban(SuKienNhan.Loi("speech_timeout"))
                    else -> bo.ban(SuKienNhan.Xong(q))
                }
                time.chay(300)
                // Nhiễu + lần nghe rỗng không được huỷ/đẩy hẹn chốt.
                bo.ban(SuKienNhan.CoTieng); time.chay(500); bo.ban(SuKienNhan.Xong(""))
                time.chay(300); bo.ban(SuKienNhan.CoTieng)
                time.chay(2399); assertEquals(i,source.calls.size)
                time.chay(1); assertEquals(i+1,source.calls.size)
                assertEquals(q,source.calls.last().second); assertNull(dp.tt.value.chuDangNghe)
                time.chay(pause-5000)
                assertEquals(i+1,source.calls.size) // không gửi trùng trong khoảng 5–6s
                source.output!!.onText("Đã nghe câu này. "); source.output!!.onEnd(); speaker.finish(); time.chay(300)
            }
            assertEquals((1..5).toList(),source.calls.map{it.first})
            assertEquals(questions,source.calls.map{it.second})
            assertEquals(5,logs.count{it.startsWith("chot by=silence")})
            assertTrue(questions.none { q -> logs.any { q in it } })
            assertTrue(logs.any{it.startsWith("hen_chot")})
        } finally { dp.gui(SuKien.DungPhien) }
    }
    @Test fun fiveQuestionsPause5000()=five(5000)
    @Test fun fiveQuestionsPause5500()=five(5500)
    @Test fun fiveQuestionsPause6000()=five(6000)

    @Test fun newPartialCancelsCommitUntilItsFinalButNoiseDoesNot() {
        val bo=BoNhanDangGia();val time=HenGioGia();val turns=mutableListOf<vn.live.assistant.giong.Luot>()
        val p=PhienNghe(bo,time,guiLuot={turns+=it},khoa=KhoaNhanDang());p.batDau()
        try {
            bo.ban(SuKienNhan.Xong("đoạn một"));time.chay(300)
            bo.ban(SuKienNhan.CoTieng);time.chay(3000)
            bo.ban(SuKienNhan.Tam("đoạn hai"));time.chay(1000)
            assertTrue(turns.isEmpty())
            bo.ban(SuKienNhan.Tam("đoạn hai"));bo.ban(SuKienNhan.Xong(""))
            time.chay(3499);assertTrue(turns.isEmpty());time.chay(1)
            assertEquals("đoạn một đoạn hai",turns.single().text)
        } finally { p.dung() }
    }
}
