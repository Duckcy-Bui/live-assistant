package vn.live.assistant.chup

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Test

class DoKhungTest {
    @Test fun khungGiuTiLeVaCanhDaiToiDa() {
        // Galaxy A06: 720×1600 (HD+) → cạnh dài 1280
        assertEquals(KichThuoc(576, 1280), kichThuocKhung(720, 1600))
        assertEquals(KichThuoc(1280, 576), kichThuocKhung(1600, 720))
        assertEquals(KichThuoc(720, 1280), kichThuocKhung(720, 1280))      // đã vừa: giữ nguyên
        assertEquals(KichThuoc(640, 360), kichThuocKhung(641, 361))       // làm chẵn
        assertEquals(KichThuoc(2, 1280), kichThuocKhung(1, 4000))          // tối thiểu 2
        assertThrows(IllegalArgumentException::class.java) { kichThuocKhung(0, 100) }
    }

    @Test fun rongBoDemTheoRowStride() {
        assertEquals(576, rongBoDem(576, 576 * 4, 4))
        assertEquals(592, rongBoDem(576, 592 * 4, 4))                       // đệm 16 điểm cuối hàng
        assertThrows(IllegalArgumentException::class.java) { rongBoDem(576, 100, 4) }
        assertThrows(IllegalArgumentException::class.java) { rongBoDem(576, 576 * 4 + 2, 4) }
    }

    @Test fun thongKeVaGioiHanMau() {
        val t = ThongKe(toiDa = 3)
        assertNull(t.tomTat())
        listOf(10.0, 20.0, 30.0, 40.0).forEach(t::them)                  // chỉ giữ 3 mẫu gần nhất
        val s = t.tomTat()!!
        assertEquals(3, s.n); assertEquals(20.0, s.min, 0.0); assertEquals(30.0, s.tb, 1e-9)
        assertEquals(40.0, s.p95, 0.0); assertEquals(40.0, s.max, 0.0)
        assertThrows(IllegalArgumentException::class.java) { t.them(-1.0) }
        assertThrows(IllegalArgumentException::class.java) { t.them(Double.NaN) }
    }

    @Test fun dongSoDoChiCoSo() {
        val t = ThongKe().apply { them(12.0); them(18.0) }.tomTat()
        assertEquals("khung=2 khong_doi=5 cho_khung_dau=0 khong_hien=0 kich_thuoc=576x1280 ma_hoa_ms(min/tb/p95/max)=12.0/15.0/18.0/18.0 chep_ms=- kb=-",
            dongSoDo(2, 5, KichThuoc(576, 1280), t, null, null))
        assertEquals("khung=0 khong_doi=0 cho_khung_dau=7 khong_hien=3 kich_thuoc=576x1280 ma_hoa_ms(min/tb/p95/max)=- chep_ms=- kb=-",
            dongSoDo(SoDoChup(dangChup = true, kichThuoc = KichThuoc(576, 1280), choKhungDau = 7, khongHien = 3)))
    }
}
