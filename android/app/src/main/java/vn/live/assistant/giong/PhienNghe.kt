package vn.live.assistant.giong

// A3 (L-58, la-voice, lead 23:38): nghe liên tục bằng bộ nhận dạng trên máy và gộp thành lượt theo L-17 BẢN THÍCH NGHI.
// Thuần Kotlin (bộ nhận dạng, hẹn giờ, đồng hồ truyền vào) để test JVM; bản Android thật: BoNhanDangAndroid.
//
// Khác bản máy tính (server/voice/session.py):
// - Máy tính có VAD Silero riêng, Whisper chạy trên cả lượt; ở đây bộ nhận dạng của Google tự chốt từng đoạn khi im
//   ~1,5 s (A06 23:28, p50 1584 ms) và chỉ nghe một đoạn mỗi lần startListening. PhienNghe khởi động lại sau MỖI đoạn
//   (không chạy chồng, nghỉ nghiGiuaLanMs vì tạo lại ngay làm server_disconnected xen kẽ, A06 23:20) và GỘP các đoạn.
// - Im imGuiMs tính từ lúc đoạn cuối có kết quả, mà bộ nhận dạng đã chờ ~1,5 s sau khi hết tiếng mới trả. Sửa sau A3
//   21:16 (2b40693: 0 lượt, chủ dự án ngừng 5–6 s): mặc định 3500 (lead 21:25) để tổng im ≈ 5 s như
//   end_of_turn_silence_ms. Chỉ CHỮ MỚI (kết quả tạm có chữ khác trước) mới huỷ hẹn: onBeginningOfSpeech (CoTieng) bắn
//   cả với tiếng nền nên không huỷ; lần nghe kết thúc không ra chữ thì không đẩy lùi hẹn đang chạy. Nếu không, tiếng nền
//   ở mỗi lần nghe lại huỷ rồi hẹn lại từ đầu → lượt không bao giờ được gửi.
// - Lời chốt "xong"/"hết": giữ đúng regex commit_re của máy tính (đứng riêng ở đầu hoặc sau dấu câu). Google thường
//   trả chữ KHÔNG dấu câu, nên thêm: cả một đoạn kết quả chỉ là lời chốt (người dùng ngừng rồi nói riêng "xong") cũng
//   tính. "làm xong rồi" ở giữa câu không dấu thì không chốt.
// - Không có STT sớm, soạn sẵn (L-17/L-22) hay speech_resume: lượt chỉ gửi khi chốt.
// - Chế độ phân đoạn (lead 10:44, A06 lần 6: chốt nhanh hơn ~1 s, cùng WER): một phiên trả nhiều Doan; mỗi Doan vào
//   gộp lượt như một đoạn, phiên vẫn chạy; hết phiên (Xong) thì nghe lại như thường. Bộ nhận dạng Android: DoiSuKienPhanDoan.
// - Khoá KhoaNhanDang.CHUNG (lead 23:53): giữ từ batDau tới DUNG/LOI (kể cả lúc tạm nghỉ khi đọc, tạm dừng), để phép
//   thử A2 không chạy chồng. Khoá đang bị chủ khác giữ thì batDau vào LOI "nhan_dang_dang_ban", không gọi bộ nhận dạng.
// - half_duplex (mặc định khi không dùng tai nghe, L-09): đang đọc thì dừng hẳn bộ nhận dạng, đọc xong chờ duoiVongMs
//   (echo_tail_ms 300) mới nghe lại. Tai nghe: vẫn nghe khi đang đọc (chưa có nói chen trên Android, chưa đo).

/** Sự kiện từ bộ nhận dạng (một lần startListening). Xong.text có thể rỗng: dùng kết quả tạm cuối (A06 23:28). */
sealed class SuKienNhan {
    object CoTieng : SuKienNhan()
    data class Tam(val text: String) : SuKienNhan()
    /** Một đoạn của phiên phân đoạn (onSegmentResults); phiên chưa kết thúc. */
    data class Doan(val text: String) : SuKienNhan()
    data class Xong(val text: String) : SuKienNhan()
    data class Loi(val ma: String) : SuKienNhan()
}

interface BoNhanDang {
    var nghe: ((SuKienNhan) -> Unit)?
    fun batDau()
    fun dung()
}

/** Hẹn giờ trên luồng chính; trả hàm huỷ. Test dùng bản giả chạy tay. */
fun interface HenGio {
    fun hen(ms: Long, viec: () -> Unit): () -> Unit
}

data class CauHinhNghe(
    val imGuiMs: Long = 3500,
    val nghiGiuaLanMs: Long = 300,
    val duoiVongMs: Long = 300,
    val halfDuplex: Boolean = true,
    val tuChot: List<String> = listOf("xong", "hết"),
    val loiLienTiepToiDa: Int = 5,
)

enum class TrangThaiNghe { DUNG, NGHE, TAM_NGHI_KHI_DOC, TAM_DUNG, LOI }

data class Luot(val text: String, val by: String, val soDoan: Int)   // by: "silence" | "word"

private val LOI_DUNG_HAN = setOf("language_unavailable", "language_not_supported", "insufficient_permissions")

class PhienNghe(
    private val bo: BoNhanDang,
    private val henGio: HenGio,
    private val cfg: CauHinhNghe = CauHinhNghe(),
    private val guiLuot: (Luot) -> Unit,
    private val baoTrangThai: (TrangThaiNghe, String?) -> Unit = { _, _ -> },
    private val khoa: KhoaNhanDang = KhoaNhanDang.CHUNG,
    /** Nhật ký số (logcat LA-A3): sự kiện nhận dạng, hẹn/huỷ chốt, mã lỗi. KHÔNG ghi chữ, chỉ số ký tự. */
    private val nhatKy: (String) -> Unit = {},
) : NguonNghe {
    private val words = cfg.tuChot.joinToString("|") { Regex.escape(it) }.ifEmpty { "(?!)" }
    private val commitRe = Regex("(?:^|(?<=[.,!?…;:]))\\s*(?:$words)(?:\\s+rồi)?\\s*[.!?…]*\\s*$", RegexOption.IGNORE_CASE)
    private val chiTuChot = Regex("^\\s*(?:$words)(?:\\s+rồi)?\\s*[.!?…]*\\s*$", RegexOption.IGNORE_CASE)

    override var trangThai = TrangThaiNghe.DUNG
        private set
    /** Còn đoạn đã nhận chưa gửi thành lượt (ChonDuongNghe chưa đổi sang cáp lúc này). */
    val dangCoDoan: Boolean get() = doan.isNotEmpty()
    private var dangLang = false          // đang có một lần startListening chưa kết thúc
    private var dangDoc = false
    private val doan = mutableListOf<String>()
    private var tamCuoi = ""
    private var huyIm: (() -> Unit)? = null
    private var huyKhoiDong: (() -> Unit)? = null
    private var loiLienTiep = 0

    init { bo.nghe = { khiCoSuKien(it) } }

    override fun batDau() {
        if (trangThai != TrangThaiNghe.DUNG && trangThai != TrangThaiNghe.LOI) return
        if (!khoa.lay(this)) { datTrangThai(TrangThaiNghe.LOI, MA_KHOA_BAN); return }
        loiLienTiep = 0
        vaoNghe()
    }

    override fun dung() { huyHet(); doan.clear(); datTrangThai(TrangThaiNghe.DUNG) }

    /** Người dùng tạm dừng nghe: bỏ đoạn đang dở (như set_listening(False) của máy tính). Chỉ khi đang nghe/tạm nghỉ khi
     *  đọc; từ DUNG/LOI thì bỏ qua (QA review 99dd68d: LOI → TAM_DUNG → tiepTuc từng vượt khoá). */
    override fun tamDung() {
        if (trangThai != TrangThaiNghe.NGHE && trangThai != TrangThaiNghe.TAM_NGHI_KHI_DOC) return
        huyHet(); doan.clear(); datTrangThai(TrangThaiNghe.TAM_DUNG)
    }

    override fun tiepTuc() {
        if (trangThai != TrangThaiNghe.TAM_DUNG) return
        if (!khoa.lay(this)) { datTrangThai(TrangThaiNghe.LOI, MA_KHOA_BAN); return }   // phòng thủ: TAM_DUNG vẫn giữ khoá
        vaoNghe()
    }

    /** NGHE ngay, hoặc TAM_NGHI_KHI_DOC nếu trợ lý đang đọc và half_duplex. */
    private fun vaoNghe() {
        if (dangDoc && cfg.halfDuplex) { datTrangThai(TrangThaiNghe.TAM_NGHI_KHI_DOC); return }
        datTrangThai(TrangThaiNghe.NGHE)
        nghe()
    }

    /** Gọi khi trợ lý bắt đầu / thôi đọc (DocTheoDoan). half_duplex: dừng nghe khi đọc, nghe lại sau đuôi vọng. */
    override fun datDangDoc(doc: Boolean) {
        dangDoc = doc
        // LOI cũng bỏ qua (QA review d427cfc): lỗi dừng hẳn chỉ thoát bằng batDau(), không tự nghe lại khi đọc xong
        if (!cfg.halfDuplex || trangThai == TrangThaiNghe.DUNG || trangThai == TrangThaiNghe.TAM_DUNG ||
            trangThai == TrangThaiNghe.LOI) return
        if (doc) {
            huyKhoiDong?.invoke(); huyKhoiDong = null
            if (dangLang) { bo.dung(); dangLang = false }
            datTrangThai(TrangThaiNghe.TAM_NGHI_KHI_DOC)
        } else if (trangThai == TrangThaiNghe.TAM_NGHI_KHI_DOC) {
            datTrangThai(TrangThaiNghe.NGHE)
            henKhoiDong(cfg.duoiVongMs)
        }
    }

    private fun nghe() {
        if (dangLang || trangThai != TrangThaiNghe.NGHE || (dangDoc && cfg.halfDuplex)) return
        dangLang = true
        tamCuoi = ""
        bo.batDau()
    }

    private fun henKhoiDong(ms: Long) {
        huyKhoiDong?.invoke()
        huyKhoiDong = henGio.hen(ms) { huyKhoiDong = null; nghe() }
    }

    private fun khiCoSuKien(e: SuKienNhan) {
        if (!dangLang) return                                 // sự kiện muộn sau khi đã dừng
        when (e) {
            // onBeginningOfSpeech bắn cả với tiếng nền: chỉ ghi, không huỷ hẹn chốt (A3 21:16)
            SuKienNhan.CoTieng -> nhatKy("nhan co_tieng doan=${doan.size} hen=${huyIm != null}")
            is SuKienNhan.Tam -> {
                // chỉ chữ MỚI mới là "nói tiếp": huỷ hẹn chốt, lượt chờ đoạn này
                if (e.text.isNotBlank() && e.text != tamCuoi) {
                    if (tamCuoi.isEmpty()) nhatKy("nhan tam_dau ky_tu=${e.text.length} huy_hen=${huyIm != null}")
                    tamCuoi = e.text
                    huyHenIm()
                }
            }
            is SuKienNhan.Doan -> {
                loiLienTiep = 0
                tamCuoi = ""                                  // chữ tạm sau đoạn này thuộc câu kế tiếp
                val chu = e.text.trim()
                nhatKy("nhan doan ky_tu=${chu.length}")
                if (chu.isNotEmpty()) themDoan(chu)
            }
            is SuKienNhan.Xong -> {
                dangLang = false
                loiLienTiep = 0
                val chu = e.text.ifBlank { tamCuoi }.trim()
                nhatKy("nhan xong ky_tu=${chu.length} cuoi_rong=${e.text.isBlank()}")
                if (chu.isNotEmpty()) themDoan(chu) else henImNeuThieu()
                henKhoiDong(cfg.nghiGiuaLanMs)
            }
            is SuKienNhan.Loi -> {
                dangLang = false
                nhatKy("nhan loi ma=${e.ma} lien_tiep=$loiLienTiep")
                // đã có chữ tạm của lần nghe này (rồi lỗi / hết giờ): giữ chữ, không bỏ phí
                val tam = tamCuoi.trim()
                if (tam.isNotEmpty() && e.ma !in LOI_DUNG_HAN) { tamCuoi = ""; themDoan(tam) }
                when {
                    e.ma in LOI_DUNG_HAN -> { huyHet(); datTrangThai(TrangThaiNghe.LOI, e.ma) }
                    e.ma == "no_match" || e.ma == "speech_timeout" -> { henImNeuThieu(); henKhoiDong(cfg.nghiGiuaLanMs) }   // im: nghe lại
                    ++loiLienTiep >= cfg.loiLienTiepToiDa -> { huyHet(); datTrangThai(TrangThaiNghe.LOI, e.ma) }
                    else -> { henImNeuThieu(); henKhoiDong(1000L * loiLienTiep) }               // busy/ngắt: lùi dần
                }
            }
        }
    }

    private fun themDoan(chu: String) {
        // lời chốt đứng riêng thành cả đoạn (Google không dấu câu) hoặc đúng regex máy tính ở cuối đoạn
        if (chiTuChot.matches(chu)) { gui("word"); return }
        val m = commitRe.find(chu)
        if (m != null) {
            val truoc = chu.substring(0, m.range.first).trimEnd(' ', ',', ';', ':')
            if (truoc.isNotEmpty()) doan += truoc
            gui("word")
            return
        }
        doan += chu
        huyHenIm()
        huyIm = henGio.hen(cfg.imGuiMs) { huyIm = null; gui("silence") }
        nhatKy("hen_chot ms=${cfg.imGuiMs} doan=${doan.size}")
    }

    private fun gui(by: String) {
        huyHenIm()
        if (doan.isEmpty()) return                            // chỉ nói "xong" khi chưa có gì: bỏ (như máy tính)
        val luot = Luot(doan.joinToString(" "), by, doan.size)
        doan.clear()
        nhatKy("chot by=$by doan=${luot.soDoan} ky_tu=${luot.text.length}")
        guiLuot(luot)
    }

    private fun huyHenIm() { huyIm?.invoke(); huyIm = null }

    /** QA review d427cfc: CoTieng/Tam đã huỷ hẹn im nhưng lần nghe đó kết thúc không ra chữ → hẹn lại đủ imGuiMs cho
     *  các đoạn đã có, không thì lượt treo tới khi người dùng nói tiếp. */
    private fun henImNeuThieu() {
        if (doan.isEmpty() || huyIm != null) return
        huyIm = henGio.hen(cfg.imGuiMs) { huyIm = null; gui("silence") }
    }

    private fun huyHet() {
        huyHenIm()
        huyKhoiDong?.invoke(); huyKhoiDong = null
        if (dangLang) { bo.dung(); dangLang = false }
    }

    private fun datTrangThai(t: TrangThaiNghe, ma: String? = null) {
        trangThai = t
        if (t == TrangThaiNghe.DUNG || t == TrangThaiNghe.LOI) khoa.tra(this)
        baoTrangThai(t, ma)
    }

    companion object {
        /** Mã lỗi khi khoá nhận dạng đang bị chủ khác (phép thử A2, bản PhienNghe khác) giữ. */
        const val MA_KHOA_BAN = "nhan_dang_dang_ban"
    }
}
