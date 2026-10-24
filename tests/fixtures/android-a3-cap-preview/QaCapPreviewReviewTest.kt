package vn.live.assistant.phien

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.giong.*

/** 4110ed7: callback preview vào DieuPhien, kênh/micro/nguồn trả lời giả. */
class QaCapPreviewReviewTest {
    private class Doc : MayDoc {
        override var nghe:((SuKienDoc)->Unit)?=null
        override fun doc(id:String,doan:String){}
        override fun dung(){}
    }
    private class Nguon : NguonTraLoi {
        val questions=mutableListOf<String>()
        override fun hoi(luot:Int,cau:String,giao:GiaoChuTraLoi){questions+=cau}
        override fun huy(lyDo:String){}
    }
    @Test fun previewCaLuotChiHienThayTheKhongGuiNguonVaFinalGuiNgay() {
        val k=KenhGia();val mic=MicGia();val h=HenGioGia();val bo=BoNhanDangGia();val khoa=KhoaNhanDang()
        val log=mutableListOf<String>();val n=Nguon();lateinit var dp:DieuPhien
        dp=DieuPhien(Doc(),n,{h.bayGio},bo,h,nhatKy={log+=it},khoa=khoa,
            taoNguonNghe={may,gui,bao->ChonDuongNghe(h,{cb->cb(k,null)},
                {kenh,mat->PhienNgheCap(kenh,mic,h,guiLuot=gui,baoTrangThai=bao,khoa=khoa,mat=mat,
                    chuDangNghe={dp.gui(SuKien.ChuDangNghe(it))})},
                may,{d,ly->dp.gui(SuKien.DuongDoi(d,ly))},{may.dangCoDoan})})
        dp.gui(SuKien.GiongDoc(true));dp.gui(SuKien.QuyenMic(true))
        dp.hoTro(HoTro(coTrenMay=true,daCai=listOf("vi-VN")));dp.gui(SuKien.BatDau)
        k.ban(SuKienCap.Tam("PREVIEW_OWNER_FIXTURE_A"))
        assertEquals("PREVIEW_OWNER_FIXTURE_A",dp.tt.value.chuDangNghe)
        k.ban(SuKienCap.Tam("PREVIEW_OWNER_FIXTURE_B"))
        assertEquals("PREVIEW_OWNER_FIXTURE_B",dp.tt.value.chuDangNghe) // không nối A+B
        h.chay(7000);assertTrue(n.questions.isEmpty());assertEquals(0,dp.tt.value.soLuot)
        k.ban(SuKienCap.BoQua("ngan"));assertNull(dp.tt.value.chuDangNghe)
        k.ban(SuKienCap.Tam("PREVIEW_OWNER_FIXTURE_C"))
        k.ban(SuKienCap.Chot("FINAL_OWNER_FIXTURE","silence"))
        assertEquals(listOf("FINAL_OWNER_FIXTURE"),n.questions);assertEquals(1,dp.tt.value.soLuot)
        assertNull(dp.tt.value.chuDangNghe)
        k.ban(SuKienCap.Tam("PREVIEW_MUON_KHI_DOC"));assertNull(dp.tt.value.chuDangNghe)
        assertFalse(log.any { "OWNER_FIXTURE" in it || "PREVIEW_MUON" in it })
        dp.gui(SuKien.DungPhien);k.ban(SuKienCap.Tam("PREVIEW_MUON_SAU_DUNG"))
        assertNull(dp.tt.value.chuDangNghe);assertEquals(1,n.questions.size)
    }
    @Test fun previewBiChanTrongDuoiVongVaXoaKhiTamDungMatKenh() {
        val k=KenhGia();val mic=MicGia();val h=HenGioGia();val ui=mutableListOf<String?>()
        val p=PhienNgheCap(k,mic,h,guiLuot={},khoa=KhoaNhanDang(),chuDangNghe={ui+=it})
        p.batDau();k.ban(SuKienCap.Tam("A"));p.datDangDoc(true)
        assertEquals(listOf("A",null),ui)
        p.datDangDoc(false);k.ban(SuKienCap.Tam("MUON_TRUOC_300"));h.chay(299)
        k.ban(SuKienCap.Tam("MUON_299"));assertEquals(2,ui.size)
        h.chay(1);k.ban(SuKienCap.Tam("B"));assertEquals("B",ui.last())
        p.tamDung();assertNull(ui.last());k.ban(SuKienCap.Tam("MUON_TAM_DUNG"));assertEquals(4,ui.size)
        p.tiepTuc();k.ban(SuKienCap.Tam("C"));k.ban(SuKienCap.Dong(1006))
        assertEquals(listOf("C",null),ui.takeLast(2));val count=ui.size
        k.ban(SuKienCap.Tam("MUON_MAT_KENH"));assertEquals(count,ui.size);p.dung()
    }
}
