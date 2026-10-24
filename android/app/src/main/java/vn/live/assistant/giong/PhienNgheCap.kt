package vn.live.assistant.giong

// L-61 (la-voice, docs/spike/android-stt-usb.md mục 5): nghe qua cáp. Micro điện thoại → /stt trên PC (Whisper + VAD +
// L-17 ở PC) → chữ của lượt về điện thoại. Không cắm cáp thì dùng PhienNghe (Google trên máy). ChonDuongNghe chọn đường,
// rơi về Google khi mất cáp và thử lại cáp mỗi 10 s. Thuần Kotlin (kênh, micro, hẹn giờ truyền vào) để test JVM; bản
// Android: KenhCapWs, MicAndroid, thuCapAndroid trong GiongAndroid.kt.

/** Chung cho nghe trên máy (PhienNghe) và nghe qua cáp (PhienNgheCap). Mọi lời gọi trên luồng chính. */
interface NguonNghe {
    val trangThai: TrangThaiNghe
    fun batDau()
    fun dung()
    fun tamDung()
    fun tiepTuc()
    fun datDangDoc(doc: Boolean)
}

/** Đường nhận giọng đang chạy thật (nhãn trang: CAP "Qua máy tính (cần cắm cáp)", MAY "Trên điện thoại", PO ac13f66). */
enum class DuongNghe { CAP, MAY }

/** Tin từ /stt (giao thức v1, mục 4.3 của doc), đã chuyển về luồng chính. */
sealed class SuKienCap {
    data class CoTieng(val luot: Int?) : SuKienCap()
    data class Tam(val text: String) : SuKienCap()
    data class Cho(val conLaiMs: Long?) : SuKienCap()
    data class Chot(val text: String, val by: String) : SuKienCap()
    data class BoQua(val lyDo: String?) : SuKienCap()
    data class ThongBao(val ma: String) : SuKienCap()
    /** Kết nối đóng: mã WebSocket (1006 = mất kết nối, rút cáp). */
    data class Dong(val ma: Int) : SuKienCap()

    companion object {
        /** Đọc một khung text của /stt; khung lạ hoặc 'ready' (bắt tay) trả null. */
        fun tuJson(s: String): SuKienCap? {
            val m = JsonPhang.doc(s) ?: return null
            fun chu(k: String) = m[k] as? String
            fun so(k: String) = (m[k] as? Number)?.toLong()
            return when (chu("type")) {
                "speech" -> CoTieng(so("turn")?.toInt())
                "partial" -> Tam(chu("text") ?: return null)
                "pending" -> Cho(so("remaining_ms"))
                "final" -> Chot(chu("text") ?: return null, chu("by") ?: "silence")
                "rejected" -> BoQua(chu("reason"))
                "notice" -> ThongBao(chu("code") ?: return null)
                else -> null
            }
        }
    }
}

/** Kênh /stt đã bắt tay xong (đã nhận 'ready'). [nghe] được gọi trên luồng chính. Gửi không chặn luồng gọi. */
interface KenhCap {
    var nghe: ((SuKienCap) -> Unit)?
    fun gui(m: Map<String, Any?>)
    fun guiAm(pcm: ByteArray)
    fun dong()
}

/** Micro PCM s16le 16 kHz mono. [nhan] chạy trên luồng micro. Trả false nếu không mở được micro. */
interface MicCap {
    fun batDau(nhan: (ByteArray) -> Unit): Boolean
    fun dung()
}

/**
 * Một phiên nghe trên MỘT kênh /stt. L-17 (im 5 s, "xong/hết") do PC làm; điện thoại chỉ gửi âm và nhận lượt.
 * half_duplex: khi trợ lý đọc thì gửi listen:false và ngừng gửi âm; đọc xong chờ duoiVongMs rồi listen:true.
 * Khi không gửi âm thì ping mỗi pingMs để PC không đóng vì im (30 s). Mất kênh → LOI "cap_mat" và gọi [mat].
 * Dùng một lần: dừng rồi thì ChonDuongNghe tạo phiên mới với kênh mới.
 * Không có hẹn chốt ở điện thoại (luật 3500 ms / CoTieng của PhienNghe không áp dụng): PC đo im từ hết tiếng thật.
 * [chuDangNghe] (lead 22:14): chữ đang nghe để HIỆN trên màn, không log. 'partial' của /stt là transcript_preview của CẢ
 * lượt (thay thế, không gộp), chỉ đến sau mỗi lần ngừng ≥ ~450 ms + thời gian Whisper; null khi lượt chốt/bị bỏ, khi
 * ngừng gửi âm (tạm dừng, trợ lý đọc), dừng hoặc mất kênh.
 */
class PhienNgheCap(
    private val kenh: KenhCap,
    private val mic: MicCap,
    private val henGio: HenGio,
    private val cfg: CauHinhNghe = CauHinhNghe(),
    private val guiLuot: (Luot) -> Unit,
    private val baoTrangThai: (TrangThaiNghe, String?) -> Unit = { _, _ -> },
    private val khoa: KhoaNhanDang = KhoaNhanDang.CHUNG,
    private val mat: () -> Unit = {},
    private val pingMs: Long = 10_000,
    private val chuDangNghe: (String?) -> Unit = {},
) : NguonNghe {
    override var trangThai = TrangThaiNghe.DUNG
        private set
    @Volatile private var dangGui = false
    private var dangDoc = false
    private var daDong = false
    private var huyNgheLai: (() -> Unit)? = null
    private var huyPing: (() -> Unit)? = null
    private var coChu = false

    init { kenh.nghe = { khiCoTin(it) } }

    override fun batDau() {
        if (daDong || (trangThai != TrangThaiNghe.DUNG && trangThai != TrangThaiNghe.LOI)) return
        if (!khoa.lay(this)) { datTrangThai(TrangThaiNghe.LOI, PhienNghe.MA_KHOA_BAN); return }
        if (!mic.batDau { pcm -> if (dangGui) kenh.guiAm(pcm) }) { datTrangThai(TrangThaiNghe.LOI, "mic_loi"); return }
        henPing()
        vaoNghe()
    }

    override fun dung() {
        if (daDong) return
        daDong = true
        dongHet()
        xoaChu()
        kenh.gui(mapOf("type" to "bye"))
        kenh.dong()
        datTrangThai(TrangThaiNghe.DUNG)
    }

    override fun tamDung() {
        if (trangThai != TrangThaiNghe.NGHE && trangThai != TrangThaiNghe.TAM_NGHI_KHI_DOC) return
        ngungGui()
        datTrangThai(TrangThaiNghe.TAM_DUNG)
    }

    override fun tiepTuc() {
        if (trangThai != TrangThaiNghe.TAM_DUNG) return
        if (!khoa.lay(this)) { datTrangThai(TrangThaiNghe.LOI, PhienNghe.MA_KHOA_BAN); return }
        vaoNghe()
    }

    override fun datDangDoc(doc: Boolean) {
        dangDoc = doc
        if (!cfg.halfDuplex || trangThai == TrangThaiNghe.DUNG || trangThai == TrangThaiNghe.TAM_DUNG ||
            trangThai == TrangThaiNghe.LOI) return
        if (doc) {
            ngungGui()
            datTrangThai(TrangThaiNghe.TAM_NGHI_KHI_DOC)
        } else if (trangThai == TrangThaiNghe.TAM_NGHI_KHI_DOC) {
            datTrangThai(TrangThaiNghe.NGHE)
            huyNgheLai?.invoke()
            huyNgheLai = henGio.hen(cfg.duoiVongMs) { huyNgheLai = null; if (trangThai == TrangThaiNghe.NGHE) moGui() }
        }
    }

    private fun vaoNghe() {
        if (dangDoc && cfg.halfDuplex) { ngungGui(); datTrangThai(TrangThaiNghe.TAM_NGHI_KHI_DOC); return }
        datTrangThai(TrangThaiNghe.NGHE)
        moGui()
    }

    private fun moGui() { kenh.gui(mapOf("type" to "listen", "on" to true)); dangGui = true }

    private fun ngungGui() {
        xoaChu()
        huyNgheLai?.invoke(); huyNgheLai = null
        if (dangGui || trangThai == TrangThaiNghe.NGHE) kenh.gui(mapOf("type" to "listen", "on" to false))
        dangGui = false
    }

    private fun henPing() {
        huyPing = henGio.hen(pingMs) {
            huyPing = null
            if (daDong) return@hen
            if (!dangGui) kenh.gui(mapOf("type" to "ping"))
            henPing()
        }
    }

    private fun khiCoTin(e: SuKienCap) {
        if (daDong) return
        when (e) {
            is SuKienCap.Tam -> {
                val chu = e.text.trim()
                if (chu.isNotEmpty() && trangThai == TrangThaiNghe.NGHE && dangGui) { coChu = true; chuDangNghe(chu) }
            }
            is SuKienCap.BoQua -> xoaChu()
            is SuKienCap.Chot -> {
                xoaChu()
                val chu = e.text.trim()
                if (chu.isNotEmpty() && trangThai != TrangThaiNghe.DUNG) guiLuot(Luot(chu, e.by, 1))
            }
            is SuKienCap.Dong -> {
                daDong = true
                dongHet()
                xoaChu()
                datTrangThai(TrangThaiNghe.LOI, "cap_mat")
                mat()
            }
            else -> {}
        }
    }

    private fun xoaChu() { if (coChu) { coChu = false; chuDangNghe(null) } }

    private fun dongHet() {
        dangGui = false
        huyNgheLai?.invoke(); huyNgheLai = null
        huyPing?.invoke(); huyPing = null
        mic.dung()
    }

    private fun datTrangThai(t: TrangThaiNghe, ma: String? = null) {
        trangThai = t
        if (t == TrangThaiNghe.DUNG || t == TrangThaiNghe.LOI) khoa.tra(this)
        baoTrangThai(t, ma)
    }
}

/**
 * Chọn đường nghe (mục 5.2): bắt đầu thì thử cáp; được thì PhienNgheCap, không thì [may] (PhienNghe). Mất cáp thì đổi
 * ngay sang [may] (lượt đang dở bị bỏ). Đang ở [may] thì cứ thuLaiMs thử lại cáp, chỉ đổi khi [may] đang NGHE và không
 * còn đoạn chưa gửi. Giữ trạng thái tạm dừng / đang đọc của người dùng khi đổi đường.
 */
class ChonDuongNghe(
    private val henGio: HenGio,
    /** Thử nối cáp, bất đồng bộ; gọi lại trên luồng chính với kênh đã sẵn sàng hoặc null kèm lý do. */
    private val thuCap: (ketQua: (KenhCap?, String?) -> Unit) -> Unit,
    /** Tạo phiên nghe qua cáp trên kênh; [mat] gọi khi mất cáp. */
    private val taoCap: (kenh: KenhCap, mat: () -> Unit) -> NguonNghe,
    private val may: NguonNghe,
    private val baoDuong: (DuongNghe, String?) -> Unit,
    private val dangCoDoan: () -> Boolean = { false },
    private val thuLaiMs: Long = 10_000,
) : NguonNghe {
    var duong: DuongNghe? = null
        private set
    private var hienTai: NguonNghe? = null
    private var muon = false
    private var dangThu = false
    private var nguoiDungTamDung = false
    private var dangDoc = false
    private var huyThuLai: (() -> Unit)? = null

    override val trangThai: TrangThaiNghe get() = hienTai?.trangThai ?: TrangThaiNghe.DUNG

    override fun batDau() {
        if (muon && hienTai != null && hienTai!!.trangThai != TrangThaiNghe.DUNG) {
            hienTai!!.batDau()                                   // LOI → thử lại trên đường hiện tại
            return
        }
        muon = true
        nguoiDungTamDung = false
        thu { kenh, lyDo -> if (kenh != null) sangCap(kenh) else sangMay(lyDo ?: "khong_co_cap") }
    }

    override fun dung() {
        muon = false
        huyThuLai?.invoke(); huyThuLai = null
        hienTai?.dung()
        hienTai = null
    }

    override fun tamDung() { nguoiDungTamDung = true; hienTai?.tamDung() }
    override fun tiepTuc() { nguoiDungTamDung = false; hienTai?.tiepTuc() }
    override fun datDangDoc(doc: Boolean) { dangDoc = doc; hienTai?.datDangDoc(doc) }

    private fun thu(xong: (KenhCap?, String?) -> Unit) {
        if (dangThu) return
        dangThu = true
        thuCap { kenh, lyDo ->
            dangThu = false
            if (!muon) { kenh?.dong(); return@thuCap }
            xong(kenh, lyDo)
        }
    }

    private fun sangCap(kenh: KenhCap) {
        huyThuLai?.invoke(); huyThuLai = null
        hienTai?.dung()
        lateinit var c: NguonNghe
        c = taoCap(kenh) { if (hienTai === c && muon) sangMay("mat_cap") }
        chay(c, DuongNghe.CAP, null)
    }

    private fun sangMay(lyDo: String) {
        if (hienTai !== may) {
            hienTai?.dung()
            chay(may, DuongNghe.MAY, lyDo)
        }
        henThuLai()
    }

    private fun chay(n: NguonNghe, d: DuongNghe, lyDo: String?) {
        hienTai = n
        duong = d
        baoDuong(d, lyDo)
        n.datDangDoc(dangDoc)
        n.batDau()
        if (nguoiDungTamDung) n.tamDung()
    }

    private fun henThuLai() {
        huyThuLai?.invoke()
        huyThuLai = henGio.hen(thuLaiMs) {
            huyThuLai = null
            if (!muon || hienTai !== may) return@hen
            thu { kenh, _ ->
                when {
                    kenh == null -> henThuLai()
                    hienTai !== may || may.trangThai != TrangThaiNghe.NGHE || dangCoDoan() -> { kenh.dong(); henThuLai() }
                    else -> sangCap(kenh)
                }
            }
        }
    }
}
