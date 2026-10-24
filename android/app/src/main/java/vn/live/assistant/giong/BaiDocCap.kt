package vn.live.assistant.giong

// L-61 bài thử đường cáp (lead 11:21, docs/spike/android-stt-usb-thu.md): chủ dự án đọc bộ WER 30 câu / 379 từ
// (docs/spec/g2-wer-script.tsv) vào micro A06, âm qua cáp tới /stt (Whisper + VAD + L-17 trên PC), chữ của từng lượt về
// điện thoại. Mỗi câu gửi 'profile' theo hồ sơ của câu (như wer_session trên PC: prompt hồ sơ, không đưa câu chuẩn vào
// prompt). Mốc đo bằng đồng hồ ĐIỆN THOẠI (không trộn đồng hồ PC, PO ac13f66). Thuần Kotlin để test JVM; màn A2 nút 5
// chạy bản Android (KenhCapWs + MicAndroid).

data class CauThu(val id: String, val hoSo: String, val chu: String) {
    companion object {
        /** Đọc TSV id/profile/reference (dòng đầu là tiêu đề). */
        fun docTsv(s: String): List<CauThu> = s.lines().drop(1).mapNotNull { d ->
            val c = d.split('\t')
            if (c.size >= 3 && c[0].isNotBlank()) CauThu(c[0].trim(), c[1].trim(), c[2].trim()) else null
        }
    }
}

/** loai: final | rejected | het_han (không nghe thấy gì trong hạn) | mat_cap. Các mốc tính từ lúc câu hiện (ms). */
data class KetQuaCauThu(
    val id: String, val hoSo: String, val text: String, val by: String?, val loai: String,
    val coTiengMs: Long?, val hetTiengMs: Long?, val chotMs: Long?, val guiNgayMs: Long?,
    /** Chỉ mã STT; null nếu không phải rejected. Không giữ lý do tự do từ kênh. */
    val lyDo: String? = null,
)

// server/voice/stt.py Reject + session.py stt_error. Mã mới/lạ không được chép vào kết quả.
private val MA_TU_CHOI_CAP = setOf("empty", "too_short", "no_speech", "low_confidence", "hallucination", "stt_error")

class BaiDocCap(
    private val kenh: KenhCap,
    private val mic: MicCap,
    private val henGio: HenGio,
    private val dongHo: () -> Long,
    private val cau: List<CauThu>,
    private val choTruocMs: Long = 1500,      // hiện câu rồi mới mở nghe, để chủ dự án kịp đọc câu
    private val nghiSauMs: Long = 1000,
    private val hanMoiCauMs: Long = 30_000,
    /** Chỉ A2 cờ riêng bật và ready.record_test=true. Không tự bật theo case hoặc hồ sơ. */
    private val recordTest: Boolean = false,
    /** Câu đang đọc (null khi xong) và dòng tiến độ. */
    private val hien: (CauThu?, String) -> Unit,
    private val xong: (List<KetQuaCauThu>) -> Unit,
) {
    init { require(!recordTest || GhiAmBaiCap.boCauHopLe(cau)) { "invalid_record_test_cases" } }
    private val kq = mutableListOf<KetQuaCauThu>()
    @Volatile private var dangGui = false
    private var i = -1
    private var t0 = 0L
    private var coTieng: Long? = null
    private var hetTieng: Long? = null
    private var guiNgay: Long? = null
    private var huyHen: (() -> Unit)? = null
    private var daXong = false

    fun batDau() {
        kenh.nghe = { khiCoTin(it) }
        if (!mic.batDau { pcm -> if (dangGui) kenh.guiAm(pcm) }) { ketThuc("mic_loi"); return }
        kenh.gui(mapOf("type" to "listen", "on" to false))
        cauKe()
    }

    /** Nút "Gửi câu này": chốt lượt ngay (commit by key), không chờ 5 s im. */
    fun guiNgay() {
        if (daXong || !dangGui || guiNgay != null) return
        guiNgay = dongHo() - t0
        kenh.gui(mapOf("type" to "commit"))
    }

    fun dung() = ketThuc("dung")

    private fun cauKe() {
        huyHen?.invoke(); huyHen = null
        if (++i >= cau.size) { ketThuc(null); return }
        val c = cau[i]
        t0 = dongHo(); coTieng = null; hetTieng = null; guiNgay = null
        kenh.gui(linkedMapOf<String, Any?>("type" to "profile", "profile" to c.hoSo).apply {
            if (recordTest) put("case_id", c.id)
        })
        hien(c, "Câu ${i + 1}/${cau.size} (${c.id})")
        huyHen = henGio.hen(choTruocMs) {
            huyHen = null
            kenh.gui(mapOf("type" to "listen", "on" to true))
            dangGui = true
            huyHen = henGio.hen(hanMoiCauMs) { huyHen = null; ghi("", null, "het_han") }
        }
    }

    private fun khiCoTin(e: SuKienCap) {
        if (daXong || i !in cau.indices) return
        when (e) {
            is SuKienCap.CoTieng -> if (coTieng == null) coTieng = dongHo() - t0
            is SuKienCap.Cho -> if (e.conLaiMs != null && hetTieng == null) hetTieng = dongHo() - t0
            is SuKienCap.Chot -> if (dangGui) ghi(e.text, e.by, "final")
            is SuKienCap.BoQua -> if (dangGui) ghi("", null, "rejected", e.lyDo)
            is SuKienCap.Dong -> ketThuc("mat_cap")
            else -> {}
        }
    }

    private fun ghi(text: String, by: String?, loai: String, lyDo: String? = null) {
        dangGui = false
        huyHen?.invoke(); huyHen = null
        kenh.gui(mapOf("type" to "listen", "on" to false))
        val c = cau[i]
        kq += KetQuaCauThu(c.id, c.hoSo, text.trim(), by, loai, coTieng, hetTieng,
            if (loai == "final" || loai == "rejected") dongHo() - t0 else null, guiNgay,
            if (loai == "rejected") lyDo?.takeIf { it in MA_TU_CHOI_CAP } ?: "unknown" else null)
        huyHen = henGio.hen(nghiSauMs) { huyHen = null; cauKe() }
    }

    private fun ketThuc(lyDo: String?) {
        if (daXong) return
        daXong = true
        dangGui = false
        huyHen?.invoke(); huyHen = null
        if (lyDo != null && i in cau.indices && kq.size == i) {
            val c = cau[i]; kq += KetQuaCauThu(c.id, c.hoSo, "", null, lyDo, coTieng, hetTieng, null, guiNgay)
        }
        mic.dung()
        if (lyDo != "mat_cap") kenh.gui(mapOf("type" to "bye"))
        kenh.dong()
        hien(null, if (lyDo == null) "Xong ${kq.size} câu" else "Dừng ($lyDo) sau ${kq.size} câu")
        xong(kq.toList())
    }
}
