package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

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

    /** Lead 11:44: bài thử cáp chỉ qua A2 nút 5 = STT-only, 0đ, không cần GO. Kiểm trong mã: BaiDocCap, kênh cáp và
     *  A2Activity không dùng client brain/shop hay HTTP; kiểm hành vi: BaiDocCap chỉ gửi listen/profile/commit/bye. */
    @Test fun duongNut5KhongChamBrainHayShop() {
        val goc = File("src/main/java/vn/live/assistant")             // thư mục làm việc của unit test = android/app
        val tep = listOf("giong/BaiDocCap.kt", "giong/CapAndroid.kt", "giong/KetNoiWs.kt", "giong/PhienNgheCap.kt",
                         "a2/A2Activity.kt").map { File(goc, it) }
        assertTrue(tep.all { it.isFile })
        val cam = listOf("vn.live.assistant.brain", "vn.live.assistant.phien", "ShopMessagesClient", "NguonShop",
                         "MessagesCall", "HttpURLConnection", "java.net.URL", "URL(", "https://")
        for (f in tep) {
            val s = f.readText()
            for (t in cam) assertFalse("${f.name} chứa $t", t in s)
        }
        val a2 = File(goc, "a2/A2Activity.kt").readText()          // QA bbfc8dd: câu mẫu/kết quả ở bộ nhớ trong
        assertTrue(a2.contains("File(thuMucRieng(\"in\"), \"wer-30.tsv\")") && a2.contains("File(thuMucRieng(\"out\"), \"cap-30-"))
        assertTrue(a2.contains("File(filesDir, \"a2/\$ten\")"))
        val b = bai(); b.batDau(); gio.chay(1500); b.guiNgay()
        kenh.ban(SuKienCap.Chot("Câu một.", "key")); gio.chay(1000); b.dung()
        assertEquals(setOf("listen", "profile", "commit", "bye"), kenh.gui.map { it["type"] }.toSet())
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

    @Test fun tuChoiGiuDungMaSttVaMocKhongGiuChu() {
        for (ma in listOf("empty", "too_short", "no_speech", "low_confidence", "hallucination", "stt_error")) {
            val k = KenhGia(); val m = MicGia(); val g = HenGioGia()
            var ket: List<KetQuaCauThu>? = null
            BaiDocCap(k, m, g, { g.bayGio }, cau.take(1), hien = { _, _ -> }) { ket = it }.batDau()
            g.chay(1500)
            k.ban(SuKienCap.Tam("OWNER_TEXT_FIXTURE_DO_NOT_PRINT"))
            g.chay(250)
            k.ban(SuKienCap.tuJson("""{"type":"rejected","reason":"$ma"}""")!!)
            g.chay(1000)
            assertEquals(KetQuaCauThu("W01", "code", "", null, "rejected", null, null, 1750, null, ma), ket!!.single())
            assertFalse(ket.toString().contains("OWNER_TEXT_FIXTURE_DO_NOT_PRINT"))
        }
    }

    @Test fun tuChoiLyDoLaHoacThieuChiGhiUnknown() {
        for (ma in listOf(null, "", "OWNER_TEXT_FIXTURE_DO_NOT_PRINT", "hallucination\nOWNER_TEXT_FIXTURE_DO_NOT_PRINT", "123")) {
            val k = KenhGia(); val m = MicGia(); val g = HenGioGia()
            var ket: List<KetQuaCauThu>? = null
            BaiDocCap(k, m, g, { g.bayGio }, cau.take(1), hien = { _, _ -> }) { ket = it }.batDau()
            g.chay(1500); k.ban(SuKienCap.BoQua(ma)); g.chay(1000)
            assertEquals("unknown", ket!!.single().lyDo)
            assertEquals("", ket!!.single().text)
            assertFalse(ket.toString().contains("OWNER_TEXT_FIXTURE_DO_NOT_PRINT"))
        }
    }

    @Test fun lyDoKhongLanSangCauSauVaKhongNhanLaiKhiDaChot() {
        val b = bai(); b.batDau(); gio.chay(1500)
        kenh.ban(SuKienCap.BoQua("no_speech"))
        kenh.ban(SuKienCap.BoQua("hallucination"))        // cùng câu đã chốt: không ghi thêm/đè lý do
        gio.chay(1000); gio.chay(1500)
        kenh.ban(SuKienCap.Chot("Câu hai.", "silence"))
        gio.chay(1000); gio.chay(1500); gio.chay(30_000); gio.chay(1000)
        assertEquals(listOf("rejected", "final", "het_han"), kq!!.map { it.loai })
        assertEquals(listOf("no_speech", null, null), kq!!.map { it.lyDo })
    }
}
