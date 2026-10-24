package vn.live.assistant.phien

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.giong.*
import java.io.File

/** Fake callbacks/clock; exported logs contain numbers/codes only, never real owner text. */
class QaA4CandidateReviewTest {
    private class Doc : MayDoc {
        override var nghe:((SuKienDoc)->Unit)?=null
        val ids=mutableListOf<String>()
        override fun doc(id:String,doan:String){ids+=id}
        override fun dung(){}
    }
    private class Nguon : NguonTraLoi {
        var giao:GiaoChuTraLoi?=null
        override fun hoi(luot:Int,cau:String,giao:GiaoChuTraLoi){this.giao=giao}
        override fun huy(lyDo:String){}
    }
    private fun batDau(dp:DieuPhien) {
        dp.gui(SuKien.GiongDoc(true));dp.gui(SuKien.QuyenMic(true))
        dp.hoTro(HoTro(coTrenMay=true,daCai=listOf("vi-VN")));dp.gui(SuKien.BatDau)
    }
    @Test fun wordAndSegmentCommitUseCurrentRecognitionTimeNotNextTurn() {
        val logs=mutableListOf<String>()
        for (segment in listOf(false,true)) {
            val b=BoNhanDangGia();val h=HenGioGia();val n=Nguon();val log=mutableListOf<String>()
            val d=DieuPhien(Doc(),n,{h.bayGio},b,h,nhatKy={log+=it},khoa=KhoaNhanDang(),dongHoTuong={1792850000000L})
            h.chay(10000);batDau(d);h.chay(100)
            b.ban(SuKienNhan.Tam("OWNER_FIXTURE_NEVER_LOG"))
            if(segment)b.ban(SuKienNhan.Doan("OWNER_FIXTURE_NEVER_LOG")) else b.ban(SuKienNhan.Xong("OWNER_FIXTURE_NEVER_LOG"))
            h.chay(400)
            if(segment)b.ban(SuKienNhan.Doan("xong")) else b.ban(SuKienNhan.Xong("xong"))
            assertNull(d.tt.value.chuDangNghe)
            d.gui(SuKien.HuyTraLoi)
            val first=log.single{it.startsWith("moc luot=1 ")}
            assertTrue(first,first.contains(" chot_ms=10500 "))
            assertTrue(first,first.contains(" chu_nhan_cuoi_ms=10500 "))
            h.chay(1000);d.gui(SuKien.CauHoi("SECOND_FIXTURE"));d.gui(SuKien.HuyTraLoi)
            val second=log.single{it.startsWith("moc luot=2 ")}
            assertTrue(second,second.contains(" chu_nhan_cuoi_ms=- "))
            assertFalse(log.any{ "OWNER_FIXTURE" in it || "SECOND_FIXTURE" in it })
            assertNull(d.tt.value.chuDangNghe)
            d.gui(SuKien.DungPhien);logs+=listOf(first,second)
        }
        File("build/qa-a4-word.log").writeText(logs.joinToString("\n",postfix="\n"))
    }
    @Test fun absoluteCallbackLogAndListenAgainBothSurviveMerge() {
        val b=BoNhanDangGia();val h=HenGioGia();val n=Nguon();val m=Doc();val log=mutableListOf<String>()
        val d=DieuPhien(m,n,{h.bayGio},b,h,nhatKy={log+=it},khoa=KhoaNhanDang(),dongHoTuong={1792850000000L})
        h.chay(20000);batDau(d)
        b.ban(SuKienNhan.Tam("PENDING_FIXTURE"));assertEquals("PENDING_FIXTURE",d.tt.value.chuDangNghe)
        d.gui(SuKien.CauHoi("QUESTION_FIXTURE"));assertNull(d.tt.value.chuDangNghe)
        h.chay(50);n.giao!!.onText("Câu trả lời mẫu.");n.giao!!.onEnd()
        assertEquals(1,m.ids.size);h.chay(100);m.nghe!!(SuKienDoc.CoAm(m.ids.single()))
        h.chay(10);m.nghe!!(SuKienDoc.Xong(m.ids.single()))
        val first=log.single{it.startsWith("moc ")}
        assertTrue(first,first.contains(" chot_ms=20000 "))
        assertTrue(first,first.contains(" am_dau_cb_ms=20150 "))
        assertTrue(first,first.endsWith(" ket_ms=20160"))
        h.chay(300)
        val listen=log.single{it.startsWith("nghe_lai ")}
        assertTrue(listen,listen.startsWith("nghe_lai luot=1 mono_ms="))
        assertNull(d.tt.value.chuDangNghe)
        assertFalse(log.any{"PENDING_FIXTURE" in it || "QUESTION_FIXTURE" in it})
        d.gui(SuKien.DungPhien)
        File("build/qa-a4-timing.log").writeText(first+"\n"+listen+"\n")
    }
    @Test fun frameBodyUsesSameSeqAndNumericFieldNamesForAll15Cases() {
        val lines=mutableListOf<String>()
        for ((index,ca) in vn.live.assistant.xemanh.BoAnhA4.CA.withIndex()) {
            val k=vn.live.assistant.chup.KhungChup(byteArrayOf(1),20057,index.toLong()+1)
            val a=vn.live.assistant.xemanh.AnhDangHien(ca,20000)
            val body=vn.live.assistant.xemanh.BangChungKhung.moTa(k,a,20200) { bytes,image ->
                assertTrue(bytes === k.jpeg);assertEquals(ca.anh,image)
                "khop_anh=1.00000000 gan_nhat=$image khop_gan_nhat=1.00000000 gan_thu_hai=fixture_other khop_thu_hai=0.99960069 gap=0.00039931 hoa=0"
            }
            assertTrue(body.contains("seq=${index+1} ca=${ca.id} anh=${ca.anh} "))
            assertTrue(body.contains("khung_sau_doi_anh_ms=57"))
            // Prefix schema verified independently by candidate NguonShopTest; no Shop/client starts here.
            lines += "khung luot=${index+1} yeu_cau=fixture-session-${index+1} gui_ms=20200 co_anh=true $body"
        }
        File("build/qa-a4-frames.log").writeText(lines.joinToString("\n",postfix="\n"))
    }

}
