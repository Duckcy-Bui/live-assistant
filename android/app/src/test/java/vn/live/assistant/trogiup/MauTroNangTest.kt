package vn.live.assistant.trogiup

import org.junit.Assert.*
import org.junit.Test

class MauTroNangTest {
    @Test fun thamChieuDenTrangVaDoiXung() {
        assertEquals(21.0,MauTroNang.tuongPhan(0xFF000000,0xFFFFFFFF),0.000001)
        assertEquals(1.0,MauTroNang.tuongPhan(MauTroNang.NEN,MauTroNang.NEN),0.000001)
        assertEquals(MauTroNang.tuongPhan(MauTroNang.CHU,MauTroNang.NEN),MauTroNang.tuongPhan(MauTroNang.NEN,MauTroNang.CHU),0.000001)
    }
    @Test fun cacCapChuDangDungDat45KhongDuaVaoCoChuLon() {
        for ((fg,bg) in listOf(MauTroNang.CHU_NUT to MauTroNang.NGHE,
            MauTroNang.CHU to MauTroNang.NEN,MauTroNang.PHU to MauTroNang.NEN,
            MauTroNang.PHU to MauTroNang.KHOI,MauTroNang.NHAN to MauTroNang.O,
            MauTroNang.NOI_CHU to MauTroNang.NOI_NEN,MauTroNang.CHEN_CHU to MauTroNang.NOI_NEN))
            assertTrue("active text contrast",MauTroNang.tuongPhan(fg,bg)>=4.5)
        assertTrue(MauTroNang.tuongPhan(MauTroNang.CHU,MauTroNang.NGHE)<4.5) // cặp trước sửa chỉ3,24.
    }
    @Test fun vienNutDat3TrenNenVaKhoi() {
        for(bg in listOf(MauTroNang.NEN,MauTroNang.KHOI)) assertTrue(MauTroNang.tuongPhan(MauTroNang.VIEN_NUT,bg)>=3)
        assertTrue(MauTroNang.tuongPhan(0xFF2A2F35,MauTroNang.KHOI)<3)
    }
    @Test(expected=IllegalArgumentException::class) fun khongGiaSoChoMauTrongSuot() {
        MauTroNang.tuongPhan(0x80101214,MauTroNang.NEN)
    }
}
