package vn.live.assistant.phien

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.giong.*

/** QA independent: fake recognizer + virtual clock, never Android services/model/key/network. */
class QaA3CommitReviewTest {
    @Test fun noiseDoesNotPostponeButNewTextAt3499CancelsDeadline() {
        assertEquals(3500L, CauHinhNghe().imGuiMs)
        val b=BoNhanDangGia();val g=HenGioGia();val out=mutableListOf<vn.live.assistant.giong.Luot>()
        val p=PhienNghe(b,g,CauHinhNghe(),{out+=it},khoa=KhoaNhanDang())
        p.batDau();b.ban(SuKienNhan.Xong("câu đầu"))
        g.chay(300);b.ban(SuKienNhan.CoTieng);b.ban(SuKienNhan.Loi("no_match"))
        g.chay(3199);assertTrue(out.isEmpty());g.chay(1)
        assertEquals(listOf(vn.live.assistant.giong.Luot("câu đầu","silence",1)),out)
        p.dung()
        val b2=BoNhanDangGia();val g2=HenGioGia();val out2=mutableListOf<vn.live.assistant.giong.Luot>()
        val p2=PhienNghe(b2,g2,CauHinhNghe(),{out2+=it},khoa=KhoaNhanDang())
        p2.batDau();b2.ban(SuKienNhan.Xong("câu đầu"));g2.chay(3499)
        b2.ban(SuKienNhan.CoTieng);b2.ban(SuKienNhan.Tam("câu mới đang nói"))
        g2.chay(6000);assertTrue("Không cắt ngang đoạn mới sau partial",out2.isEmpty())
        b2.ban(SuKienNhan.Xong("câu mới đã xong nội dung"));g2.chay(3499)
        assertTrue(out2.isEmpty());g2.chay(1)
        assertEquals(listOf(vn.live.assistant.giong.Luot("câu đầu câu mới đã xong nội dung","silence",2)),out2)
        p2.dung()
    }
    @Test fun standaloneXongImmediatelyCommitsExistingTextOnlyOnce() {
        val b=BoNhanDangGia();val g=HenGioGia();val out=mutableListOf<vn.live.assistant.giong.Luot>()
        val p=PhienNghe(b,g,CauHinhNghe(),{out+=it},khoa=KhoaNhanDang())
        p.batDau();b.ban(SuKienNhan.Tam("mở hướng dẫn"));b.ban(SuKienNhan.Xong(""));g.chay(300)
        b.ban(SuKienNhan.Xong(" xong "))
        assertEquals(listOf(vn.live.assistant.giong.Luot("mở hướng dẫn","word",1)),out)
        g.chay(10000);assertEquals(1,out.size);p.dung()
    }
    @Test fun partialRetainedOnTransientErrorAndNoTextInLogs() {
        for (error in listOf("no_match","speech_timeout","busy")) {
            val b=BoNhanDangGia();val g=HenGioGia();val out=mutableListOf<vn.live.assistant.giong.Luot>();val logs=mutableListOf<String>()
            val p=PhienNghe(b,g,CauHinhNghe(),{out+=it},khoa=KhoaNhanDang(),nhatKy={logs+=it})
            p.batDau();b.ban(SuKienNhan.Tam("OWNER_TEXT_FIXTURE_NEVER_LOG"));b.ban(SuKienNhan.Loi(error))
            g.chay(3500);assertEquals(1,out.size);assertEquals("OWNER_TEXT_FIXTURE_NEVER_LOG",out.single().text)
            assertFalse(logs.any { "OWNER_TEXT_FIXTURE_NEVER_LOG" in it });assertTrue(logs.any{it.startsWith("chot by=")});p.dung()
        }
    }
    @Test fun uiPendingTextMatchesVoiceRetainedPartialThenClearsAtCommitAndStop() {
        val b=BoNhanDangGia();val g=HenGioGia();val logs=mutableListOf<String>()
        val may=object:MayDoc {override var nghe:((SuKienDoc)->Unit)?=null;override fun doc(id:String,doan:String){};override fun dung(){}}
        val dp=DieuPhien(may,TraLoiMau(g),{g.bayGio},b,g,nhatKy={logs+=it},khoa=KhoaNhanDang())
        dp.gui(SuKien.GiongDoc(true));dp.gui(SuKien.QuyenMic(true));dp.hoTro(HoTro(coTrenMay=true,daCai=listOf("vi-VN")));dp.gui(SuKien.BatDau)
        b.ban(SuKienNhan.Tam("OWNER_TEXT_FIXTURE_NEVER_LOG"));assertEquals("OWNER_TEXT_FIXTURE_NEVER_LOG",dp.tt.value.chuDangNghe)
        b.ban(SuKienNhan.Loi("no_match"));assertEquals("OWNER_TEXT_FIXTURE_NEVER_LOG",dp.tt.value.chuDangNghe)
        g.chay(3500);assertEquals("OWNER_TEXT_FIXTURE_NEVER_LOG",dp.tt.value.cauHoiCuoi);assertNull(dp.tt.value.chuDangNghe)
        assertEquals(1,dp.tt.value.soLuot);assertTrue(logs.any{it.startsWith("nhan tam_dau")})
        assertFalse(logs.any{"OWNER_TEXT_FIXTURE_NEVER_LOG" in it})
        dp.gui(SuKien.DungPhien);assertNull(dp.tt.value.chuDangNghe)
    }
    @Test fun stopOrPermanentRecognitionErrorCannotLaterCommitPartial() {
        for (stop in listOf("stop","language_unavailable","insufficient_permissions")) {
            val b=BoNhanDangGia();val g=HenGioGia();val out=mutableListOf<vn.live.assistant.giong.Luot>()
            val p=PhienNghe(b,g,CauHinhNghe(),{out+=it},khoa=KhoaNhanDang())
            p.batDau();b.ban(SuKienNhan.Xong("câu trước"));g.chay(300);b.ban(SuKienNhan.Tam("chữ mới"))
            if(stop=="stop")p.dung() else b.ban(SuKienNhan.Loi(stop))
            g.chay(20000);assertTrue(out.isEmpty());p.dung()
        }
    }
}
