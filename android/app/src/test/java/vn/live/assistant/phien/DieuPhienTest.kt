package vn.live.assistant.phien

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import vn.live.assistant.giong.BoNhanDangGia
import vn.live.assistant.giong.GiaoChuTraLoi
import vn.live.assistant.giong.HenGioGia
import vn.live.assistant.giong.HoTro
import vn.live.assistant.giong.KhoaNhanDang
import vn.live.assistant.giong.MayDoc
import vn.live.assistant.giong.SuKienDoc
import vn.live.assistant.giong.SuKienNhan
import vn.live.assistant.giong.TrangThaiGoi
import vn.live.assistant.giong.TrangThaiNghe

/** Máy đọc giả: ghi đoạn được giao; test tự phát CoAm/Xong/Loi. */
private class MayGia : MayDoc {
    override var nghe: ((SuKienDoc) -> Unit)? = null
    val daGiao = mutableListOf<Pair<String, String>>()
    var soLanDung = 0
    override fun doc(id: String, doan: String) { daGiao += id to doan }
    override fun dung() { soLanDung++ }
    fun phat(e: SuKienDoc) = nghe?.invoke(e)
    fun docHet() = daGiao.toList().forEach { (id, _) -> phat(SuKienDoc.CoAm(id)); phat(SuKienDoc.Xong(id)) }
}

/** Nguồn giả: ghi lời gọi; test tự giao chữ/kết thúc/lỗi qua [giao] (như đã post về luồng chính). */
private class NguonGia : NguonTraLoi {
    var giao: GiaoChuTraLoi? = null
    val hoi = mutableListOf<Pair<Int, String>>()
    val huy = mutableListOf<String>()
    var batDau = 0
    var ketThuc: (() -> Unit)? = null
    override fun hoi(luot: Int, cau: String, giao: GiaoChuTraLoi) { hoi += luot to cau; this.giao = giao }
    override fun huy(lyDo: String) { huy += lyDo }
    override fun batDauPhien() { batDau++ }
    override fun ketThucPhien(xong: () -> Unit) { ketThuc = xong }
}

class DieuPhienTest {
    private val may = MayGia()
    private val bo = BoNhanDangGia()
    private val gio = HenGioGia()
    private var dungChiaSe = 0
    private val nhatKy = mutableListOf<String>()
    private val daCai = HoTro(coTrenMay = true, daCai = listOf("vi-VN"))
    private val dp = DieuPhien(may, TraLoiMau(gio, "Câu một. Câu hai dài hơn một chút.", manh = 5), { gio.bayGio },
        bo, gio, { dungChiaSe++ }, nhatKy = { nhatKy += it }, khoa = KhoaNhanDang())
    private val tt get() = dp.tt.value

    /** Phiên chạy, có giọng đọc; tuỳ chọn có micro + gói đã cài. */
    private fun batDau(nghe: Boolean = false) {
        dp.gui(SuKien.GiongDoc(true))
        if (nghe) { dp.gui(SuKien.QuyenMic(true)); dp.hoTro(daCai) }
        dp.gui(SuKien.BatDau)
    }

    @Test fun noiCallbackDocXongVeDungNguonVaKhongDuaChuChuaDocVaoHistory() {
        val n = NguonGia()
        val d = DieuPhien(may, n, { gio.bayGio }, bo, gio, khoa = KhoaNhanDang())
        d.gui(SuKien.GiongDoc(true)); d.gui(SuKien.BatDau); d.gui(SuKien.CauHoi("hỏi"))
        val ket = mutableListOf<vn.live.assistant.giong.KetQuaDoc>()
        n.giao!!.khiDocXong { ket += it }
        n.giao!!.onText("Câu một. Câu hai. "); n.giao!!.onEnd()
        assertTrue(ket.isEmpty()) // LLM xong không phải đọc xong
        may.phat(SuKienDoc.Xong("1-0")); may.phat(SuKienDoc.CoAm("1-1"))
        d.gui(SuKien.HuyTraLoi)
        assertEquals("Câu một.", ket.single().chuDaDoc)
        may.phat(SuKienDoc.Xong("1-1")); n.giao!!.onEnd()
        assertEquals(1, ket.size)
        assertTrue(n.huy.contains("huy"))
    }

    @Test fun motLuotMauDocHetRoiVeCho() {
        batDau(); dp.gui(SuKien.CauHoi("hỏi"))
        assertEquals(Luot.CHUAN_BI, tt.luot)
        gio.chay(10_000)
        assertTrue(may.daGiao.isNotEmpty())
        assertTrue(may.daGiao.all { it.first.startsWith("1-") })
        may.phat(SuKienDoc.CoAm(may.daGiao[0].first))
        assertEquals(Luot.NOI, tt.luot)
        may.docHet()
        assertEquals(Luot.CHO, tt.luot)
        assertEquals("Câu một. Câu hai dài hơn một chút.", tt.traLoiCuoi)
        assertTrue(dp.ketQuaCuoi!!.hoanThanh)
    }

    /** A4 (lead 12:44): mỗi lượt đúng một dòng "moc" với mốc đơn điệu tuyệt đối; callback âm tách khỏi tiếng loa. */
    @Test fun mocLuotDuMocVaMotDongMoiLuot() {
        val nk = mutableListOf<String>()
        val d = DieuPhien(may, TraLoiMau(gio, "Câu một. Câu hai dài hơn một chút.", manh = 5), { gio.bayGio },
            bo, gio, nhatKy = { nk += it }, khoa = KhoaNhanDang(), dongHoTuong = { 1_792_000_000_000L })
        d.gui(SuKien.GiongDoc(true)); d.gui(SuKien.BatDau)
        gio.chay(100); bo.ban(SuKienNhan.Tam("xin chào"))           // chữ nhận dạng cuối trước khi chốt
        gio.chay(400); d.gui(SuKien.CauHoi("hỏi"))                    // chốt lượt ở 500
        gio.chay(10_000)                                              // TraLoiMau: chữ đầu ở 560
        val doanDau = may.daGiao.first().first
        may.phat(SuKienDoc.CoAm(doanDau))                             // callback âm ở 10500
        gio.chay(200); may.docHet()                                   // xong ở 10700
        val m = nk.filter { it.startsWith("moc ") }
        assertEquals(1, m.size)
        assertTrue(m[0], m[0].startsWith("moc luot=1 mau=0 ly_do=xong chot_ms=500 tuong_chot_ms=1792000000000 " +
            "chu_nhan_cuoi_ms=100 chu_dau_ms=560 doan_dau_ms="))
        assertTrue(m[0], m[0].endsWith(" am_dau_cb_ms=10500 ket_ms=10700"))
        val dd = Regex("doan_dau_ms=(\\d+)").find(m[0])!!.groupValues[1].toLong()
        assertTrue(dd in 560..10_500)

        // Lượt 2 bị Hủy trước khi có chữ: lý do của điều khiển, mốc chưa có là "-"; chữ nhận dạng cũ không mang sang
        gio.chay(100); d.gui(SuKien.CauHoi("hỏi lại")); gio.chay(10); d.gui(SuKien.HuyTraLoi)
        val m2 = nk.filter { it.startsWith("moc luot=2") }
        assertEquals(listOf("moc luot=2 mau=0 ly_do=huy chot_ms=10800 tuong_chot_ms=1792000000000 chu_nhan_cuoi_ms=- " +
            "chu_dau_ms=- doan_dau_ms=- am_dau_cb_ms=- ket_ms=10810"), m2)
        // Lượt 3: câu mới trong lúc chuẩn bị bị bỏ (P08, không thành lượt, không thêm dòng moc); Dừng phiên kết thúc lượt 3
        d.gui(SuKien.CauHoi("ba")); gio.chay(70); d.gui(SuKien.CauHoi("bốn")); d.gui(SuKien.DungPhien)
        val m3 = nk.filter { it.startsWith("moc ") }.drop(2)
        assertEquals(1, m3.size)
        assertTrue(m3[0], m3[0].startsWith("moc luot=3 mau=0 ly_do=dung_phien chot_ms=10810 ") &&
            m3[0].contains(" chu_dau_ms=10870 ") && m3[0].endsWith(" ket_ms=10880"))
    }

    /** Lượt chốt bằng lời chốt "xong" trong chính sự kiện Xong: chu_nhan_cuoi_ms là mốc sự kiện đó, không rò sang lượt sau. */
    @Test fun mocChuNhanCuoiKhiChotBangLoiChot() {
        batDau(nghe = true)
        gio.chay(100); bo.ban(SuKienNhan.Tam("mở cài đặt")); bo.ban(SuKienNhan.Xong("mở cài đặt"))
        gio.chay(400); bo.ban(SuKienNhan.Xong("xong"))                      // 500: chốt by=word ngay
        dp.gui(SuKien.HuyTraLoi)
        assertTrue(nhatKy.single { it.startsWith("moc luot=1") }.contains(" chot_ms=500 tuong_chot_ms="))
        assertTrue(nhatKy.single { it.startsWith("moc luot=1") }.contains(" chu_nhan_cuoi_ms=500 "))
        gio.chay(1_000); dp.gui(SuKien.CauHoi("mẫu"))                       // lượt 2 không có chữ nhận dạng mới
        dp.gui(SuKien.HuyTraLoi)
        assertTrue(nhatKy.single { it.startsWith("moc luot=2") }.contains(" chu_nhan_cuoi_ms=- "))
    }

    /** A4 mục 5 "khoảng không nghe": mốc lần đầu nguồn nghe báo NGHE lại sau khi lượt kết thúc, đúng một lần. */
    @Test fun ngheLaiSauLuotGhiMotLan() {
        batDau(nghe = true)
        gio.chay(100); dp.gui(SuKien.CauHoi("hỏi"))
        gio.chay(10_000); may.docHet()
        val ket = gio.bayGio
        gio.chay(5_000)
        val nl = nhatKy.filter { it.startsWith("nghe_lai ") }
        assertEquals(nhatKy.joinToString("\n"), 1, nl.size)
        val mono = nl[0].removePrefix("nghe_lai luot=1 mono_ms=").toLong()
        assertTrue(nl[0], mono >= ket)
        assertTrue(nhatKy.indexOfFirst { it.startsWith("moc luot=1") } < nhatKy.indexOf(nl[0]))
    }

    @Test fun huyDungMayVaBoSuKienMuon() {
        batDau(); dp.gui(SuKien.CauHoi("hỏi"))
        gio.chay(10_000)
        val id = may.daGiao[0].first
        may.phat(SuKienDoc.CoAm(id))
        dp.gui(SuKien.HuyTraLoi)
        assertEquals(Luot.CHO, tt.luot)
        assertTrue(may.soLanDung >= 1)
        // sự kiện muộn của lượt đã hủy không đổi trạng thái, không làm lượt sau lệch
        may.phat(SuKienDoc.Xong(id))
        assertEquals(Luot.CHO, tt.luot)
        dp.gui(SuKien.CauHoi("lần hai"))
        may.phat(SuKienDoc.CoAm(id))        // id của lượt 1
        assertEquals(Luot.CHUAN_BI, tt.luot)
    }

    @Test fun huyTruocKhiCoChuThiNguonNgung() {
        batDau(); dp.gui(SuKien.CauHoi("hỏi"))
        dp.gui(SuKien.HuyTraLoi)
        gio.chay(10_000)
        assertTrue(may.daGiao.isEmpty())
    }

    @Test fun loiDocBaoLoiGiuPhien() {
        batDau(); dp.gui(SuKien.CauHoi("hỏi"))
        gio.chay(10_000)
        may.phat(SuKienDoc.Loi(may.daGiao[0].first, "tts_-1"))
        assertEquals(Luot.CHO, tt.luot)
        assertEquals("tts_-1", tt.loiDoc)
        assertEquals(Phien.DANG_CHAY, tt.phien)
    }

    @Test fun khongCoGiongThiChanLuot() {
        dp.gui(SuKien.GiongDoc(false)); dp.gui(SuKien.BatDau); dp.gui(SuKien.CauHoi("hỏi"))
        assertEquals(0, tt.soLuot)
        assertEquals("Chưa dùng được giọng trong máy. Kiểm tra gói giọng tiếng Việt rồi thử lại.", CauPhien.loiDoc(tt))
        // giọng đang khởi tạo (null) cũng chặn: speak trước khi TTS sẵn sàng sẽ lỗi
        val dp2 = DieuPhien(MayGia(), TraLoiMau(gio), { 0 }, BoNhanDangGia(), gio, khoa = KhoaNhanDang())
        dp2.gui(SuKien.BatDau); dp2.gui(SuKien.CauHoi("hỏi"))
        assertEquals(0, dp2.tt.value.soLuot)
    }

    @Test fun dungPhienHuyLuotVaDungChiaSe() {
        batDau(); dp.gui(SuKien.ChiaSeBatDau); dp.gui(SuKien.CauHoi("hỏi"))
        gio.chay(10_000)
        dp.gui(SuKien.DungPhien)
        assertEquals(Phien.DA_DUNG, tt.phien)
        assertEquals(1, dungChiaSe)
        assertTrue(may.soLanDung >= 1)
        assertEquals("Đang dừng…", CauPhien.nhan(tt))
        dp.gui(SuKien.ChiaSeDung)
        assertEquals("Đã dừng", CauPhien.nhan(tt))
        // không chia sẻ thì không gọi dừng chia sẻ
        dp.gui(SuKien.BatDau); dp.gui(SuKien.DungPhien)
        assertEquals(1, dungChiaSe)
    }

    @Test fun noiChenDungLoiCu() {
        dp.trangThai.value = tt.copy(noiChenDuoc = true)
        batDau(); dp.gui(SuKien.CauHoi("hỏi"))
        gio.chay(10_000)
        may.phat(SuKienDoc.CoAm(may.daGiao[0].first))
        val truoc = may.soLanDung
        dp.gui(SuKien.NguoiDungNoiChen)
        assertEquals(Luot.NOI_CHEN, tt.luot)
        assertTrue(may.soLanDung > truoc)
    }

    @Test fun ngheChiKhiPhienChayCoMicVaGoiDaCai() {
        dp.gui(SuKien.GiongDoc(true)); dp.gui(SuKien.BatDau)
        assertEquals(0, bo.batDau)                                   // chưa có micro
        dp.gui(SuKien.QuyenMic(true))
        assertEquals(0, bo.batDau)                                   // chưa biết gói
        dp.hoTro(HoTro(coTrenMay = true, hoTro = listOf("vi-VN")))   // chỉ hỗ trợ, chưa cài
        assertEquals(0, bo.batDau)
        dp.hoTro(daCai)
        assertEquals(TrangThaiGoi.DA_CO_GOI_CHUA_THU, tt.goi.trangThai)
        assertEquals(1, bo.batDau)
        assertEquals(Nghe.DANG_NGHE, tt.nghe)
        assertEquals(CauPhien.NOI_THU, CauPhien.oNghe(tt))
        dp.gui(SuKien.DungPhien)
        assertFalse(bo.dangNghe)
        assertEquals(TrangThaiNghe.DUNG, tt.ngheThat)
        assertEquals("Đã dừng", CauPhien.nhan(tt))
    }

    @Test fun cauThuCoChuThiGoiSanSangVaGiuQuaLanKiemSau() {
        batDau(nghe = true)
        bo.ban(SuKienNhan.Xong(""))                                  // rỗng, không có kết quả tạm: chưa tính
        assertEquals(TrangThaiGoi.DA_CO_GOI_CHUA_THU, tt.goi.trangThai)
        gio.chay(300)
        bo.ban(SuKienNhan.Tam("xin chào")); bo.ban(SuKienNhan.Xong(""))   // A06: kết quả cuối rỗng, dùng kết quả tạm
        assertEquals(TrangThaiGoi.SAN_SANG, tt.goi.trangThai)
        dp.hoTro(daCai)                                              // kiểm lại sau đó vẫn giữ đã thử
        assertEquals(TrangThaiGoi.SAN_SANG, tt.goi.trangThai)
        // lượt gộp sau im (hẹn imGuiMs 3500 từ kết quả) thành câu hỏi
        gio.chay(5_000)
        assertEquals("xin chào", tt.cauHoiCuoi)
        assertEquals(Luot.CHUAN_BI, tt.luot)
        // nhật ký chỉ có số, không có chữ người dùng nói
        assertTrue(nhatKy.contains("luot_nghe by=silence doan=1 ky_tu=8"))
        assertTrue(nhatKy.none { "xin chào" in it })
    }

    /** Lead 21:25 (A3 0 lượt): màn hình hiện chữ đang nghe của lượt chưa chốt (gộp đoạn + kết quả tạm), không ghi nhật ký. */
    @Test fun chuDangNgheHienTrenManKhongVaoNhatKy() {
        batDau(nghe = true)
        assertEquals(null, tt.chuDangNghe)
        bo.ban(SuKienNhan.CoTieng); assertEquals(null, tt.chuDangNghe)
        bo.ban(SuKienNhan.Tam("câu")); assertEquals("câu", tt.chuDangNghe)
        bo.ban(SuKienNhan.Tam("câu một")); bo.ban(SuKienNhan.Xong(""))       // A06: kết quả cuối rỗng → kết quả tạm
        assertEquals("câu một", tt.chuDangNghe)
        gio.chay(300); bo.ban(SuKienNhan.Tam("câu hai"))
        assertEquals("câu một câu hai", tt.chuDangNghe)
        bo.ban(SuKienNhan.Loi("no_match"))                                   // lần nghe hết giờ: giữ chữ tạm (như PhienNghe)
        assertEquals("câu một câu hai", tt.chuDangNghe)
        gio.chay(10_000)                                                     // chốt do im: thành câu hỏi, chữ đang nghe xoá
        assertEquals("câu một câu hai", tt.cauHoiCuoi)
        assertEquals(null, tt.chuDangNghe)
        assertTrue(nhatKy.none { "câu" in it })
    }

    @Test fun chuDangNgheXoaKhiChotBangLoiChotVaKhiDung() {
        batDau(nghe = true)
        bo.ban(SuKienNhan.Tam("mở cài đặt")); bo.ban(SuKienNhan.Xong("mở cài đặt"))
        gio.chay(300); bo.ban(SuKienNhan.Xong("xong"))                       // lời chốt gửi ngay: không còn chữ cũ trên màn
        assertEquals("mở cài đặt", tt.cauHoiCuoi)
        assertEquals(null, tt.chuDangNghe)
        may.docHet(); gio.chay(1_000)
        bo.ban(SuKienNhan.Tam("câu khác")); assertEquals("câu khác", tt.chuDangNghe)
        dp.gui(SuKien.TamNghe); assertEquals(null, tt.chuDangNghe)           // tạm dừng nghe: PhienNghe bỏ đoạn dở
        dp.gui(SuKien.TiepNghe); gio.chay(1_000)
        bo.ban(SuKienNhan.Tam("nữa")); assertEquals("nữa", tt.chuDangNghe)
        dp.gui(SuKien.DungPhien); assertEquals(null, tt.chuDangNghe)
    }

    @Test fun halfDuplexNghiKhiTraLoiRoiNgheLai() {
        batDau(nghe = true)
        dp.gui(SuKien.CauHoi("hỏi"))
        assertFalse("micro nghỉ từ lúc chuẩn bị", bo.dangNghe)
        assertEquals(Nghe.NGHI_KHI_NOI, tt.nghe)
        assertEquals("Tạm nghỉ khi trợ lý nói", CauPhien.oNghe(tt))
        gio.chay(10_000)
        assertFalse(bo.dangNghe)
        may.docHet()
        assertEquals(Luot.CHO, tt.luot)
        assertEquals(Nghe.DANG_NGHE, tt.nghe)
        gio.chay(300)                                                // đuôi vọng 300 ms
        assertTrue(bo.dangNghe)
        // hủy giữa chừng cũng mở lại micro
        bo.ban(SuKienNhan.Xong("")); dp.gui(SuKien.CauHoi("lần hai"))
        assertFalse(bo.dangNghe)
        dp.gui(SuKien.HuyTraLoi)
        gio.chay(10_000)
        assertTrue(bo.dangNghe)
    }

    @Test fun tamDungNgheVaTiepTuc() {
        batDau(nghe = true)
        dp.gui(SuKien.TamNghe)
        assertEquals(TrangThaiNghe.TAM_DUNG, tt.ngheThat); assertFalse(bo.dangNghe)
        assertEquals(Nghe.TAM_DUNG, tt.nghe)
        dp.gui(SuKien.TiepNghe)
        assertEquals(TrangThaiNghe.NGHE, tt.ngheThat); assertTrue(bo.dangNghe)
    }

    @Test fun khoaBanThiLoiCoCauVaThuLaiSauKhiTraKhoa() {
        val khoa = KhoaNhanDang()
        val bo2 = BoNhanDangGia()
        val d = DieuPhien(MayGia(), TraLoiMau(gio), { 0 }, bo2, gio, khoa = khoa)
        val nguoiKhac = Any()
        assertTrue(khoa.lay(nguoiKhac))
        d.gui(SuKien.GiongDoc(true)); d.gui(SuKien.QuyenMic(true)); d.hoTro(daCai); d.gui(SuKien.BatDau)
        assertEquals(0, bo2.batDau)                                  // bận: không gọi bộ nhận dạng
        assertEquals(TrangThaiNghe.LOI, d.tt.value.ngheThat)
        assertEquals(CauPhien.KHOA_BAN, CauPhien.oNghe(d.tt.value))
        khoa.tra(nguoiKhac)
        d.thuLaiNghe()
        assertEquals(1, bo2.batDau)
        d.gui(SuKien.DungPhien)                                      // dừng phiên trả khoá
        assertTrue(khoa.lay(nguoiKhac))
    }

    @Test fun loiNgheDichVuNgatThuLai() {
        batDau(nghe = true)
        bo.ban(SuKienNhan.Loi("language_unavailable"))               // đã có gói: không khẳng định thiếu gói
        assertEquals(TrangThaiGoi.DICH_VU_NGAT, tt.goi.trangThai)
        assertEquals(TrangThaiNghe.DUNG, tt.ngheThat)
        assertTrue(CauPhien.canThuLai(tt))
        assertEquals("Dịch vụ nhận giọng trên máy vừa ngắt. Thử lại.", CauPhien.oNghe(tt))
        dp.hoTro(daCai)                                              // Thử lại = kiểm lại gói
        assertTrue(bo.dangNghe)
        // lỗi quyền: dừng hẳn, giữ câu micro, Thử lại mở lại
        bo.ban(SuKienNhan.Loi("insufficient_permissions"))
        assertEquals(TrangThaiNghe.LOI, tt.ngheThat)
        assertEquals("Micro chưa sẵn sàng. Kiểm tra quyền micro của Live Assistant rồi thử lại.", CauPhien.oNghe(tt))
        dp.thuLaiNghe()
        assertTrue(bo.dangNghe)
    }

    // ---- A3 nối: nguồn trả lời thật (giả trong test) ----
    private val may2 = MayGia()
    private val bo2 = BoNhanDangGia()
    private val nguon = NguonGia()
    private val mau = NguonGia()
    private val dpn = DieuPhien(may2, nguon, { gio.bayGio }, bo2, gio, { dungChiaSe++ }, khoa = KhoaNhanDang(), nguonMau = mau)
    private val tn get() = dpn.tt.value
    private fun batDauNoi() { dpn.gui(SuKien.GiongDoc(true)); dpn.gui(SuKien.BatDau) }

    @Test fun cauNoiDiNguonThatNutThuDiNguonMau() {
        batDauNoi()
        assertEquals(1, nguon.batDau)
        dpn.gui(SuKien.CauHoi("hỏi thật"))
        assertEquals(listOf(1 to "hỏi thật"), nguon.hoi)
        nguon.giao!!.onText("Xin chào bạn. "); nguon.giao!!.onEnd()
        may2.docHet()
        assertEquals(Luot.CHO, tn.luot)
        dpn.gui(SuKien.CauHoi(CauPhien.CAU_HOI_MAU, mau = true))
        assertEquals(listOf(2 to CauPhien.CAU_HOI_MAU), mau.hoi)
        assertEquals(1, nguon.hoi.size)
    }

    @Test fun loiDichVuTachKhoiLoiGiongVaGiuPhanDaNhan() {
        batDauNoi(); dpn.gui(SuKien.CauHoi("hỏi"))
        nguon.giao!!.onText("Phần đầu đã")
        nguon.giao!!.onError("http_error")
        assertEquals(Luot.CHO, tn.luot)
        assertEquals("http_error", tn.loiTraLoi)
        assertEquals(null, tn.loiDoc)
        assertEquals("Phần đầu đã…", tn.traLoiCuoi)
        assertEquals("Dịch vụ trả lời báo lỗi. Chưa trả lời được câu này.", CauPhien.loiTraLoi(tn))
        assertEquals(null, CauPhien.loiDoc(tn))
    }

    @Test fun xongMaKhongCoChuLaEmptyResponse() {
        batDauNoi(); dpn.gui(SuKien.CauHoi("hỏi"))
        nguon.giao!!.onText("   "); nguon.giao!!.onEnd()
        assertEquals("empty_response", tn.loiTraLoi)
    }

    @Test fun loiMayDocDungGiaoChuCuaNguon() {
        batDauNoi(); dpn.gui(SuKien.CauHoi("hỏi"))
        nguon.giao!!.onText("Một câu đủ dài để đọc. ")
        may2.phat(SuKienDoc.Loi(may2.daGiao[0].first, "tts_-1"))
        assertEquals(listOf("huy"), nguon.huy)
        assertEquals("tts_-1", tn.loiDoc)
        assertEquals(null, tn.loiTraLoi)
    }

    @Test fun lyDoHuyTheoThaoTac() {
        batDauNoi(); dpn.gui(SuKien.CauHoi("a"))
        dpn.gui(SuKien.HuyTraLoi)
        dpn.gui(SuKien.CauHoi("b")); nguon.giao!!.onText("Câu trả lời. ")
        may2.phat(SuKienDoc.CoAm(may2.daGiao.last().first))
        dpn.trangThai.value = tn.copy(noiChenDuoc = true)
        dpn.gui(SuKien.NguoiDungNoiChen)
        dpn.gui(SuKien.CauHoi("c"))
        dpn.gui(SuKien.DungPhien)
        assertEquals(listOf("huy", "barge_in", "dung_phien"), nguon.huy.filter { it != "superseded" })
        // sự kiện muộn của lượt cũ bị bỏ
        val cu = nguon.giao!!
        cu.onError("session_stop")
        assertEquals(null, tn.loiTraLoi)
    }

    @Test fun dungPhienChoDonDepMoiBaoDaDung() {
        batDauNoi(); dpn.gui(SuKien.CauHoi("a"))
        dpn.gui(SuKien.DungPhien)
        assertTrue(tn.donDep)
        assertEquals("Đang dừng…", CauPhien.nhan(tn))
        nguon.ketThuc!!.invoke()
        assertFalse(tn.donDep)
        assertEquals("Đã dừng", CauPhien.nhan(tn))
    }

    @Test fun canhAmDau12sTuChotLuotChuaCoAm() {
        dpn.gui(SuKien.QuyenMic(true)); dpn.hoTro(daCai)
        batDauNoi()
        dpn.gui(SuKien.CauHoi("hỏi"))
        nguon.giao!!.onText("Câu trả lời đủ để xếp vào hàng đọc. ")
        assertTrue(may2.daGiao.isNotEmpty())          // đã xếp đọc nhưng máy đọc không báo CoAm
        assertFalse(bo2.dangNghe)
        gio.chay(11_999)
        assertEquals(Luot.CHUAN_BI, tn.luot)          // chưa tới hạn
        gio.chay(2)
        assertFalse(tn.dangTraLoi)
        assertEquals("final_audio_timeout", tn.loiTraLoi)
        assertEquals("Đã hết thời gian chờ phát câu trả lời.", CauPhien.loiTraLoi(tn))
        assertTrue(nguon.huy.contains("final_audio_timeout"))
        assertTrue(may2.soLanDung >= 1)
        gio.chay(300)                                  // micro nghe lại sau đuôi vọng
        assertTrue(bo2.dangNghe)
    }

    @Test fun coAmTruoc12sThiKhongCanh() {
        batDauNoi(); dpn.gui(SuKien.CauHoi("hỏi"))
        nguon.giao!!.onText("Câu trả lời đủ để xếp vào hàng đọc. ")
        gio.chay(5_000)
        may2.phat(SuKienDoc.CoAm(may2.daGiao[0].first))
        gio.chay(20_000)
        assertEquals(Luot.NOI, tn.luot)
        assertFalse(nguon.huy.contains("final_audio_timeout"))
    }

    @Test fun batDauLaiKhiDangDonKhongDeDonCuHaCongMoi() {
        batDauNoi()
        dpn.gui(SuKien.DungPhien)
        val donCu = nguon.ketThuc!!
        dpn.gui(SuKien.BatDau)
        assertEquals(2, nguon.batDau)                 // cho bắt đầu lại, client mới
        dpn.gui(SuKien.DungPhien)
        val donMoi = nguon.ketThuc!!
        donCu()                                       // dọn phiên một xong muộn
        assertTrue(tn.donDep)
        assertEquals("Đang dừng…", CauPhien.nhan(tn))
        donMoi()
        assertFalse(tn.donDep)
        assertEquals("Đã dừng", CauPhien.nhan(tn))
    }

    @Test fun tienTheoSettlementCuaDungLuot() {
        batDauNoi(); dpn.gui(SuKien.CauHoi("a"))
        nguon.giao!!.onError("key_unavailable")
        dpn.gui(SuKien.TienLuot(1, TienYeuCau(vn.live.assistant.brain.SendPhase.NOT_SENT, vn.live.assistant.brain.CostStatus.FINAL, "0")))
        assertEquals("Yêu cầu này chưa được gửi nên không phát sinh tiền.", CauPhien.tien(tn))
        assertEquals("Chưa lấy được key cho dịch vụ trả lời. Nhờ team kiểm tra cấu hình key.", CauPhien.loiTraLoi(tn))
        // tiền của lượt cũ không ghi đè lượt mới
        dpn.gui(SuKien.CauHoi("b"))
        dpn.gui(SuKien.TienLuot(1, TienYeuCau(vn.live.assistant.brain.SendPhase.BODY_STARTED, vn.live.assistant.brain.CostStatus.UNKNOWN, "40")))
        assertEquals(null, CauPhien.tien(tn))
    }
}
