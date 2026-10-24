package vn.live.assistant.a2

import android.content.Context
import android.content.Intent
import android.media.AudioFormat
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.speech.ModelDownloadListener
import android.speech.RecognitionListener
import android.speech.RecognitionSupport
import android.speech.RecognitionSupportCallback
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.delay
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.util.concurrent.Executors

// A2 (L-58): nhận dạng tiếng Việt TRÊN MÁY của Android. Không quyền INTERNET; âm thanh chỉ là file tổng hợp
// tests/fixtures/tts do tools/a2-day.sh đẩy vào thư mục riêng của app (không dữ liệu data/wer). Mọi hàm gọi
// SpeechRecognizer chạy trên luồng chính (yêu cầu của Android).

const val NGON_NGU = "vi-VN"
const val TAN_SO = 16000

private val TEN_LOI = mapOf(
    SpeechRecognizer.ERROR_NETWORK_TIMEOUT to "network_timeout", SpeechRecognizer.ERROR_NETWORK to "network",
    SpeechRecognizer.ERROR_AUDIO to "audio", SpeechRecognizer.ERROR_SERVER to "server",
    SpeechRecognizer.ERROR_CLIENT to "client", SpeechRecognizer.ERROR_SPEECH_TIMEOUT to "speech_timeout",
    SpeechRecognizer.ERROR_NO_MATCH to "no_match", SpeechRecognizer.ERROR_RECOGNIZER_BUSY to "busy",
    SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS to "insufficient_permissions",
    SpeechRecognizer.ERROR_TOO_MANY_REQUESTS to "too_many_requests",
    SpeechRecognizer.ERROR_SERVER_DISCONNECTED to "server_disconnected",
    SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED to "language_not_supported",
    SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE to "language_unavailable",
    SpeechRecognizer.ERROR_CANNOT_CHECK_SUPPORT to "cannot_check_support",
    SpeechRecognizer.ERROR_CANNOT_LISTEN_TO_DOWNLOAD_EVENTS to "cannot_listen_to_download_events",
)

fun tenLoi(code: Int): String = TEN_LOI[code] ?: "error_$code"

private fun yDinh(): Intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
    putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
    putExtra(RecognizerIntent.EXTRA_LANGUAGE, NGON_NGU)
    putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
}

/** (1) Có nhận dạng trên máy không, và vi-VN đã cài / đang chờ / chỉ trực tuyến. Không tải gói nào. */
suspend fun kiemNhanDang(ctx: Context): JSONObject {
    val kq = JSONObject()
    kq.put("is_recognition_available", SpeechRecognizer.isRecognitionAvailable(ctx))
    val coTrenMay = SpeechRecognizer.isOnDeviceRecognitionAvailable(ctx)
    kq.put("is_on_device_recognition_available", coTrenMay)
    if (!coTrenMay) return kq
    val rec = try {
        SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx)
    } catch (e: Exception) {
        kq.put("create_on_device_error", e.javaClass.simpleName)
        return kq
    }
    val xong = CompletableDeferred<JSONObject>()
    val chay = Executors.newSingleThreadExecutor()
    try {
        rec.checkRecognitionSupport(yDinh(), chay, object : RecognitionSupportCallback {
            override fun onSupportResult(s: RecognitionSupport) {
                xong.complete(JSONObject().apply {
                    put("installed_on_device", JSONArray(s.installedOnDeviceLanguages))
                    put("pending_on_device", JSONArray(s.pendingOnDeviceLanguages))
                    put("supported_on_device", JSONArray(s.supportedOnDeviceLanguages))
                    put("online", JSONArray(s.onlineLanguages))
                })
            }

            override fun onError(error: Int) {
                xong.complete(JSONObject().put("error", tenLoi(error)))
            }
        })
        val ho = withTimeoutOrNull(10_000) { xong.await() } ?: JSONObject().put("error", "timeout")
        kq.put("support", ho)
        val ds = { k: String -> ho.optJSONArray(k)?.let { a -> (0 until a.length()).map { a.getString(it) } } ?: emptyList() }
        val laVi = { l: String -> l.lowercase().replace('_', '-').startsWith("vi") }
        kq.put("vi_installed_on_device", ds("installed_on_device").any(laVi))
        kq.put("vi_supported_on_device", ds("supported_on_device").any(laVi))
    } finally {
        rec.destroy()
        chay.shutdown()
    }
    return kq
}

/** Nút "Tải gói vi-VN": nhờ dịch vụ nhận dạng của Google tải gói vi-VN (API 34 có theo dõi tiến độ). App KHÔNG có
 *  quyền INTERNET; việc tải do dịch vụ hệ thống làm, có thể hiện xác nhận trên máy. Chờ tối đa 120 s rồi báo trạng thái. */
suspend fun taiGoiViet(ctx: Context, baoTienDo: (String) -> Unit): JSONObject {
    val kq = JSONObject()
    val rec = SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx)
    val xong = CompletableDeferred<Unit>()
    val chay = Executors.newSingleThreadExecutor()
    try {
        rec.triggerModelDownload(yDinh(), chay, object : ModelDownloadListener {
            override fun onProgress(completedPercent: Int) {
                kq.put("progress_percent", completedPercent)
                baoTienDo("Tải gói vi-VN: $completedPercent%")
            }
            override fun onSuccess() { kq.put("result", "success"); xong.complete(Unit) }
            override fun onScheduled() { kq.put("result", "scheduled"); xong.complete(Unit) }
            override fun onError(error: Int) { kq.put("result", "error").put("error", tenLoi(error)); xong.complete(Unit) }
        })
        if (withTimeoutOrNull(120_000) { xong.await() } == null) kq.put("result", "timeout_120s")
    } catch (e: Exception) {
        kq.put("result", "exception").put("error", e.javaClass.simpleName)
    } finally {
        rec.destroy()
        chay.shutdown()
    }
    return kq
}

/** Một lần nghe trên recognizer DÙNG LẠI (lần 2 trên A06 23:20: tạo recognizer mới ngay sau destroy làm xen kẽ
 *  server_disconnected). Ghi sự kiện để biết bộ nhận dạng có thật sự nghe thấy tiếng không: ready / bắt đầu tiếng /
 *  hết tiếng (ms từ lúc startListening), RMS lớn nhất và số lần, số kết quả tạm và kết quả tạm cuối. */
private suspend fun ngheMotLan(rec: SpeechRecognizer, intent: Intent, kq: JSONObject, sauKhiBatDau: () -> Unit = {},
                               timeoutMs: Long = 30_000): Long {
    val phanDoan = intent.getBooleanExtra(RecognizerIntent.EXTRA_SEGMENTED_SESSION, false)
    val doan = mutableListOf<String>()
    kq.put("segmented", phanDoan)
    val xong = CompletableDeferred<Unit>()
    val t0 = SystemClock.elapsedRealtime()
    var rmsMax = -100f
    var rmsN = 0
    var partialN = 0
    val ms = { SystemClock.elapsedRealtime() - t0 }
    rec.setRecognitionListener(object : RecognitionListener {
        override fun onReadyForSpeech(p: Bundle?) { kq.put("ready_ms", ms()) }
        override fun onBeginningOfSpeech() { if (!kq.has("begin_speech_ms")) kq.put("begin_speech_ms", ms()) }
        override fun onRmsChanged(v: Float) { rmsN++; if (v > rmsMax) rmsMax = v }
        override fun onBufferReceived(b: ByteArray?) {}
        override fun onEndOfSpeech() { kq.put("end_speech_ms", ms()) }
        override fun onPartialResults(p: Bundle?) {
            partialN++
            p?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.let { kq.put("partial_last", it) }
        }
        override fun onEvent(t: Int, p: Bundle?) {}
        // A06 23:28 (lần 3): onResults cuối RỖNG ở 27/27 câu dù kết quả tạm đúng nội dung. Ghi cả hai: text = kết quả
        // cuối nếu có chữ, không thì kết quả tạm cuối; text_source = "final" | "partial" | "segments" | "none".
        override fun onResults(r: Bundle?) {
            val cuoi = r?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
            kq.put("final_text", cuoi).put("result_ms", ms())
            chot(cuoi)
        }
        override fun onSegmentResults(segmentResults: Bundle) {
            segmentResults.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                ?.takeIf { it.isNotBlank() }?.let { doan += it.trim() }
            kq.put("segment_n", doan.size)
        }
        override fun onEndOfSegmentedSession() {
            kq.put("result_ms", ms())
            chot("")
        }
        private fun chot(cuoi: String) {
            val tam = kq.optString("partial_last", "")
            val (chu, nguon) = when {
                cuoi.isNotBlank() -> cuoi to "final"
                doan.isNotEmpty() -> doan.joinToString(" ") to "segments"
                tam.isNotBlank() -> tam.trim() to "partial"
                else -> "" to "none"
            }
            kq.put("ok", true).put("text", chu).put("text_source", nguon)
            xong.complete(Unit)
        }
        override fun onError(error: Int) {
            kq.put("ok", false).put("error", tenLoi(error)).put("result_ms", ms())
            xong.complete(Unit)
        }
    })
    rec.startListening(intent)
    sauKhiBatDau()
    if (withTimeoutOrNull(timeoutMs) { xong.await() } == null) {
        rec.cancel()
        kq.put("ok", false).put("error", "timeout_${timeoutMs / 1000}s")
    }
    kq.put("rms_max", rmsMax.toDouble()).put("rms_n", rmsN).put("partial_n", partialN)
    return t0
}

/** Một câu từ file: PCM 16 kHz mono s16le qua EXTRA_AUDIO_SOURCE (API 33+) theo nhịp thời gian thực, rồi 1,5 s im.
 *  phanDoan = true: thử EXTRA_SEGMENTED_SESSION (kết quả qua onSegmentResults / onEndOfSegmentedSession). */
// Nút 2c (la-lead 23:36): biasing bằng từ của hồ sơ, KHÔNG chỉnh theo 27 câu đo. Lấy nguyên initial_prompt của hồ sơ
// Code + Chung trong profiles/manifest.toml (prompt Whisper trên máy tính); không có README/npm/PATH/node_modules/Docker
// của bộ câu. Sinh lại bằng android/tools/tu_bias_ho_so.py nếu manifest đổi.
val TU_BIAS = listOf(
    "Python",
    "JavaScript",
    "TypeScript",
    "terminal",
    "traceback",
    "Git",
    "commit",
    "branch",
    "pytest",
    "WebSocket",
    "FastAPI",
    "API",
    "token",
    "localhost",
    "Live Assistant",
    "Firefox",
    "micro",
    "Bluetooth",
    "cửa sổ",
    "con trỏ",
    "chia sẻ màn hình",
    "tạm dừng nghe",
    "tạm dừng nhìn",
    "hồ sơ việc",
)

suspend fun nhanDangMotFile(rec: SpeechRecognizer, pcm: File, phanDoan: Boolean = false,
                            bias: List<String>? = null): JSONObject {
    val kq = JSONObject().put("file", pcm.name).put("biasing_n", bias?.size ?: 0)
    val bytes = pcm.readBytes()
    kq.put("audio_s", bytes.size / 2.0 / TAN_SO)
    val (doc, ghi) = ParcelFileDescriptor.createPipe()
    val intent = yDinh().apply {
        putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE, doc)
        putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT, 1)
        putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING, AudioFormat.ENCODING_PCM_16BIT)
        putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE, TAN_SO)
        if (phanDoan) putExtra(RecognizerIntent.EXTRA_SEGMENTED_SESSION, true)
        if (bias != null) putStringArrayListExtra(RecognizerIntent.EXTRA_BIASING_STRINGS, ArrayList(bias))
    }
    var hetAm = 0L
    var dung = false
    val viet = Thread {
        try {
            FileOutputStream(ghi.fileDescriptor).use { out ->
                val buoc = TAN_SO / 50 * 2                 // 20 ms
                val t0 = SystemClock.elapsedRealtime()
                var i = 0
                while (i < bytes.size && !dung) {
                    val n = minOf(buoc, bytes.size - i)
                    out.write(bytes, i, n)
                    i += n
                    val cho = t0 + (i / 2.0 / TAN_SO * 1000).toLong() - SystemClock.elapsedRealtime()
                    if (cho > 0) Thread.sleep(cho)
                }
                hetAm = SystemClock.elapsedRealtime()
                val im = ByteArray(buoc)
                repeat(75) { if (!dung) { out.write(im); Thread.sleep(20) } }   // 1,5 s im
            }
        } catch (e: Exception) {
            kq.put("writer_error", e.javaClass.simpleName)
        } finally {
            try { ghi.close() } catch (_: Exception) {}
        }
    }
    try {
        val t0 = ngheMotLan(rec, intent, kq, sauKhiBatDau = { viet.start() })
        if (hetAm > 0 && kq.has("result_ms")) kq.put("ms_after_audio_end", t0 + kq.getLong("result_ms") - hetAm)
    } finally {
        dung = true
        viet.join(2000)
        try { doc.close() } catch (_: Exception) {}
    }
    return kq
}

/** (2) Cả bộ câu trong thư mục vào (*.pcm) trên MỘT recognizer, nghỉ 1 s giữa các câu. Trả số câu có chữ / tổng. */
suspend fun chayBoCau(ctx: Context, vao: File, ra: File, phanDoan: Boolean = false, bias: List<String>? = null,
                      baoTienDo: (String) -> Unit): Pair<Int, Int> {
    val ds = vao.listFiles { f -> f.name.endsWith(".pcm") }?.sortedBy { it.name } ?: emptyList()
    var coChu = 0
    ra.parentFile?.mkdirs()
    val rec = SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx)
    try {
        ra.bufferedWriter().use { w ->
            for ((i, f) in ds.withIndex()) {
                val kq = try { nhanDangMotFile(rec, f, phanDoan, bias) } catch (e: Exception) {
                    JSONObject().put("file", f.name).put("ok", false).put("error", e.javaClass.simpleName)
                }
                if (kq.optBoolean("ok") && kq.optString("text").isNotBlank()) coChu++
                w.write(kq.toString()); w.newLine(); w.flush()
                baoTienDo("${i + 1}/${ds.size} ${f.name}: ${if (kq.optBoolean("ok")) "ok (${kq.optString("text_source")}), ${kq.optString("text").length} ký tự" else kq.optString("error")}" +
                    ", tiếng: ${kq.has("begin_speech_ms")}")
                delay(1000)
            }
        }
    } finally {
        rec.destroy()
    }
    return coChu to ds.size
}

// (4) Đọc trực tiếp (la-lead 23:24): chủ dự án đọc 5 câu tổng hợp hiện trên màn (s0–s4 của tests/fixtures/tts/
// manifest.json, chữ do la-voice soạn, không phải dữ liệu riêng). Bộ nhận dạng trên máy nghe MICRO; app không lưu âm
// thanh, chỉ ghi chữ nhận được + mốc thời gian để chấm WER trên máy tính (a2_wer.py theo "sid").
val CAU_DOC = listOf(
    "s0" to "Bạn mở file README rồi chạy lệnh npm install nhé.",
    "s1" to "Lỗi này do biến môi trường PATH chưa có thư mục node_modules, bạn kiểm tra lại file config nhé.",
    "s2" to "Mình thấy trên màn hình đang mở VS Code, con trỏ đang ở dòng 42 trong hàm handleSubmit.",
    "s3" to "Bạn commit rồi push lên branch feature, sau đó tạo pull request trên GitHub.",
    "s4" to "Docker container bị crash vì thiếu RAM, thử tăng memory limit lên hai gigabyte xem sao.",
)

suspend fun docTrucTiep(ctx: Context, ra: File, hienCau: (String?) -> Unit, baoTienDo: (String) -> Unit): Int {
    var coChu = 0
    ra.parentFile?.mkdirs()
    val rec = SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx)
    try {
        ra.bufferedWriter().use { w ->
            for ((i, cau) in CAU_DOC.withIndex()) {
                val (sid, chu) = cau
                hienCau("Câu ${i + 1}/${CAU_DOC.size}. Đọc to:\n\n$chu")
                delay(1500)
                val kq = JSONObject().put("file", "truc-tiep-$sid").put("sid", sid).put("mode", "mic")
                ngheMotLan(rec, yDinh(), kq, timeoutMs = 20_000)
                if (kq.optBoolean("ok") && kq.optString("text").isNotBlank()) coChu++
                w.write(kq.toString()); w.newLine(); w.flush()
                baoTienDo("Đọc trực tiếp $sid: ${if (kq.optBoolean("ok")) "ok" else kq.optString("error")}")
                delay(1000)
            }
        }
    } finally {
        rec.destroy()
        hienCau(null)
    }
    return coChu
}
