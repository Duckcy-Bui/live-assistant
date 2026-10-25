package vn.live.assistant.phien

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import vn.live.assistant.giong.BoNhanDang
import vn.live.assistant.giong.CauHinhNghe
import vn.live.assistant.giong.DocTheoDoan
import vn.live.assistant.giong.GiaoChuTraLoi
import vn.live.assistant.giong.HenGio
import vn.live.assistant.giong.HoTro
import vn.live.assistant.giong.KetQuaDoc
import vn.live.assistant.giong.KhoaNhanDang
import vn.live.assistant.giong.MayDoc
import vn.live.assistant.giong.MayGoi
import vn.live.assistant.giong.NguonNghe
import vn.live.assistant.giong.Luot as LuotNghe
import vn.live.assistant.giong.PhienNghe
import vn.live.assistant.giong.SuKienDoc
import vn.live.assistant.giong.SuKienNhan
import vn.live.assistant.giong.TrangThaiNghe

/**
 * Nguồn câu trả lời của một lượt: TraLoiMau (nút thử) hoặc NguonShop (client brain). Mọi lời gọi tới [GiaoChuTraLoi]
 * phải đã ở luồng chính, theo thứ tự: onText…, rồi đúng một onEnd hoặc onError(mã). [huy] mang lý do điều khiển
 * (huy / dung_phien / barge_in / superseded) cho stopDelivery của client.
 */
interface NguonTraLoi {
    fun hoi(luot: Int, cau: String, giao: GiaoChuTraLoi)
    fun huy(lyDo: String)
    /** Bắt đầu phiên: client mới cho phiên (một client / phiên). */
    fun batDauPhien() {}
    /** Dừng phiên: chặn yêu cầu mới, đọc nốt usage; [xong] (luồng chính) khi đã dọn hết. */
    fun ketThucPhien(xong: () -> Unit) = xong()
}

/** Câu trả lời mẫu đổ từng mẩu [manh] ký tự mỗi [cachMs]. Không gọi mạng. */
class TraLoiMau(private val hen: HenGio, private val chu: String = CAU, private val manh: Int = 24, private val cachMs: Long = 60) :
    NguonTraLoi {
    private var huyHen: (() -> Unit)? = null

    override fun hoi(luot: Int, cau: String, giao: GiaoChuTraLoi) {
        huy("superseded")
        val phan = this.chu.chunked(manh)
        fun day(i: Int) {
            huyHen = hen.hen(cachMs) {
                huyHen = null
                if (i < phan.size) { giao.onText(phan[i]); day(i + 1) } else giao.onEnd()
            }
        }
        day(0)
    }

    override fun huy(lyDo: String) { huyHen?.invoke(); huyHen = null }

    companion object {
        // android-ui-copy mục 6.1 (la-po 2ba3da2)
        const val CAU = "Đây là câu trả lời mẫu. Bản thử chưa nối model nên chưa xem nội dung bạn chia sẻ. " +
            "Bấm Hủy câu trả lời để ngừng đọc."
    }
}

/**
 * Nối trạng thái phiên với phần giọng của la-voice: PhienNghe (nghe liên tục, gộp lượt, half_duplex) và DocTheoDoan +
 * MayDoc (đọc câu trả lời), cùng nguồn trả lời. Mọi lời gọi trên một luồng (luồng chính trên Android). Sự kiện muộn của
 * lượt cũ bị bỏ qua theo số lượt.
 *
 * Gói vi-VN: đã cài mà chưa thử (DA_CO_GOI_CHUA_THU) vẫn bật nghe để kiểm câu thử; đoạn đầu tiên có chữ thì mới
 * GoiDoi(tuHoTro(h, daThu = true)) → SAN_SANG (android-ui-copy mục 3, review la-voice V1).
 */
class DieuPhien(
    may: MayDoc,
    /** Nguồn cho câu hỏi nói (lượt thật). */
    private val nguon: NguonTraLoi,
    private val dongHo: () -> Long,
    bo: BoNhanDang,
    private val henGio: HenGio,
    private val dungChiaSe: () -> Unit = {},
    val trangThai: MutableStateFlow<TrangThaiPhien> = MutableStateFlow(TrangThaiPhien()),
    cauHinhNghe: CauHinhNghe = CauHinhNghe(),
    /** Nhật ký số đo (logcat LA-A3 trên máy): chỉ số, trạng thái, độ dài; KHÔNG ghi chữ người dùng nói hay câu trả lời. */
    private val nhatKy: (String) -> Unit = {},
    /** Khoá bộ nhận dạng chung với màn A2 (la-voice): PhienNghe giữ từ batDau tới DUNG/LOI. Test truyền khoá riêng. */
    khoa: KhoaNhanDang = KhoaNhanDang.CHUNG,
    /** Nguồn cho nút "Thử một lượt trả lời mẫu" (CauHoi.mau). */
    private val nguonMau: NguonTraLoi = nguon,
    /** Canh âm đầu (L-25, brain STREAM.md): từ lúc chốt lượt quá hạn này mà chưa có âm thì dừng giao final_audio_timeout. */
    private val canhAmDauMs: Long = 12_000,
    /** L-61: bọc PhienNghe (Google trên máy) thành nguồn nghe chọn đường (ChonDuongNghe của la-voice: cáp → Whisper PC,
     *  không thì Google). Nhận PhienNghe và hai callback dùng chung (gửi lượt, báo trạng thái). null = chỉ Google. */
    taoNguonNghe: ((may: PhienNghe, guiLuot: (LuotNghe) -> Unit, baoTrangThai: (TrangThaiNghe, String?) -> Unit) -> NguonNghe)? = null,
    /** Giờ tường (epoch ms) ghi kèm mốc chốt lượt để căn với bản ghi âm ngoài / đối soát; mọi mốc khác là [dongHo]. */
    private val dongHoTuong: () -> Long = System::currentTimeMillis,
) {
    val tt: StateFlow<TrangThaiPhien> get() = trangThai
    var ketQuaCuoi: KetQuaDoc? = null
        private set
    private var doc: DocTheoDoan? = null
    private var nguonLuot: NguonTraLoi? = null
    /** Số lần Dừng phiên mà client còn đang đọc nốt usage. Đếm thay cho cờ: Bắt đầu lại trong lúc dọn rồi Dừng lần hai,
     *  callback dọn của lần một không được hạ donDep của lần hai (R2, QA 02:32). */
    private var soDangDon = 0
    private var huyCanhAmDau: (() -> Unit)? = null
    private val chuDaNhan = StringBuilder()
    private var hoTroCuoi: HoTro? = null
    private var daThu = false
    private var tamThu = ""
    private val doanDangNghe = mutableListOf<String>()
    private var tamDangNghe = ""

    /** Mốc một lượt (A4 lead 12:44, android-a3-a4 mục 5), cùng [dongHo] (elapsedRealtime trên máy). Chỉ số. */
    private class MocLuot(val luot: Int, val mau: Boolean, val chot: Long, val tuong: Long, val chuNhanCuoi: Long?) {
        var chuDau: Long? = null
        var doanDau: Long? = null
        var amDau: Long? = null
    }
    private var moc: MocLuot? = null
    /** Lúc bộ nhận dạng trên máy (Google) báo chữ gần nhất kể từ lượt trước; không phải mốc hết tiếng (không có sự kiện đó). */
    private var chuNhanCuoi: Long? = null
    /** Lượt vừa kết thúc, chờ lần đầu nguồn nghe báo NGHE trở lại. */
    private var choNgheLai: Int? = null

    /** Bọc MayDoc để biết âm đầu của lượt hiện tại; DocTheoDoan vẫn nhận đủ sự kiện qua nghe của bản bọc. */
    private val bocMay = object : MayDoc {
        override var nghe: ((SuKienDoc) -> Unit)? = null
        override fun doc(id: String, doan: String) {
            moc?.let { if (it.doanDau == null && id.substringBefore('-') == it.luot.toString()) it.doanDau = dongHo() }
            may.doc(id, doan)
        }
        override fun dung() = may.dung()
    }

    /** Bọc BoNhanDang để biết câu thử đầu tiên có chữ (kết quả cuối, hoặc kết quả tạm cuối khi kết quả cuối rỗng). */
    private val bocBo = object : BoNhanDang {
        override var nghe: ((SuKienNhan) -> Unit)? = null
        override fun batDau() { tamThu = ""; bo.batDau() }
        override fun dung() = bo.dung()
    }

    /** Nguồn nghe đang điều khiển: PhienNghe, hoặc ChonDuongNghe bọc nó (L-61). */
    private val phienNghe: NguonNghe
    // Lệnh DieuPhien đã gửi cho nguồn nghe (không suy từ trangThai: ChonDuongNghe báo DUNG trong lúc thử cáp)
    private var ngheDaBat = false
    private var ngheDaTam = false

    init {
        may.nghe = { e ->
            if (e is SuKienDoc.CoAm && e.id.substringBefore('-') == trangThai.value.soLuot.toString()) {
                moc?.let { if (it.amDau == null && it.luot.toString() == e.id.substringBefore('-')) it.amDau = dongHo() }
                gui(SuKien.CoAmTraLoi)
            }
            bocMay.nghe?.invoke(e)
        }
        bo.nghe = { e ->
            hienChuDangNghe(e)                // trước PhienNghe: lời chốt "xong" gửi lượt ngay trong lời gọi và xoá chữ
            // cũng trước PhienNghe: lượt chốt bằng lời chốt trong chính lời gọi này phải thấy mốc chữ của sự kiện này
            if ((e is SuKienNhan.Tam && e.text.isNotBlank()) || (e is SuKienNhan.Doan && e.text.isNotBlank()) ||
                (e is SuKienNhan.Xong && e.text.isNotBlank())) chuNhanCuoi = dongHo()
            bocBo.nghe?.invoke(e)
            when (e) {
                is SuKienNhan.Tam -> if (e.text.isNotBlank()) tamThu = e.text
                is SuKienNhan.Xong -> { if (e.text.isNotBlank() || tamThu.isNotBlank()) daThuDuoc(); tamThu = "" }
                else -> {}
            }
        }
        val guiLuot: (LuotNghe) -> Unit = {
            nhatKy("luot_nghe by=${it.by} doan=${it.soDoan} ky_tu=${it.text.length}")
            doanDangNghe.clear(); gui(SuKien.ChuDangNghe(null))
            gui(SuKien.CauHoi(it.text))
        }
        val baoTrangThai: (TrangThaiNghe, String?) -> Unit = { t, ma -> khiNghe(t, ma) }
        // sự kiện nhận dạng, chỉ số (la-voice cea185f); bọc ChonDuongNghe vẫn dùng PhienNghe này cho đường Google
        val may = PhienNghe(bocBo, henGio, cauHinhNghe, guiLuot = guiLuot, baoTrangThai = baoTrangThai, khoa = khoa,
            nhatKy = nhatKy)
        phienNghe = taoNguonNghe?.invoke(may, guiLuot, baoTrangThai) ?: may
        if (taoNguonNghe != null) gui(SuKien.CheDoCap)
    }

    fun gui(e: SuKien) {
        val cu = trangThai.value
        val moi = cu.ap(e)
        trangThai.value = moi
        if (cu.luot == Luot.CHUAN_BI && moi.luot != Luot.CHUAN_BI) { huyCanhAmDau?.invoke(); huyCanhAmDau = null }
        if (moi.soLuot != cu.soLuot) batDauLuot(moi.soLuot, moi.cauHoiCuoi.orEmpty(), (e as SuKien.CauHoi).mau)
        // Hủy, nói chen, Dừng phiên: ngừng nguồn chữ và lời đang đọc. Xong/lỗi tự kết thúc ở DocTheoDoan.
        else if (cu.dangTraLoi && !moi.dangTraLoi && e !is SuKien.TraLoiXong && e !is SuKien.TraLoiLoi && e !is SuKien.LoiTraLoi)
            dungLuot(lyDoDung(e))
        if (e == SuKien.BatDau && cu.phien != Phien.DANG_CHAY) nguon.batDauPhien()
        if (e == SuKien.DungPhien && cu.phien == Phien.DANG_CHAY) {
            if (cu.dangChiaSe) dungChiaSe()
            // Không báo "Đã dừng" tới khi client đọc nốt usage của yêu cầu đã gửi (L-36/L-52)
            soDangDon++
            gui(SuKien.DonDep(true))
            nguon.ketThucPhien { soDangDon--; gui(SuKien.DonDep(soDangDon > 0)) }
        }
        dongBoNghe()
    }

    /** Kết quả checkRecognitionSupport. Đã thử được một câu trong process này thì giữ SAN_SANG. */
    fun hoTro(h: HoTro) {
        hoTroCuoi = h
        gui(SuKien.GoiDoi(MayGoi.tuHoTro(h, daThu = daThu)))
    }

    /** Nút Thử lại khi PhienNghe dừng vì lỗi (không tự khởi động lại để tránh vòng lỗi). */
    fun thuLaiNghe() {
        if (phienNghe.trangThai == TrangThaiNghe.LOI) phienNghe.batDau()
    }

    private fun daThuDuoc() {
        if (daThu) return
        daThu = true
        nhatKy("cau_thu_co_chu")
        hoTroCuoi?.let { gui(SuKien.GoiDoi(MayGoi.tuHoTro(it, daThu = true))) }
    }

    /** Chữ đang nghe cho màn hình (lead 21:25): các đoạn đã có kết quả của lượt chưa chốt + kết quả tạm hiện tại, như
     *  PhienNghe gộp. Chỉ vào TrangThaiPhien.chuDangNghe, không nhatKy. */
    private fun hienChuDangNghe(e: SuKienNhan) {
        when (e) {
            is SuKienNhan.Tam -> if (e.text.isNotBlank()) { tamDangNghe = e.text.trim(); gui(SuKien.ChuDangNghe(chuHien())) }
            // phiên phân đoạn (main): một đoạn đã chốt, phiên nghe vẫn chạy; chữ tạm sau đó thuộc câu kế tiếp
            is SuKienNhan.Doan -> {
                e.text.trim().takeIf { it.isNotEmpty() }?.let { doanDangNghe += it }
                tamDangNghe = ""
                gui(SuKien.ChuDangNghe(chuHien()))
            }
            is SuKienNhan.Xong -> {
                e.text.ifBlank { tamDangNghe }.trim().takeIf { it.isNotEmpty() }?.let { doanDangNghe += it }
                tamDangNghe = ""
                gui(SuKien.ChuDangNghe(chuHien()))
            }
            // như PhienNghe (la-voice cea185f): lần nghe lỗi/hết giờ mà đã có chữ tạm thì giữ chữ đó thành đoạn; lỗi dừng hẳn
            // đưa nghe về LOI và khiNghe xoá hết
            is SuKienNhan.Loi -> {
                tamDangNghe.takeIf { it.isNotEmpty() }?.let { doanDangNghe += it }
                tamDangNghe = ""
                gui(SuKien.ChuDangNghe(chuHien()))
            }
            else -> {}
        }
    }

    private fun chuHien(): String = (doanDangNghe + listOfNotNull(tamDangNghe.ifEmpty { null })).joinToString(" ")

    /** Ghi trạng thái nghe trước, rồi mới đổi gói theo lỗi: đổi gói có thể dừng PhienNghe (về DUNG) ngay trong lời gọi. */
    private fun khiNghe(t: TrangThaiNghe, ma: String?) {
        nhatKy("nghe ${t.name}" + (ma?.let { " ma=$it" } ?: ""))
        // PhienNghe bỏ các đoạn chưa chốt khi dừng / tạm dừng / lỗi: chữ đang nghe trên màn cũng bỏ
        if (t == TrangThaiNghe.DUNG || t == TrangThaiNghe.TAM_DUNG || t == TrangThaiNghe.LOI) { doanDangNghe.clear(); tamDangNghe = "" }
        if (t == TrangThaiNghe.NGHE) choNgheLai?.let { nhatKy("nghe_lai luot=$it mono_ms=${dongHo()}"); choNgheLai = null }
        gui(SuKien.NgheDoi(t, ma))
        if (t == TrangThaiNghe.LOI && ma != null) gui(SuKien.GoiDoi(MayGoi.khiLoiNhanDang(trangThai.value.goi, ma)))
    }

    /** Bật/tắt nguồn nghe theo trạng thái phiên: phiên chạy + micro + (gói đủ để nghe, hoặc có chế độ cáp); tôn trọng
     *  tạm dừng của người dùng. Mỗi lệnh gửi đúng một lần theo cờ ngheDaBat/ngheDaTam (gọi lại trong callback không lặp). */
    private fun dongBoNghe() {
        val s = trangThai.value
        val muon = s.phien == Phien.DANG_CHAY && s.coMic && (s.goiChoNghe || s.coCheDoCap)
        when {
            !muon -> if (ngheDaBat) { ngheDaBat = false; ngheDaTam = false; phienNghe.dung() }
            !ngheDaBat -> {
                ngheDaBat = true; ngheDaTam = s.nguoiDungTamNghe
                phienNghe.batDau()
                if (ngheDaTam) phienNghe.tamDung()
            }
            // LOI khi vẫn muốn nghe: chờ người dùng bấm Thử lại (thuLaiNghe), không tự lặp lỗi
            s.nguoiDungTamNghe -> if (!ngheDaTam) { ngheDaTam = true; phienNghe.tamDung() }
            ngheDaTam -> { ngheDaTam = false; phienNghe.tiepTuc() }
        }
    }

    private fun lyDoDung(e: SuKien): String = when (e) {
        SuKien.DungPhien -> "dung_phien"
        SuKien.NguoiDungNoiChen -> "barge_in"
        else -> "huy"
    }

    private fun batDauLuot(luot: Int, cau: String, mau: Boolean) {
        dungLuot("superseded")
        nhatKy("luot_bat_dau luot=$luot")
        moc = MocLuot(luot, mau, dongHo(), dongHoTuong(), chuNhanCuoi)
        chuNhanCuoi = null
        choNgheLai = null
        chuDaNhan.clear()
        phienNghe.datDangDoc(true)       // half_duplex: micro nghỉ từ lúc chuẩn bị tới hết lời đọc
        // Có chữ hay đã xếp đọc không phải bằng chứng đã phát âm: chỉ CoAm (luot → NOI) mới tắt canh
        huyCanhAmDau = henGio.hen(canhAmDauMs) {
            huyCanhAmDau = null
            if (trangThai.value.soLuot == luot && trangThai.value.luot == Luot.CHUAN_BI) {
                nhatKy("final_audio_timeout luot=$luot")
                val daNhan = chuDaNhan.toString()
                dungLuot("final_audio_timeout")
                gui(SuKien.LoiTraLoi("final_audio_timeout", daNhan))
            }
        }
        val d = DocTheoDoan(luot, bocMay, dongHo) { kq ->
            if (trangThai.value.soLuot != luot) return@DocTheoDoan
            ketQuaCuoi = kq
            ghiMoc(kq.lyDo ?: "xong")
            nhatKy("doc luot=$luot hoan_thanh=${kq.hoanThanh} doan=${kq.soDoan} da_doc=${kq.daDoc} ly_do=${kq.lyDo} " +
                "doan_dau_ms=${kq.doanDauSanSangMs} am_dau_ms=${kq.amDauMs}")
            doc = null
            phienNghe.datDangDoc(false)
            val lyDo = kq.lyDo
            when {
                // Xong mà không có đoạn đọc được (rỗng, hoặc chỉ khoảng trắng/ký hiệu sau làm sạch): như empty_response
                kq.hoanThanh && kq.soDoan == 0 -> gui(SuKien.LoiTraLoi("empty_response"))
                kq.hoanThanh -> gui(SuKien.TraLoiXong(chuDaNhan.toString()))
                // Lỗi của dịch vụ trả lời (onError của nguồn): không phải lỗi giọng đọc
                lyDo != null && lyDo.startsWith("loi:tra_loi_") ->
                    gui(SuKien.LoiTraLoi(lyDo.removePrefix("loi:tra_loi_"), chuDaNhan.toString()))
                // Lỗi máy đọc: ngừng giao chữ của nguồn (client vẫn đọc nốt usage)
                lyDo != null && lyDo.startsWith("loi:") -> {
                    nguonLuot?.huy("huy"); gui(SuKien.TraLoiLoi(lyDo.removePrefix("loi:")))
                }
            }
        }
        doc = d
        val n = if (mau) nguonMau else nguon
        nguonLuot = n
        // Chỉ chuyển cho DocTheoDoan của đúng lượt này; sự kiện của lượt đã thay bị bỏ
        n.hoi(luot, cau, object : GiaoChuTraLoi {
            override fun onText(delta: String) {
                if (doc === d) {
                    moc?.let { if (it.chuDau == null && it.luot == luot && delta.isNotBlank()) it.chuDau = dongHo() }
                    chuDaNhan.append(delta); d.onText(delta)
                }
            }
            override fun khiDocXong(nhan: (vn.live.assistant.giong.KetQuaDoc) -> Unit) = d.khiDocXong(nhan)
            override fun onEnd() { if (doc === d) d.onEnd() }
            override fun onError(ma: String) {
                if (doc === d) { nhatKy("loi_tra_loi luot=$luot ma=$ma"); d.onError(ma) }
            }
        })
    }

    /** Một dòng "moc luot=…" khi lượt kết thúc (đọc xong, lỗi, Hủy, bị thay, Dừng phiên); mỗi lượt đúng một lần. Mốc là
     *  [dongHo] tuyệt đối (ms), "-" = chưa có. am_dau_cb_ms là callback engine, KHÔNG phải tiếng ra loa (android-a3-a4 mục 5). */
    private fun ghiMoc(lyDo: String) {
        val m = moc ?: return
        moc = null
        choNgheLai = m.luot
        fun s(v: Long?) = v?.toString() ?: "-"
        nhatKy("moc luot=${m.luot} mau=${if (m.mau) 1 else 0} ly_do=$lyDo chot_ms=${m.chot} tuong_chot_ms=${m.tuong} " +
            "chu_nhan_cuoi_ms=${s(m.chuNhanCuoi)} chu_dau_ms=${s(m.chuDau)} doan_dau_ms=${s(m.doanDau)} " +
            "am_dau_cb_ms=${s(m.amDau)} ket_ms=${dongHo()}")
    }

    private fun dungLuot(lyDo: String) {
        if (doc != null) ghiMoc(lyDo)    // trước doc.huy(): lý do là của điều khiển (huy/superseded/…), không phải "huy" chung
        huyCanhAmDau?.invoke(); huyCanhAmDau = null
        nguonLuot?.huy(lyDo)
        nguonLuot = null
        doc?.huy()
        doc = null
        phienNghe.datDangDoc(false)
    }
}
