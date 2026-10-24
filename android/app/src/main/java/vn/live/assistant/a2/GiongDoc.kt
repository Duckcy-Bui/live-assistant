package vn.live.assistant.a2

import android.content.Context
import android.os.Bundle
import android.os.SystemClock
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.speech.tts.Voice
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONArray
import org.json.JSONObject

// A2 (L-58): giọng đọc tiếng Việt của Android. App không có quyền INTERNET nên chỉ đo giọng đã tải về máy; giọng cần
// mạng chỉ được liệt kê (cờ isNetworkConnectionRequired), không đo. Câu mẫu giống "Nghe thử" của bản máy tính.

const val CAU_MAU = "Xin chào. Đây là giọng đọc bạn đang nghe thử."
// Mỗi lần đo một câu KHÁC nhau (dài gần bằng nhau) để engine không trả âm từ cache câu vừa đọc (lần chạy 22:43: đọc lại
// cùng câu chỉ 5–7 ms). Giọng thứ i dùng 3 câu CAU_DO[3i..3i+2] để speak, và CAU_FILE[i] để synthesizeToFile.
val CAU_DO = listOf(
    "Bạn mở menu Tệp rồi chọn Lưu thành nhé.", "Nút gửi nằm ở góc phải phía dưới màn hình.",
    "Mình thấy ô mật khẩu đang để trống đấy.", "Bạn kéo xuống cuối trang để xem bảng giá.",
    "Lệnh này cần chạy trong thư mục dự án.", "Hãy kiểm tra lại địa chỉ email trước khi gửi.",
    "Biểu đồ cột cho thấy doanh thu tăng đều.", "Bạn bấm vào biểu tượng bánh răng để cài đặt.",
    "Tệp đính kèm hơi lớn, nên nén lại trước.",
)
val CAU_FILE = listOf(
    "Ở tab Chung, bạn đổi ngôn ngữ sang tiếng Việt.", "Phần ghi chú có thể để trống nếu không cần.",
    "Bạn sao chép đường dẫn rồi dán vào ô tìm kiếm.",
)

private fun moTaGiong(v: Voice) = JSONObject().apply {
    put("name", v.name)
    put("locale", v.locale.toLanguageTag())
    put("quality", v.quality)
    put("latency", v.latency)
    put("network_required", v.isNetworkConnectionRequired)
    put("not_installed", v.features?.contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED) == true)
}

/** Một lần đọc: mốc (ms từ lúc gọi speak, hoặc synthesizeToFile khi `tep` khác null) tới lúc bắt đầu tổng hợp, có âm
 *  đầu tiên, bắt đầu phát, xong. File tạm (thư mục cache của app) xoá ngay sau khi đo. */
private suspend fun doMotLan(tts: TextToSpeech, id: String, cau: String, tep: java.io.File? = null): JSONObject {
    val kq = JSONObject().put("chars", cau.length).put("mode", if (tep == null) "speak" else "file")
    val xong = CompletableDeferred<Unit>()
    var t0 = 0L
    var coAm = false
    tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
        override fun onBeginSynthesis(u: String?, rate: Int, fmt: Int, ch: Int) {
            kq.put("begin_synthesis_ms", SystemClock.elapsedRealtime() - t0).put("sample_rate", rate)
        }

        override fun onAudioAvailable(u: String?, audio: ByteArray?) {
            if (!coAm) { coAm = true; kq.put("first_audio_ms", SystemClock.elapsedRealtime() - t0) }
        }

        override fun onStart(u: String?) { kq.put("start_ms", SystemClock.elapsedRealtime() - t0) }
        override fun onDone(u: String?) { kq.put("done_ms", SystemClock.elapsedRealtime() - t0); xong.complete(Unit) }

        @Deprecated("API cũ")
        override fun onError(u: String?) { kq.put("error", "error"); xong.complete(Unit) }

        override fun onError(u: String?, code: Int) { kq.put("error", "error_$code"); xong.complete(Unit) }
    })
    t0 = SystemClock.elapsedRealtime()
    val r = if (tep == null) tts.speak(cau, TextToSpeech.QUEUE_FLUSH, Bundle(), id)
            else tts.synthesizeToFile(cau, Bundle(), tep, id)
    if (r != TextToSpeech.SUCCESS) return kq.put("error", "call_$r")
    if (withTimeoutOrNull(20_000) { xong.await() } == null) kq.put("error", "timeout_20s")
    tep?.delete()
    return kq
}

/** (3) Liệt kê engine + giọng vi-VN; đo 2 lần (lạnh, ấm) cho tối đa 3 giọng đã cài, không cần mạng. */
suspend fun kiemGiongDoc(ctx: Context, baoTienDo: (String) -> Unit): JSONObject {
    val kq = JSONObject()
    val san = CompletableDeferred<Int>()
    val tts = TextToSpeech(ctx) { san.complete(it) }
    try {
        val init = withTimeoutOrNull(15_000) { san.await() }
        kq.put("init", if (init == TextToSpeech.SUCCESS) "success" else "error_$init")
        if (init != TextToSpeech.SUCCESS) return kq
        kq.put("default_engine", tts.defaultEngine)
        kq.put("engines", JSONArray(tts.engines.map { it.name }))
        val vi = java.util.Locale.forLanguageTag(NGON_NGU)
        kq.put("is_language_available", tts.isLanguageAvailable(vi))
        val giong = (tts.voices ?: emptySet()).filter { it.locale.language == "vi" }.sortedBy { it.name }
        kq.put("voices_vi", JSONArray(giong.map { moTaGiong(it) }))
        val doDuoc = giong.filter { !it.isNetworkConnectionRequired &&
            it.features?.contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED) != true }.take(3)
        val ds = JSONArray()
        for ((i, v) in doDuoc.withIndex()) {
            tts.voice = v
            baoTienDo("Đọc thử: ${v.name}")
            val lan = JSONArray()
            for (k in 0 until 3) lan.put(doMotLan(tts, "a2-${v.name}-$k", CAU_DO[(3 * i + k) % CAU_DO.size]))
            val tep = java.io.File(ctx.cacheDir, "a2-tts-$i.wav")
            ds.put(JSONObject().put("voice", v.name).put("speak", lan)
                .put("file", doMotLan(tts, "a2-${v.name}-f", CAU_FILE[i % CAU_FILE.size], tep)))
        }
        kq.put("timing", ds)
    } finally {
        tts.shutdown()
    }
    return kq
}
