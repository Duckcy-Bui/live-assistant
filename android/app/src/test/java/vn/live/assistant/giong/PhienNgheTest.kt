package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Bộ nhận dạng giả: đếm batDau/dung; test tự bắn sự kiện. */
class BoNhanDangGia : BoNhanDang {
    override var nghe: ((SuKienNhan) -> Unit)? = null
    var batDau = 0
    var dung = 0
    var dangNghe = false
    override fun batDau() { check(!dangNghe) { "chạy chồng" }; batDau++; dangNghe = true }
    override fun dung() { dung++; dangNghe = false }
    fun ban(e: SuKienNhan) { if (e is SuKienNhan.Xong || e is SuKienNhan.Loi) dangNghe = false; nghe?.invoke(e) }
}

/** Hẹn giờ giả: đồng hồ chạy tay. */
class HenGioGia : HenGio {
    var bayGio = 0L
    private val ds = mutableListOf<Triple<Long, () -> Unit, IntArray>>()
    override fun hen(ms: Long, viec: () -> Unit): () -> Unit {
        val huy = intArrayOf(0)
        ds += Triple(bayGio + ms, viec, huy)
        return { huy[0] = 1 }
    }
    fun chay(ms: Long) {
        val den = bayGio + ms
        while (true) {
            val t = ds.filter { it.third[0] == 0 && it.first <= den }.minByOrNull { it.first } ?: break
            ds.remove(t); bayGio = t.first; t.second()
        }
        bayGio = den
    }
}

class PhienNgheTest {
    private val bo = BoNhanDangGia()
    private val gio = HenGioGia()
    private val luot = mutableListOf<Luot>()
    private val tt = mutableListOf<Pair<TrangThaiNghe, String?>>()
    private fun phien(cfg: CauHinhNghe = CauHinhNghe(), khoa: KhoaNhanDang = KhoaNhanDang()) =
        PhienNghe(bo, gio, cfg, { luot += it }, { t, m -> tt += t to m }, khoa)

    @Test
    fun gopNhieuDoanThanhMotLuotKhiIm5s() {
        // imGuiMs 3500 tính từ lúc có kết quả (~1,5 s sau hết tiếng) ≈ im 5 s. Nói tiếp = có CHỮ tạm mới (A3 21:16).
        val p = phien(); p.batDau()
        assertEquals(1, bo.batDau)
        bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Xong("bạn mở file readme"))
        gio.chay(300); assertEquals("nghe lại sau 300 ms, không chạy chồng", 2, bo.batDau)
        gio.chay(2000)
        bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Tam("rồi chạy"))   // nói tiếp trong cửa sổ im: huỷ hẹn
        gio.chay(4000); assertEquals(0, luot.size)
        bo.ban(SuKienNhan.Xong("rồi chạy lệnh npm install"))
        gio.chay(3499); assertEquals(0, luot.size)
        gio.chay(1); assertEquals(listOf(Luot("bạn mở file readme rồi chạy lệnh npm install", "silence", 2)), luot)
    }

    // ---- A3 21:23 (2b40693, 0 lượt): tái hiện trên A06 — chủ dự án nói 5 câu, ngừng 5–6 s, không lượt nào gửi ----

    @Test
    fun tiengOnSauCauKhongDayLuiChotMaiMai() {
        // Sau câu đầu, mỗi lần nghe lại đều có onBeginningOfSpeech (tiếng nền) rồi speech_timeout, không ra chữ.
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.Xong("bạn mở file readme"))
        repeat(10) {
            gio.chay(300); bo.ban(SuKienNhan.CoTieng)
            gio.chay(4000); bo.ban(SuKienNhan.Loi("speech_timeout"))
        }
        assertEquals("tiếng nền không được giữ lượt mãi", listOf(Luot("bạn mở file readme", "silence", 1)), luot)
    }

    @Test
    fun ngungNamGiayRuoiGiuaHaiCauLaHaiLuot() {
        // Google trả kết quả ~1,5 s sau khi hết tiếng; chủ dự án ngừng 5,5 s rồi nói câu sau (đúng như buổi A06 21:16).
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Tam("câu một")); bo.ban(SuKienNhan.Xong("câu một"))
        gio.chay(300)                                       // nghe lại
        gio.chay(3700)                                      // 5,5 s sau khi hết tiếng = 4,0 s sau kết quả: nói câu hai
        bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Tam("câu hai")); bo.ban(SuKienNhan.Xong("câu hai"))
        gio.chay(6000)
        assertEquals(listOf(Luot("câu một", "silence", 1), Luot("câu hai", "silence", 1)), luot)
    }

    @Test
    fun nhatKyChiCoSoKhongCoChu() {
        val log = mutableListOf<String>()
        val p = PhienNghe(bo, gio, CauHinhNghe(), { luot += it }, khoa = KhoaNhanDang(), nhatKy = { log += it })
        p.batDau()
        bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Tam("mở file bí mật")); bo.ban(SuKienNhan.Xong("mở file bí mật"))
        gio.chay(300); bo.ban(SuKienNhan.Loi("speech_timeout")); gio.chay(3500)
        assertEquals(1, luot.size)
        assertTrue(log.any { it.startsWith("hen_chot") } && log.any { it.startsWith("chot by=silence") })
        assertTrue("không ghi chữ", log.none { "bí mật" in it || "mở file" in it })
    }

    @Test
    fun xongRongDungKetQuaTamCuoi() {
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.Tam("bạn mở")); bo.ban(SuKienNhan.Tam("bạn mở file ready")); bo.ban(SuKienNhan.Xong(""))
        gio.chay(5300)
        assertEquals("bạn mở file ready", luot.single().text)
    }

    @Test
    fun loiChotXongHet() {
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.Xong("kiểm tra giúp mình lỗi này")); gio.chay(300)
        bo.ban(SuKienNhan.Xong("xong"))                     // đoạn chỉ có lời chốt (Google không dấu câu)
        assertEquals(Luot("kiểm tra giúp mình lỗi này", "word", 1), luot.single())
        gio.chay(10_000); assertEquals("không gửi lần hai khi hết im", 1, luot.size)
        gio.chay(300)
        bo.ban(SuKienNhan.Xong("Mở file config. Hết rồi."))  // regex máy tính: sau dấu câu
        assertEquals(Luot("Mở file config.", "word", 1), luot[1])
        gio.chay(300)
        bo.ban(SuKienNhan.Xong("mình làm xong rồi"))         // giữa câu không dấu: không chốt
        assertEquals(2, luot.size)
        gio.chay(5300); assertEquals(Luot("mình làm xong rồi", "silence", 1), luot[2])
        gio.chay(300); bo.ban(SuKienNhan.Xong("xong"))      // chỉ "xong" khi chưa có gì: bỏ
        assertEquals(3, luot.size)
    }

    @Test
    fun halfDuplexDungNgheKhiDocNgheLaiSauDuoiVong() {
        val p = phien(); p.batDau()
        p.datDangDoc(true)
        assertEquals(1, bo.dung); assertEquals(TrangThaiNghe.TAM_NGHI_KHI_DOC, p.trangThai)
        bo.ban(SuKienNhan.Xong("tiếng loa vọng"))           // sự kiện muộn sau khi dừng: bỏ
        gio.chay(10_000); assertEquals(0, luot.size); assertEquals(1, bo.batDau)
        p.datDangDoc(false)
        gio.chay(299); assertEquals(1, bo.batDau)
        gio.chay(1); assertEquals(2, bo.batDau); assertEquals(TrangThaiNghe.NGHE, p.trangThai)
        // tai nghe (halfDuplex = false): vẫn nghe khi đang đọc
        val bo2 = BoNhanDangGia(); val p2 = PhienNghe(bo2, gio, CauHinhNghe(halfDuplex = false), { }, khoa = KhoaNhanDang())
        p2.batDau(); p2.datDangDoc(true); assertEquals(0, bo2.dung); assertEquals(TrangThaiNghe.NGHE, p2.trangThai)
    }

    @Test
    fun batDauHoacTiepTucKhiDangDocThiTamNghi() {
        val p = phien()
        p.datDangDoc(true); p.batDau()
        assertEquals(TrangThaiNghe.TAM_NGHI_KHI_DOC, p.trangThai); assertEquals(0, bo.batDau)
        p.datDangDoc(false); gio.chay(300); assertEquals(1, bo.batDau)
        p.tamDung(); p.datDangDoc(true); p.tiepTuc()
        assertEquals(TrangThaiNghe.TAM_NGHI_KHI_DOC, p.trangThai)
    }

    @Test
    fun loiNghiemTrongDungHanLoiTamThoiLuiDan() {
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.Loi("no_match")); gio.chay(300); assertEquals(2, bo.batDau)
        bo.ban(SuKienNhan.Loi("busy")); gio.chay(999); assertEquals(2, bo.batDau)
        gio.chay(1); assertEquals(3, bo.batDau)
        bo.ban(SuKienNhan.Loi("server_disconnected")); gio.chay(2000); assertEquals(4, bo.batDau)
        bo.ban(SuKienNhan.Loi("language_unavailable"))
        assertEquals(TrangThaiNghe.LOI to "language_unavailable", tt.last())
        gio.chay(60_000); assertEquals(4, bo.batDau)
        val bo3 = BoNhanDangGia(); val p3 = PhienNghe(bo3, gio, CauHinhNghe(loiLienTiepToiDa = 3), { }, { t, _ -> tt += t to null }, KhoaNhanDang())
        p3.batDau()
        repeat(3) { bo3.ban(SuKienNhan.Loi("busy")); gio.chay(5000) }
        assertEquals(TrangThaiNghe.LOI, p3.trangThai)
    }

    @Test
    fun coTiengRoiKhongRaChuVanChotDoanDaCo() {
        // CoTieng (có thể là tiếng nền) không huỷ hẹn; lần nghe kết thúc không ra chữ không đẩy lùi hẹn đang chạy:
        // lượt gửi đúng imGuiMs sau kết quả của đoạn đã có (A3 21:16; trước đó: huỷ rồi hẹn lại đủ thời gian).
        val ketThuc = listOf(SuKienNhan.Xong(""), SuKienNhan.Loi("no_match"), SuKienNhan.Loi("speech_timeout"),
                             SuKienNhan.Loi("busy"))
        for (e in ketThuc) {
            val b = BoNhanDangGia(); val g = HenGioGia(); val ds = mutableListOf<Luot>()
            PhienNghe(b, g, CauHinhNghe(), { ds += it }, khoa = KhoaNhanDang()).batDau()
            b.ban(SuKienNhan.Xong("Câu hỏi đã nhận đủ"))
            g.chay(300); b.ban(SuKienNhan.CoTieng); b.ban(e)
            g.chay(3199); assertEquals("$e", 0, ds.size)
            g.chay(1); assertEquals("$e", listOf(Luot("Câu hỏi đã nhận đủ", "silence", 1)), ds)
        }
    }

    @Test
    fun khongCoDoanThiKhongHenChot() {
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Loi("no_match"))
        gio.chay(20_000); assertEquals(0, luot.size)
    }

    @Test
    fun khoaChungChanChayChongVaTraKhiDungHoacLoi() {
        val khoa = KhoaNhanDang()
        val a2 = Any()
        assertTrue(khoa.lay(a2))                                   // phép thử A2 đang chạy
        val p = phien(khoa = khoa); p.batDau()
        assertEquals("không gọi bộ nhận dạng khi khoá bận", 0, bo.batDau)
        assertEquals(TrangThaiNghe.LOI to PhienNghe.MA_KHOA_BAN, tt.last())
        khoa.tra(p)                                                // trả khoá không phải của mình: không có tác dụng
        assertEquals(a2, khoa.dangGiu)
        khoa.tra(a2)
        p.batDau(); assertEquals(1, bo.batDau); assertEquals(p, khoa.dangGiu)
        assertTrue("A2 không lấy được khi phiên giữ", !khoa.lay(a2))
        p.datDangDoc(true); assertEquals("tạm nghỉ khi đọc vẫn giữ khoá", p, khoa.dangGiu)
        p.datDangDoc(false); p.tamDung(); assertEquals("tạm dừng vẫn giữ khoá", p, khoa.dangGiu)
        p.tiepTuc(); p.dung(); assertEquals("dừng thì trả", null, khoa.dangGiu)
        p.batDau(); bo.ban(SuKienNhan.Loi("language_unavailable"))
        assertEquals("lỗi dừng hẳn thì trả", null, khoa.dangGiu)
        // hai bản PhienNghe dùng chung khoá: bản thứ hai không chạy chồng, không trả nhầm khoá của bản đầu
        val b2 = BoNhanDangGia()
        p.batDau()
        val p2 = PhienNghe(b2, gio, CauHinhNghe(), {}, khoa = khoa)
        p2.batDau(); assertEquals(0, b2.batDau); assertEquals(TrangThaiNghe.LOI, p2.trangThai)
        p2.dung(); assertEquals(p, khoa.dangGiu)
    }

    @Test
    fun tamDungTiepTucSauKhoaBanKhongVuotKhoa() {
        // QA review 99dd68d: p2 bận khoá → LOI; tamDung() rồi tiepTuc() không được gọi bộ nhận dạng khi p1 còn giữ khoá
        val khoa = KhoaNhanDang()
        val b1 = BoNhanDangGia(); val b2 = BoNhanDangGia()
        val p1 = PhienNghe(b1, gio, CauHinhNghe(), {}, khoa = khoa); p1.batDau()
        val p2 = PhienNghe(b2, gio, CauHinhNghe(), {}, khoa = khoa); p2.batDau()
        assertEquals(TrangThaiNghe.LOI, p2.trangThai)
        p2.tamDung(); p2.tiepTuc(); gio.chay(10_000)
        assertEquals(0, b2.batDau); assertEquals(TrangThaiNghe.LOI, p2.trangThai); assertEquals(p1, khoa.dangGiu)
        // từ DUNG cũng không: tamDung chỉ có nghĩa khi đang nghe
        val b3 = BoNhanDangGia(); val p3 = PhienNghe(b3, gio, CauHinhNghe(), {}, khoa = khoa)
        p3.tamDung(); p3.tiepTuc()
        assertEquals(0, b3.batDau); assertEquals(TrangThaiNghe.DUNG, p3.trangThai)
        // p1 tạm dừng rồi tiếp tục bình thường; p1 dừng thì p2 thử lại bằng batDau được
        p1.tamDung(); p1.tiepTuc(); assertEquals(2, b1.batDau)
        p1.dung(); p2.batDau(); assertEquals(1, b2.batDau); assertEquals(p2, khoa.dangGiu)
    }

    @Test
    fun phanDoanGopDoanTheoL17VaKhongLapChu() {
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.CoTieng); bo.ban(SuKienNhan.Tam("bạn mở file"))
        bo.ban(SuKienNhan.Doan("bạn mở file readme"))
        assertEquals("phiên vẫn chạy, không khởi động lại", 1, bo.batDau)
        gio.chay(2000)
        bo.ban(SuKienNhan.Tam("rồi chạy"))                 // nói tiếp trong cửa sổ im: huỷ hẹn
        bo.ban(SuKienNhan.Doan("rồi chạy npm install"))
        gio.chay(3499); assertEquals(0, luot.size)                    // imGuiMs 3500 (A3 21:16)
        gio.chay(1)
        assertEquals(listOf(Luot("bạn mở file readme rồi chạy npm install", "silence", 2)), luot)
        // hết phiên sau đoạn: chữ tạm đã thuộc đoạn trước, không thêm lần nữa; nghe lại sau 300 ms
        bo.ban(SuKienNhan.Doan("câu mới"))
        bo.ban(SuKienNhan.Xong(""))
        gio.chay(300); assertEquals(2, bo.batDau)
        gio.chay(5000)
        assertEquals(Luot("câu mới", "silence", 1), luot.last())
    }

    @Test
    fun phanDoanLoiChotGuiNgay() {
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.Doan("kiểm tra file config"))
        bo.ban(SuKienNhan.Doan("xong"))
        assertEquals(listOf(Luot("kiểm tra file config", "word", 1)), luot)
        bo.ban(SuKienNhan.Doan("tiếp nhé. Hết."))
        assertEquals(Luot("tiếp nhé.", "word", 1), luot.last())
    }

    @Test
    fun doiSuKienPhanDoan() {
        val ds = mutableListOf<SuKienNhan>()
        val d = DoiSuKienPhanDoan { ds += it }
        d.batDauPhien(); d.loi("client")                      // chưa có đoạn: lỗi thật
        d.batDauPhien(); d.doan("  "); d.doan(null); d.doan(" một câu "); d.loi("client")   // có đoạn: hết phiên
        d.batDauPhien(); d.doan("hai"); d.loi("busy")         // lỗi khác vẫn là lỗi
        d.batDauPhien(); d.hetPhien()
        assertEquals(listOf(SuKienNhan.Loi("client"), SuKienNhan.Doan("một câu"), SuKienNhan.Xong(""),
                            SuKienNhan.Doan("hai"), SuKienNhan.Loi("busy"), SuKienNhan.Xong("")), ds)
    }

    @Test
    fun loiDungHanKhongTuNgheLaiKhiDocXong() {
        // QA review d427cfc: sau LOI, trợ lý đọc rồi thôi đọc không được bật lại micro khi chưa có thao tác thử lại
        for (ma in listOf("language_unavailable", "insufficient_permissions")) {
            val b = BoNhanDangGia(); val g = HenGioGia(); val ds = mutableListOf<TrangThaiNghe>()
            val p = PhienNghe(b, g, CauHinhNghe(), {}, { t, _ -> ds += t }, KhoaNhanDang())
            p.batDau(); b.ban(SuKienNhan.Loi(ma))
            assertEquals(TrangThaiNghe.LOI, p.trangThai)
            p.datDangDoc(true); p.datDangDoc(false); g.chay(10_000)
            assertEquals(ma, TrangThaiNghe.LOI, p.trangThai)
            assertEquals(ma, 1, b.batDau)
            assertEquals(ma, TrangThaiNghe.LOI, ds.last())
            p.batDau(); assertEquals("thử lại bằng batDau vẫn được", 2, b.batDau)
        }
    }

    @Test
    fun tamDungBoDoanDangDoVaDungHan() {
        val p = phien(); p.batDau()
        bo.ban(SuKienNhan.Xong("câu dở")); p.tamDung()
        gio.chay(10_000); assertTrue(luot.isEmpty()); assertEquals(TrangThaiNghe.TAM_DUNG, p.trangThai)
        p.tiepTuc(); assertEquals(TrangThaiNghe.NGHE, p.trangThai)
        p.dung(); assertEquals(TrangThaiNghe.DUNG, p.trangThai)
    }
}
