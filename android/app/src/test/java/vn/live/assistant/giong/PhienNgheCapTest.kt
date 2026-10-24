package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class KenhGia : KenhCap {
    override var nghe: ((SuKienCap) -> Unit)? = null
    val gui = mutableListOf<Map<String, Any?>>()
    val am = mutableListOf<ByteArray>()
    var dong = 0
    override fun gui(m: Map<String, Any?>) { gui += m }
    override fun guiAm(pcm: ByteArray) { am += pcm }
    override fun dong() { dong++ }
    fun ban(e: SuKienCap) = nghe?.invoke(e)
    fun loai() = gui.map { it["type"].toString() + (it["on"]?.let { o -> ":$o" } ?: "") }
}

class MicGia(var moDuoc: Boolean = true) : MicCap {
    var nhan: ((ByteArray) -> Unit)? = null
    var dung = 0
    override fun batDau(nhan: (ByteArray) -> Unit): Boolean { if (moDuoc) this.nhan = nhan; return moDuoc }
    override fun dung() { dung++; nhan = null }
    fun noi() = nhan?.invoke(ByteArray(1280))
}

class PhienNgheCapTest {
    private val kenh = KenhGia(); private val mic = MicGia(); private val gio = HenGioGia(); private val khoa = KhoaNhanDang()
    private val luot = mutableListOf<Luot>(); private val tt = mutableListOf<Pair<TrangThaiNghe, String?>>()
    private var mat = 0
    private fun phien(cfg: CauHinhNghe = CauHinhNghe()) =
        PhienNgheCap(kenh, mic, gio, cfg, { luot += it }, { t, m -> tt += t to m }, khoa, { mat++ })

    @Test fun nghePhatAmNhanLuot() {
        val p = phien(); p.batDau()
        assertEquals(TrangThaiNghe.NGHE, p.trangThai); assertEquals(p, khoa.dangGiu)
        assertEquals(listOf("listen:true"), kenh.loai())
        mic.noi(); mic.noi()
        assertEquals(2, kenh.am.size)
        kenh.ban(SuKienCap.Tam("mở file")); kenh.ban(SuKienCap.Cho(4550))
        kenh.ban(SuKienCap.Chot(" Mở file README. ", "silence"))
        kenh.ban(SuKienCap.Chot("  ", "silence"))                      // rỗng: bỏ
        assertEquals(listOf(Luot("Mở file README.", "silence", 1)), luot)
        kenh.ban(SuKienCap.Chot("Gửi ngay.", "word"))
        assertEquals(Luot("Gửi ngay.", "word", 1), luot.last())
    }

    /** Lead 22:14: chữ đang nghe qua cáp = preview CẢ lượt (thay thế); xoá khi chốt / bỏ / ngừng gửi / dừng / mất kênh. */
    @Test fun chuDangNgheTuPreviewCuaPc() {
        val chu = mutableListOf<String?>()
        val p = PhienNgheCap(kenh, mic, gio, CauHinhNghe(), { luot += it }, { t, m -> tt += t to m }, khoa, { mat++ },
            chuDangNghe = { chu += it })
        kenh.ban(SuKienCap.Tam("chưa nghe")); assertEquals("chưa bắt đầu: không hiện", 0, chu.size)
        p.batDau()
        kenh.ban(SuKienCap.CoTieng(1)); kenh.ban(SuKienCap.Tam("  ")); assertEquals(0, chu.size)
        kenh.ban(SuKienCap.Tam("mở file")); kenh.ban(SuKienCap.Cho(4550)); kenh.ban(SuKienCap.Tam("mở file README"))
        assertEquals(listOf<String?>("mở file", "mở file README"), chu)
        kenh.ban(SuKienCap.Chot("Mở file README.", "silence"))
        assertEquals(listOf<String?>("mở file", "mở file README", null), chu)
        assertEquals(1, luot.size)
        kenh.ban(SuKienCap.BoQua("ngan")); assertEquals("không có chữ thì không báo null lặp", 3, chu.size)
        kenh.ban(SuKienCap.Tam("a")); kenh.ban(SuKienCap.BoQua("ngan")); assertEquals(listOf("a", null), chu.takeLast(2))
        kenh.ban(SuKienCap.Tam("b")); p.datDangDoc(true); assertEquals(listOf("b", null), chu.takeLast(2))
        kenh.ban(SuKienCap.Tam("khi đọc")); assertEquals("ngừng gửi âm: không hiện", null, chu.last())
        p.datDangDoc(false); gio.chay(300)
        kenh.ban(SuKienCap.Tam("c")); p.tamDung(); assertEquals(listOf("c", null), chu.takeLast(2))
        p.tiepTuc(); kenh.ban(SuKienCap.Tam("d")); kenh.ban(SuKienCap.Dong(1006)); assertEquals(listOf("d", null), chu.takeLast(2))
        val n = chu.size; p.dung(); assertEquals(n, chu.size)
        val k2 = KenhGia()
        val p2 = PhienNgheCap(k2, MicGia(), gio, CauHinhNghe(), { }, { _, _ -> }, KhoaNhanDang(), { }, chuDangNghe = { chu += it })
        p2.batDau(); k2.ban(SuKienCap.Tam("e")); p2.dung(); assertEquals(listOf("e", null), chu.takeLast(2))
    }

    @Test fun halfDuplexNgungGuiKhiDocVaPingGiuKetNoi() {
        val p = phien(); p.batDau()
        p.datDangDoc(true)
        assertEquals(TrangThaiNghe.TAM_NGHI_KHI_DOC, p.trangThai)
        assertEquals(listOf("listen:true", "listen:false"), kenh.loai())
        mic.noi(); assertEquals("không gửi âm khi trợ lý đọc", 0, kenh.am.size)
        gio.chay(10_000); assertEquals("ping khi không gửi âm", "ping", kenh.loai().last())
        p.datDangDoc(false)
        assertEquals(TrangThaiNghe.NGHE, p.trangThai)
        mic.noi(); assertEquals("chưa hết đuôi vọng", 0, kenh.am.size)
        gio.chay(300)
        assertEquals("listen:true", kenh.loai().last())
        mic.noi(); assertEquals(1, kenh.am.size)
        val truoc = kenh.gui.size
        gio.chay(10_000); assertEquals("đang gửi âm thì không ping", truoc, kenh.gui.size)
    }

    @Test fun batDauKhiDangDocThiTamNghiNgay() {
        val p = phien(); p.datDangDoc(true); p.batDau()
        assertEquals(TrangThaiNghe.TAM_NGHI_KHI_DOC, p.trangThai)
        mic.noi(); assertEquals(0, kenh.am.size)
    }

    @Test fun matCapLaLoiVaTraKhoa() {
        val p = phien(); p.batDau()
        kenh.ban(SuKienCap.Dong(1006))
        assertEquals(TrangThaiNghe.LOI to "cap_mat", tt.last())
        assertEquals(1, mat); assertEquals(1, mic.dung); assertNull(khoa.dangGiu)
        kenh.ban(SuKienCap.Chot("muộn", "silence")); assertEquals(0, luot.size)
        p.batDau(); assertEquals("kênh đã đóng: không mở lại", TrangThaiNghe.LOI, p.trangThai)
    }

    @Test fun dungGuiByeDongKenhTraKhoa() {
        val p = phien(); p.batDau()
        p.dung()
        assertEquals("bye", kenh.loai().last()); assertEquals(1, kenh.dong); assertEquals(1, mic.dung)
        assertEquals(TrangThaiNghe.DUNG, p.trangThai); assertNull(khoa.dangGiu); assertEquals(0, mat)
        kenh.ban(SuKienCap.Dong(1000)); assertEquals("tự dừng không phải mất cáp", 0, mat)
        gio.chay(30_000); assertEquals("hết ping sau khi dừng", "bye", kenh.loai().last())
    }

    @Test fun khoaBanVaMicLoi() {
        val khac = Any(); khoa.lay(khac)
        val p = phien(); p.batDau()
        assertEquals(TrangThaiNghe.LOI to PhienNghe.MA_KHOA_BAN, tt.last()); assertNull(mic.nhan)
        khoa.tra(khac)
        mic.moDuoc = false
        p.batDau()
        assertEquals(TrangThaiNghe.LOI to "mic_loi", tt.last()); assertNull(khoa.dangGiu)
        assertTrue(kenh.gui.isEmpty())
    }

    @Test fun tamDungVaTiepTuc() {
        val p = phien(); p.batDau()
        p.tamDung()
        assertEquals(TrangThaiNghe.TAM_DUNG, p.trangThai); assertEquals("listen:false", kenh.loai().last())
        mic.noi(); assertEquals(0, kenh.am.size)
        p.tiepTuc()
        assertEquals(TrangThaiNghe.NGHE, p.trangThai); assertEquals("listen:true", kenh.loai().last())
        mic.noi(); assertEquals(1, kenh.am.size)
    }
}

class NguonGia(var tt: TrangThaiNghe = TrangThaiNghe.DUNG) : NguonNghe {
    val goi = mutableListOf<String>()
    override val trangThai get() = tt
    override fun batDau() { goi += "batDau"; tt = TrangThaiNghe.NGHE }
    override fun dung() { goi += "dung"; tt = TrangThaiNghe.DUNG }
    override fun tamDung() { goi += "tamDung" }
    override fun tiepTuc() { goi += "tiepTuc" }
    override fun datDangDoc(doc: Boolean) { goi += "doc:$doc" }
}

class ChonDuongNgheTest {
    private val gio = HenGioGia()
    private val cho = mutableListOf<(KenhCap?, String?) -> Unit>()       // lần thử cáp đang chờ kết quả
    private val may = NguonGia()
    private val cap = mutableListOf<Pair<KenhCap, NguonGia>>()
    private val mat = mutableListOf<() -> Unit>()
    private val duong = mutableListOf<Pair<DuongNghe, String?>>()
    private var coDoan = false
    private val c = ChonDuongNghe(gio, { cho += it }, { k, m -> NguonGia().also { cap += k to it; mat += m } }, may,
        { d, l -> duong += d to l }, { coDoan })

    private fun traLoi(k: KenhCap?, lyDo: String? = null) = cho.removeAt(0)(k, lyDo)

    @Test fun coCapThiDungCap() {
        c.batDau(); c.batDau()
        assertEquals("không thử chồng", 1, cho.size)
        val k = KenhGia(); traLoi(k)
        assertEquals(listOf(DuongNghe.CAP to null), duong)
        assertEquals(listOf("doc:false", "batDau"), cap.single().second.goi)
        assertEquals(TrangThaiNghe.NGHE, c.trangThai)
        assertTrue(may.goi.isEmpty())
    }

    @Test fun khongCapThiMayRoiThuLaiVaDoiSangCap() {
        c.batDau(); traLoi(null, "tu_choi")
        assertEquals(listOf(DuongNghe.MAY to "tu_choi"), duong); assertEquals(listOf("doc:false", "batDau"), may.goi)
        gio.chay(10_000); traLoi(null, "tu_choi")                         // vẫn không có
        gio.chay(10_000)
        coDoan = true; val k1 = KenhGia(); traLoi(k1)                      // còn đoạn chưa gửi: chưa đổi
        assertEquals(1, k1.dong); assertTrue(cap.isEmpty())
        coDoan = false
        gio.chay(10_000); val k2 = KenhGia(); traLoi(k2)
        assertEquals(DuongNghe.CAP to null, duong.last()); assertEquals("dung", may.goi.last())
        assertEquals(k2, cap.single().first)
        gio.chay(60_000); assertTrue("đang ở cáp: không thử nữa", cho.isEmpty())
    }

    @Test fun matCapVeMayGiuDangDocVaTamDung() {
        c.batDau(); traLoi(KenhGia())
        c.datDangDoc(true); c.tamDung()
        mat.single()()
        assertEquals(DuongNghe.MAY to "mat_cap", duong.last())
        assertEquals(listOf("doc:true", "batDau", "tamDung"), may.goi)
        gio.chay(10_000); assertEquals("thử lại cáp sau 10 s", 1, cho.size)
    }

    @Test fun dungKhiDangThuThiDongKenhDen() {
        c.batDau(); c.dung()
        val k = KenhGia(); traLoi(k)
        assertEquals(1, k.dong); assertTrue(duong.isEmpty()); assertEquals(TrangThaiNghe.DUNG, c.trangThai)
        c.batDau(); traLoi(null, "khong_co_token")
        c.dung()
        assertEquals("dung", may.goi.last())
        gio.chay(30_000); assertTrue("dừng rồi thì không thử lại", cho.isEmpty())
    }
}
