package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class BaiDocCapTest {
    private val kenh = KenhGia(); private val mic = MicGia(); private val gio = HenGioGia()
    private val cau = listOf(CauThu("W01", "code", "Câu một."), CauThu("W02", "chung", "Câu hai."), CauThu("W03", "code", "Câu ba."))
    private val hien = mutableListOf<CauThu?>()
    private var kq: List<KetQuaCauThu>? = null
    private fun bai() = BaiDocCap(kenh, mic, gio, { gio.bayGio }, cau, hien = { c, _ -> hien += c }) { kq = it }

    @Test fun docTsv() {
        val ds = CauThu.docTsv("id\tprofile\treference\nW01\tcode\tMở terminal.\n\nW02\tchung\tXin chào.\n")
        assertEquals(listOf(CauThu("W01", "code", "Mở terminal."), CauThu("W02", "chung", "Xin chào.")), ds)
    }

    @Test fun baCauTheoThuTuHoSoVaMoc() {
        val b = bai(); b.batDau()
        assertEquals(listOf("listen:false", "profile"), kenh.loai()); assertEquals("code", kenh.gui[1]["profile"])
        mic.noi(); assertEquals("chưa mở nghe trong 1,5 s đầu", 0, kenh.am.size)
        gio.chay(1500); assertEquals("listen:true", kenh.loai().last())
        mic.noi(); assertEquals(1, kenh.am.size)
        gio.chay(500); kenh.ban(SuKienCap.CoTieng(1))
        gio.chay(3000); kenh.ban(SuKienCap.Cho(4550))
        gio.chay(5000); kenh.ban(SuKienCap.Chot("Câu một.", "silence"))
        mic.noi(); assertEquals("chốt xong thì ngừng gửi âm", 1, kenh.am.size)
        gio.chay(1000)                                                   // câu 2: hồ sơ chung, bấm Gửi ngay
        assertEquals(cau[1], hien.last()); assertEquals("chung", kenh.gui.last { it["type"] == "profile" }["profile"])
        gio.chay(1500); gio.chay(2000); b.guiNgay(); b.guiNgay()
        assertEquals(1, kenh.gui.count { it["type"] == "commit" })
        gio.chay(10); kenh.ban(SuKienCap.Chot("Câu hai.", "key"))
        gio.chay(1000); gio.chay(1500)                                    // câu 3: không ai đọc → hết hạn 30 s
        gio.chay(30_000); gio.chay(1000)
        val k = kq!!
        assertEquals(listOf("final", "final", "het_han"), k.map { it.loai })
        assertEquals(KetQuaCauThu("W01", "code", "Câu một.", "silence", "final", 2000, 5000, 10000, null), k[0])
        assertEquals(KetQuaCauThu("W02", "chung", "Câu hai.", "key", "final", null, null, 3510, 3500), k[1])
        assertNull(hien.last()); assertEquals("bye", kenh.loai().last()); assertEquals(1, kenh.dong); assertEquals(1, mic.dung)
    }

    @Test fun matCapGiuaChungVaMicLoi() {
        val b = bai(); b.batDau(); gio.chay(1500)
        kenh.ban(SuKienCap.Dong(1006))
        assertEquals(listOf(KetQuaCauThu("W01", "code", "", null, "mat_cap", null, null, null, null)), kq)
        assertEquals("không gửi bye khi kênh đã mất", 0, kenh.gui.count { it["type"] == "bye" })
        val m2 = MicGia(moDuoc = false); var k2: List<KetQuaCauThu>? = null
        BaiDocCap(KenhGia(), m2, gio, { gio.bayGio }, cau, hien = { _, _ -> }) { k2 = it }.batDau()
        assertEquals(emptyList<KetQuaCauThu>(), k2)
    }
}
