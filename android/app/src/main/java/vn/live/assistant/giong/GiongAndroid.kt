package vn.live.assistant.giong

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.ModelDownloadListener
import android.speech.RecognitionSupport
import android.speech.RecognitionSupportCallback
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import java.util.concurrent.Executors

// A3 (L-58, la-voice): bản Android thật của NhanDangTrenMay / MayDoc. Chỉ đường TRÊN MÁY: createOnDeviceSpeechRecognizer,
// giọng TTS đã cài không cần mạng. Không quyền INTERNET. Mọi callback chuyển về luồng chính trước khi báo ra ngoài.
// Logic trạng thái/chọn giọng/cắt đoạn nằm ở MayGoi/ChonGiong/DocTheoDoan (test JVM); file này chỉ nối API.

interface NhanDangTrenMay {
    fun kiemHoTro(ngonNgu: String, xong: (HoTro) -> Unit)
    fun taiGoi(ngonNgu: String, nghe: (SuKienTai) -> Unit)
}

private val chinh = Handler(Looper.getMainLooper())

/** Cho DocTheoDoan.giaoQua: client brain gọi từ luồng mạng, việc chạy trên luồng chính theo thứ tự. */
val chayTrenLuongChinh: (() -> Unit) -> Unit = { viec -> chinh.post(viec) }

internal fun yDinhNhanDang(ngonNgu: String): Intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
    putExtra(RecognizerIntent.EXTRA_LANGUAGE, ngonNgu)
    putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
}

internal fun tenLoiNhanDang(code: Int): String = when (code) {
    SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE -> "language_unavailable"
    SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED -> "language_not_supported"
    SpeechRecognizer.ERROR_SERVER_DISCONNECTED -> "server_disconnected"
    SpeechRecognizer.ERROR_CANNOT_CHECK_SUPPORT -> "cannot_check_support"
    SpeechRecognizer.ERROR_NETWORK -> "network"
    SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "insufficient_permissions"
    SpeechRecognizer.ERROR_NO_MATCH -> "no_match"
    SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "speech_timeout"
    SpeechRecognizer.ERROR_RECOGNIZER_BUSY -> "busy"
    SpeechRecognizer.ERROR_CLIENT -> "client"
    else -> "error_$code"
}

class NhanDangAndroid(private val ctx: Context) : NhanDangTrenMay {
    private val chay = Executors.newSingleThreadExecutor()

    override fun kiemHoTro(ngonNgu: String, xong: (HoTro) -> Unit) {
        chinh.post {
            if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(ctx)) { xong(HoTro(coTrenMay = false)); return@post }
            val rec = SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx)
            rec.checkRecognitionSupport(yDinhNhanDang(ngonNgu), chay, object : RecognitionSupportCallback {
                override fun onSupportResult(s: RecognitionSupport) = chinh.post {
                    rec.destroy()
                    xong(HoTro(true, s.installedOnDeviceLanguages, s.pendingOnDeviceLanguages, s.supportedOnDeviceLanguages))
                }.let {}

                override fun onError(error: Int) = chinh.post {
                    rec.destroy()
                    xong(HoTro(true, loi = tenLoiNhanDang(error)))
                }.let {}
            })
        }
    }

    /** Dịch vụ nhận dạng của Google tải gói (có thể hỏi xác nhận trên máy, cần mạng một lần); app không có INTERNET. */
    override fun taiGoi(ngonNgu: String, nghe: (SuKienTai) -> Unit) {
        chinh.post {
            val rec = SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx)
            val bao = { e: SuKienTai, het: Boolean -> chinh.post { if (het) rec.destroy(); nghe(e) }.let {} }
            rec.triggerModelDownload(yDinhNhanDang(ngonNgu), chay, object : ModelDownloadListener {
                override fun onProgress(completedPercent: Int) = bao(SuKienTai.TienDo(completedPercent), false)
                override fun onSuccess() = bao(SuKienTai.Xong, true)
                override fun onScheduled() = bao(SuKienTai.DaLenLich, true)
                override fun onError(error: Int) = bao(SuKienTai.Loi(tenLoiNhanDang(error)), true)
            })
        }
    }
}

/** HenGio thật: postDelayed trên luồng chính. */
object HenGioAndroid : HenGio {
    override fun hen(ms: Long, viec: () -> Unit): () -> Unit {
        val r = Runnable(viec)
        chinh.postDelayed(r, ms)
        return { chinh.removeCallbacks(r) }
    }
}

/** Bộ nhận dạng TRÊN MÁY dùng lại một đối tượng cho cả phiên (tạo lại ngay sau destroy làm server_disconnected xen kẽ,
 *  A06 23:20). Nghe micro (RECORD_AUDIO), có kết quả tạm. Gọi trên luồng chính; dong() khi kết thúc phiên. */
/** Đổi callback của SpeechRecognizer ở chế độ phân đoạn thành SuKienNhan (thuần Kotlin, test JVM). A06 lần 6:
 *  stopListening kết thúc phiên phân đoạn bằng ERROR_CLIENT thay vì onEndOfSegmentedSession → đã có đoạn thì coi
 *  "client" là hết phiên, không phải lỗi. */
class DoiSuKienPhanDoan(private val phat: (SuKienNhan) -> Unit) {
    private var coDoan = false
    fun batDauPhien() { coDoan = false }
    fun doan(text: String?) {
        val t = text?.trim().orEmpty()
        if (t.isNotEmpty()) { coDoan = true; phat(SuKienNhan.Doan(t)) }
    }
    fun hetPhien() = phat(SuKienNhan.Xong(""))
    fun loi(ma: String) = phat(if (coDoan && ma == "client") SuKienNhan.Xong("") else SuKienNhan.Loi(ma))
}

/** phanDoan (lead 10:44): phiên micro ở chế độ phân đoạn EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, phiên giữ ít nhất
 *  [phienToiThieuMs]; đoạn trả ở mỗi lần ngừng. Mặc định tắt tới khi đo micro (nút 4b ở A2). */
class BoNhanDangAndroid(ctx: Context, private val ngonNgu: String = "vi-VN", private val phanDoan: Boolean = false,
                        private val phienToiThieuMs: Long = 60_000) : BoNhanDang {
    override var nghe: ((SuKienNhan) -> Unit)? = null
    private val rec = SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx)
    private val doi = DoiSuKienPhanDoan { e -> nghe?.invoke(e) }

    init {
        rec.setRecognitionListener(object : android.speech.RecognitionListener {
            override fun onReadyForSpeech(p: Bundle?) {}
            override fun onBeginningOfSpeech() { nghe?.invoke(SuKienNhan.CoTieng) }
            override fun onRmsChanged(v: Float) {}
            override fun onBufferReceived(b: ByteArray?) {}
            override fun onEndOfSpeech() {}
            override fun onEvent(t: Int, p: Bundle?) {}
            override fun onPartialResults(p: Bundle?) {
                p?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.let { nghe?.invoke(SuKienNhan.Tam(it)) }
            }
            override fun onResults(r: Bundle?) {
                nghe?.invoke(SuKienNhan.Xong(r?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""))
            }
            override fun onSegmentResults(b: Bundle) {
                doi.doan(b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull())
            }
            override fun onEndOfSegmentedSession() = doi.hetPhien()
            override fun onError(error: Int) = doi.loi(tenLoiNhanDang(error))
        })
    }

    override fun batDau() {
        doi.batDauPhien()
        rec.startListening(yDinhNhanDang(ngonNgu).apply {
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
            if (phanDoan) {
                putExtra(RecognizerIntent.EXTRA_SEGMENTED_SESSION, RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS)
                putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, phienToiThieuMs)
            }
        })
    }

    override fun dung() { rec.cancel() }

    fun dong() { rec.destroy() }
}

/** TextToSpeech đọc theo hàng đợi (QUEUE_ADD), báo CoAm / Xong / Loi theo utteranceId. Gọi khoiTao trước khi dùng. */
class MayDocAndroid(private val ctx: Context, sanSang: (MayDocAndroid, List<GiongInfo>) -> Unit) : MayDoc {
    override var nghe: ((SuKienDoc) -> Unit)? = null
    private val coAm = mutableSetOf<String>()
    /** false khi engine báo lỗi khởi tạo (status != SUCCESS). */
    var khoiTaoDuoc = false
        private set
    private var xongLamNong: (() -> Unit)? = null
    private val tts: TextToSpeech = TextToSpeech(ctx) { status ->
        chinh.post { khoiTaoDuoc = status == TextToSpeech.SUCCESS; sanSang(this, if (khoiTaoDuoc) dsGiong() else emptyList()) }
    }

    companion object {
        private const val ID_LAM_NONG = "la-lam-nong"
        private const val LAM_NONG_TOI_DA_MS = 3000L

        /** Cổng đọc dùng cho phiên (lead 23:49): chọn giọng offline (ChonGiong, giữ giọng đã lưu nếu còn), làm nóng engine,
         *  rồi báo SanSang; không có giọng offline → KhongCoGiongOffline; engine/đặt giọng lỗi → Loi. */
        fun taoCong(ctx: Context, choToiDaMs: Long = 5000, giongDaLuu: String? = null,
                    bao: (TrangThaiGiong) -> Unit = {}): Pair<CongDoc, MayDocAndroid> {
            lateinit var cong: CongDoc
            val may = MayDocAndroid(ctx.applicationContext) { m, ds ->
                if (!m.khoiTaoDuoc) { cong.capNhat(TrangThaiGiong.Loi("init")); return@MayDocAndroid }
                val g = ChonGiong.chon(ChonGiong.trenMay(ds), giongDaLuu)
                when {
                    g == null -> cong.capNhat(TrangThaiGiong.KhongCoGiongOffline)
                    !m.datGiong(g.ma) -> cong.capNhat(TrangThaiGiong.Loi("set_voice"))
                    else -> m.lamNong { cong.capNhat(TrangThaiGiong.SanSang(g)) }
                }
            }
            cong = CongDoc(may, HenGioAndroid, choToiDaMs, bao)
            return cong to may
        }
    }

    /** Tổng hợp một câu ngắn ra file tạm trong cache (KHÔNG phát loa) để nạp engine/giọng; xong hoặc quá 3 s thì gọi
     *  `xong` (làm nóng chỉ là cố gắng, không chặn phiên). File xoá ngay. Sự kiện của câu làm nóng không đi ra ngoài. */
    fun lamNong(xong: () -> Unit) {
        var daGoi = false
        val mot = { if (!daGoi) { daGoi = true; xongLamNong = null; java.io.File(ctx.cacheDir, "$ID_LAM_NONG.wav").delete(); xong() } }
        xongLamNong = mot
        val r = tts.synthesizeToFile("Xin chào.", Bundle(), java.io.File(ctx.cacheDir, "$ID_LAM_NONG.wav"), ID_LAM_NONG)
        if (r != TextToSpeech.SUCCESS) { mot(); return }
        chinh.postDelayed({ mot() }, LAM_NONG_TOI_DA_MS)
    }

    init {
        tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            private fun am(id: String?) =
                chinh.post { if (id != null && id != ID_LAM_NONG && coAm.add(id)) nghe?.invoke(SuKienDoc.CoAm(id)) }.let {}
            override fun onStart(id: String?) = am(id)
            override fun onAudioAvailable(id: String?, audio: ByteArray?) = am(id)
            override fun onDone(id: String?) = chinh.post {
                if (id == ID_LAM_NONG) xongLamNong?.invoke() else if (id != null) nghe?.invoke(SuKienDoc.Xong(id))
            }.let {}
            @Deprecated("API cũ")
            override fun onError(id: String?) = onError(id, -1)
            override fun onError(id: String?, code: Int) = chinh.post {
                if (id == ID_LAM_NONG) xongLamNong?.invoke() else if (id != null) nghe?.invoke(SuKienDoc.Loi(id, "tts_$code"))
            }.let {}
        })
    }

    fun dsGiong(): List<GiongInfo> = (tts.voices ?: emptySet()).map {
        GiongInfo(it.name, it.locale.toLanguageTag(), it.isNetworkConnectionRequired,
            it.features?.contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED) == true, it.quality)
    }

    /** Chỉ nhận giọng đã chọn qua ChonGiong.trenMay (không cần mạng, đã cài). */
    fun datGiong(ma: String): Boolean {
        val v = tts.voices?.firstOrNull { it.name == ma && !it.isNetworkConnectionRequired } ?: return false
        return tts.setVoice(v) == TextToSpeech.SUCCESS
    }

    override fun doc(id: String, doan: String) {
        val r = tts.speak(doan, TextToSpeech.QUEUE_ADD, Bundle(), id)
        if (r != TextToSpeech.SUCCESS) chinh.post { nghe?.invoke(SuKienDoc.Loi(id, "speak_$r")) }
    }

    override fun dung() { tts.stop() }

    fun dong() { tts.stop(); tts.shutdown() }
}
