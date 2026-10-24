package vn.live.assistant.phien

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.giong.*

/** Giải xung đột 4eade52: JVM giả, không Android services/network/key. */
class QaA3MainMergeReviewTest {
    private class Doc : MayDoc {
        override var nghe: ((SuKienDoc)->Unit)? = null
        override fun doc(id:String,doan:String) {}
        override fun dung() {}
    }
    private class Nguon : NguonTraLoi {
        val cau=mutableListOf<String>()
        override fun hoi(luot:Int,cau:String,giao:GiaoChuTraLoi) { this.cau+=cau }
        override fun huy(lyDo:String) {}
    }
    private fun batDau(dp:DieuPhien) {
        dp.gui(SuKien.GiongDoc(true));dp.gui(SuKien.QuyenMic(true))
        dp.hoTro(HoTro(coTrenMay=true,daCai=listOf("vi-VN")));dp.gui(SuKien.BatDau)
    }
    @Test fun doanPartialMoiKhongCatNgangVaKhongLapFinalRong() {
        val b=BoNhanDangGia();val g=HenGioGia();val n=Nguon();val log=mutableListOf<String>()
        val p=DieuPhien(Doc(),n,{g.bayGio},b,g,nhatKy={log+=it},khoa=KhoaNhanDang())
        batDau(p)
        b.ban(SuKienNhan.Tam("DOAN_FIXTURE_A"));b.ban(SuKienNhan.Doan("DOAN_FIXTURE_A"))
        assertEquals("DOAN_FIXTURE_A",p.tt.value.chuDangNghe)
        g.chay(3499);b.ban(SuKienNhan.Tam("DOAN_FIXTURE_B"))
        g.chay(6000);assertTrue(n.cau.isEmpty())
        assertEquals("DOAN_FIXTURE_A DOAN_FIXTURE_B",p.tt.value.chuDangNghe)
        b.ban(SuKienNhan.Doan("DOAN_FIXTURE_B"));b.ban(SuKienNhan.Xong(""))
        assertEquals("DOAN_FIXTURE_A DOAN_FIXTURE_B",p.tt.value.chuDangNghe)
        g.chay(3499);assertTrue(n.cau.isEmpty());g.chay(1)
        assertEquals(listOf("DOAN_FIXTURE_A DOAN_FIXTURE_B"),n.cau)
        assertEquals(1,p.tt.value.soLuot);assertNull(p.tt.value.chuDangNghe)
        assertFalse(log.any { "DOAN_FIXTURE" in it })
        p.gui(SuKien.DungPhien);g.chay(10000);assertEquals(1,n.cau.size)
    }
    @Test fun capFinalGuiNgayKhongTimerGoogleVaMatCapVeDoanGoogle() {
        for (matCap in listOf(false,true)) {
            val b=BoNhanDangGia();val g=HenGioGia();val n=Nguon();val k=KenhGia();val mic=MicGia()
            val khoa=KhoaNhanDang();lateinit var dp:DieuPhien
            dp=DieuPhien(Doc(),n,{g.bayGio},b,g,khoa=khoa,
                taoNguonNghe={may,gui,bao->ChonDuongNghe(g,
                    thuCap={cb->cb(k,null)},
                    taoCap={kenh,mat->PhienNgheCap(kenh,mic,g,guiLuot=gui,baoTrangThai=bao,khoa=khoa,mat=mat)},
                    may=may,baoDuong={d,ly->dp.gui(SuKien.DuongDoi(d,ly))},dangCoDoan={may.dangCoDoan})})
            batDau(dp);assertEquals(DuongNghe.CAP,dp.tt.value.duongNghe);assertFalse(b.dangNghe)
            if (!matCap) {
                mic.noi();assertEquals(1,k.am.size)
                k.ban(SuKienCap.Tam("CAP_FIXTURE_TAM"));assertNull(dp.tt.value.chuDangNghe) // giới hạn đã biết
                k.ban(SuKienCap.Chot("CAP_FIXTURE_FINAL","silence"))
                assertEquals(listOf("CAP_FIXTURE_FINAL"),n.cau) // không chờ thêm 3500ms
                val am=k.am.size;mic.noi();assertEquals(am,k.am.size)
                assertEquals("listen:false",k.loai().last())
            } else {
                k.ban(SuKienCap.Dong(1006));assertEquals(DuongNghe.MAY,dp.tt.value.duongNghe)
                assertTrue(b.dangNghe)
                b.ban(SuKienNhan.Doan("GOOGLE_FIXTURE_FINAL"));b.ban(SuKienNhan.Xong(""))
                g.chay(3500);assertEquals(listOf("GOOGLE_FIXTURE_FINAL"),n.cau)
            }
            dp.gui(SuKien.DungPhien)
            assertNull(dp.tt.value.duongNghe);assertNull(dp.tt.value.lyDoDuong);assertNull(dp.tt.value.chuDangNghe)
            k.ban(SuKienCap.Chot("CAP_FIXTURE_MUON","word"));g.chay(20000)
            assertEquals(1,n.cau.size);assertFalse(b.dangNghe)
        }
    }
}
