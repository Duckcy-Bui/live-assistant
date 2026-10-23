package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Test

/** Ca âm QA, thêm vào sourceSets test bằng init script; không sửa nhánh voice. */
class QaVoiceReviewTest {
    @Test fun fatalErrorSurvivesPlaybackCallbacks() {
        val bo = BoNhanDangGia()
        val timer = HenGioGia()
        val p = PhienNghe(bo, timer, guiLuot = {})
        try {
            p.batDau()
            bo.ban(SuKienNhan.Loi("insufficient_permissions"))
            assertEquals(TrangThaiNghe.LOI, p.trangThai)
            p.datDangDoc(true)
            p.datDangDoc(false)
            timer.chay(1000)
            assertEquals("Callback đọc không phải lệnh thử lại nghe", 1, bo.batDau)
            assertEquals(TrangThaiNghe.LOI, p.trangThai)
        } finally { p.dung() }
    }

    @Test fun noMatchAfterNoiseDoesNotLoseBufferedUtterance() {
        val bo = BoNhanDangGia()
        val timer = HenGioGia()
        val turns = mutableListOf<Luot>()
        val p = PhienNghe(bo, timer, guiLuot = { turns += it })
        try {
            p.batDau()
            bo.ban(SuKienNhan.Xong("Câu hỏi đã nhận đủ"))
            timer.chay(300)
            bo.ban(SuKienNhan.CoTieng)
            bo.ban(SuKienNhan.Loi("no_match"))
            timer.chay(20_000)
            assertEquals(listOf(Luot("Câu hỏi đã nhận đủ", "silence", 1)), turns)
        } finally { p.dung() }
    }

    @Test fun emptyFinalAfterNoiseDoesNotLoseBufferedUtterance() {
        val bo = BoNhanDangGia()
        val timer = HenGioGia()
        val turns = mutableListOf<Luot>()
        val p = PhienNghe(bo, timer, guiLuot = { turns += it })
        try {
            p.batDau()
            bo.ban(SuKienNhan.Xong("Câu hỏi đã nhận đủ"))
            timer.chay(300)
            bo.ban(SuKienNhan.CoTieng)
            bo.ban(SuKienNhan.Xong(""))
            timer.chay(20_000)
            assertEquals(listOf(Luot("Câu hỏi đã nhận đủ", "silence", 1)), turns)
        } finally { p.dung() }
    }
}
