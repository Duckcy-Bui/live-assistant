package vn.live.assistant.a2

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import android.os.SystemClock
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlin.coroutines.resume
import org.json.JSONObject
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import vn.live.assistant.giong.BaiDocCap
import vn.live.assistant.giong.CauThu
import vn.live.assistant.giong.GhiAmBaiCap
import vn.live.assistant.giong.HenGioAndroid
import vn.live.assistant.giong.KenhCapWs
import vn.live.assistant.giong.KetQuaCauThu
import vn.live.assistant.giong.KhoaNhanDang
import vn.live.assistant.giong.MicAndroid
import vn.live.assistant.giong.chayTrenLuongChinh
import vn.live.assistant.giong.PhienNghe

/** Khoá chung cả process (KhoaNhanDang.CHUNG, lead 23:53): một lúc chỉ một phép thử dùng bộ nhận dạng/giọng đọc, kể
 *  cả khi có hai bản A2Activity (A06 23:30: nút 4 chạy chồng nút 2 → busy), và không chạy khi phiên A3 (PhienNghe)
 *  đang giữ bộ nhận dạng. Manifest còn đặt launchMode singleTask. */
private val khoaGiong = KhoaNhanDang.CHUNG

// A2 (L-58, la-voice): màn hình thử nhận dạng/giọng đọc. Kết quả ghi vào thư mục riêng của app
// (Android/data/vn.live.assistant/files/a2/out) để tools/a2-keo.sh kéo về bằng adb. Không mạng, không ghi âm micro.
private val Nen = Color(0xFF101214)
private val Chu = Color(0xFFE8EAED)
private val Phu = Color(0xFFA3AAB4)
private val Nhan = Color(0xFF7FD8CC)

class A2Activity : ComponentActivity() {
    private val nhatKy = mutableStateListOf<String>()
    private val dangChay = mutableStateOf(false)
    private val cauDangDoc = mutableStateOf<String?>(null)   // chế độ đọc trực tiếp: câu chủ dự án cần đọc to
    private val baiCap = mutableStateOf<BaiDocCap?>(null)     // nút 5 đang chạy: để nút "Gửi câu này" chốt lượt

    private fun thuMuc(ten: String) = File(getExternalFilesDir(null), "a2/$ten").apply { mkdirs() }
    /** Thư mục riêng trong bộ nhớ trong của app (chỉ app và run-as đọc được): dùng cho dữ liệu có chữ chủ dự án đọc. */
    private fun thuMucRieng(ten: String) = File(filesDir, "a2/$ten").apply { mkdirs() }
    private fun gio() = SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())

    private fun luu(ten: String, kq: JSONObject): File {
        kq.put("device", "${Build.MANUFACTURER} ${Build.MODEL}").put("android", Build.VERSION.RELEASE)
            .put("api", Build.VERSION.SDK_INT)
        return File(thuMuc("out"), "$ten-${gio()}.json").apply { writeText(kq.toString(1)) }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Thư mục do app tạo trước: thư mục adb shell tạo thì app không ghi được (lần chạy 22:41, FileNotFoundException)
        thuMuc("in"); thuMuc("out")
        // SpeechRecognizer yêu cầu RECORD_AUDIO kể cả khi đưa âm qua EXTRA_AUDIO_SOURCE; app không mở micro.
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 1)
        }
        setContent { ManHinh() }
    }

    @Composable
    private fun ManHinh() {
        val scope = rememberCoroutineScope()
        fun chay(viec: suspend () -> Unit) {
            if (dangChay.value) return
            val toi = Any()
            if (!khoaGiong.lay(toi)) {
                nhatKy.add(if (khoaGiong.dangGiu is PhienNghe) "Phiên trợ lý đang nghe, dừng phiên rồi bấm lại."
                           else "Đang có phép thử khác chạy, chờ xong rồi bấm lại.")
                return
            }
            dangChay.value = true
            scope.launch {
                try { viec() } catch (e: Exception) { nhatKy.add("Lỗi: ${e.javaClass.simpleName}") }
                dangChay.value = false
                khoaGiong.tra(toi)
            }
        }
        Column(
            modifier = Modifier.fillMaxSize().background(Nen).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text("A2 · thử giọng nói", color = Chu, fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Text("Máy: ${Build.MANUFACTURER} ${Build.MODEL} · Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})",
                color = Phu, fontSize = 14.sp)
            Button(onClick = { chay {
                val kq = kiemNhanDang(this@A2Activity)
                val f = luu("nhan-dang", kq)
                nhatKy.add("Nhận dạng trên máy: ${kq.optBoolean("is_on_device_recognition_available")}; " +
                    "vi-VN đã cài: ${kq.optBoolean("vi_installed_on_device")} → ${f.name}")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("1. Kiểm nhận dạng trên máy (vi-VN)")
            }
            Button(onClick = { chay {
                val kq = taiGoiViet(this@A2Activity) { nhatKy.add(it) }
                val f = luu("tai-goi", kq)
                nhatKy.add("Tải gói vi-VN: ${kq.optString("result")} ${kq.optString("error")} → ${f.name}. Bấm lại nút 1 để kiểm.")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("1b. Tải gói nhận dạng vi-VN (cần xác nhận trên máy)")
            }
            Button(onClick = { chay {
                val vao = thuMuc("in")
                val ra = File(thuMuc("out"), "bo-cau-${gio()}.jsonl")
                val (ok, tong) = chayBoCau(this@A2Activity, vao, ra, phanDoan = false) { nhatKy.add(it) }
                nhatKy.add(if (tong == 0) "Chưa có file .pcm trong ${vao.path}: chạy tools/a2-day.sh"
                    else "Bộ câu: $ok/$tong có chữ → ${ra.name}")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("2. Chạy bộ câu mẫu (đưa file, không dùng micro)")
            }
            Button(onClick = { chay {
                val vao = thuMuc("in")
                val ra = File(thuMuc("out"), "bo-cau-phan-doan-${gio()}.jsonl")
                val (ok, tong) = chayBoCau(this@A2Activity, vao, ra, phanDoan = true) { nhatKy.add(it) }
                nhatKy.add("Bộ câu (phân đoạn): $ok/$tong có chữ → ${ra.name}")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("2b. Bộ câu, chế độ phân đoạn (EXTRA_SEGMENTED_SESSION)")
            }
            Button(onClick = { chay {
                val vao = thuMuc("in")
                val ra = File(thuMuc("out"), "bo-cau-bias-${gio()}.jsonl")
                val (ok, tong) = chayBoCau(this@A2Activity, vao, ra, bias = TU_BIAS) { nhatKy.add(it) }
                nhatKy.add("Bộ câu (biasing ${TU_BIAS.size} từ): $ok/$tong có chữ → ${ra.name}")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("2c. Bộ câu có biasing (từ hồ sơ Code + Chung)")
            }
            Button(onClick = { chay {
                val kq = kiemGiongDoc(this@A2Activity) { nhatKy.add(it) }
                val f = luu("giong-doc", kq)
                nhatKy.add("Giọng vi-VN: ${kq.optJSONArray("voices_vi")?.length() ?: 0}; đã đo: " +
                    "${kq.optJSONArray("timing")?.length() ?: 0} → ${f.name}")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("3. Kiểm giọng đọc vi-VN (sẽ phát tiếng)")
            }
            Button(onClick = { chay {
                val ra = File(thuMuc("out"), "truc-tiep-${gio()}.jsonl")
                val n = docTrucTiep(this@A2Activity, ra, { cauDangDoc.value = it }) { nhatKy.add(it) }
                nhatKy.add("Đọc trực tiếp: $n/${CAU_DOC.size} câu có chữ → ${ra.name}")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("4. Đọc trực tiếp 5 câu (dùng micro, không lưu âm)")
            }
            // 5 (L-61, lead 11:21): bộ WER 30 câu / 379 từ qua CÁP tới Whisper trên PC (/stt). Cần cap-noi.sh (token +
            // adb reverse 8771) và android/tools/cap-thu.sh day. Câu mẫu và kết quả (chữ chủ dự án đọc) nằm trong thư mục
            // RIÊNG của app files/a2/{in,out} (không phải bộ nhớ ngoài), kéo bằng run-as (QA review bbfc8dd).
            Button(onClick = { chay {
                val tsv = File(thuMucRieng("in"), "wer-30.tsv")
                if (!tsv.exists()) { nhatKy.add("Chưa có files/a2/in/wer-30.tsv: chạy android/tools/cap-thu.sh day"); return@chay }
                val cau = CauThu.docTsv(tsv.readText())
                // Q6 chưa duyệt: không tạo cờ ở đây. Chụp một lần cho hello và marker của cả bài.
                val recordTest = GhiAmBaiCap.docCoTep(File(filesDir, GhiAmBaiCap.TEP_CO))
                if (recordTest && !GhiAmBaiCap.boCauHopLe(cau)) {
                    nhatKy.add("Bộ câu ghi âm không hợp lệ; cần mã W01 đến W30 không trùng."); return@chay
                }
                val token = runCatching { File(filesDir, KenhCapWs.FILE_TOKEN).readText().trim() }.getOrNull()
                if (token.isNullOrEmpty()) { nhatKy.add("Chưa có token cáp: chạy android/tools/cap-noi.sh"); return@chay }
                val (kenh, lyDo) = withContext(Dispatchers.IO) {
                    KenhCapWs.mo(token, cau.firstOrNull()?.hoSo ?: "chung", chayTrenLuongChinh, recordTest = recordTest)
                }
                if (kenh == null) { nhatKy.add("Không nối được cáp: $lyDo"); return@chay }
                if (recordTest) nhatKy.add(if (kenh.recordTestArmed)
                    "Máy tính sẵn sàng ghi âm bài cáp; chưa xác nhận tệp đã lưu."
                    else "Máy tính chưa cho phép ghi âm; bài thử chỉ nhận giọng.")
                val ra = File(thuMucRieng("out"), "cap-30-${gio()}.jsonl")
                val kq = suspendCancellableCoroutine<List<KetQuaCauThu>> { cont ->
                    // Buổi A06 25/10: chờ 1,5 s trước khi gửi tiếng làm mất từ đầu câu khi đọc ngay (WER 16,1%,
                    // 34 từ bỏ, phần lớn ở đầu câu). Nghe ngay khi câu hiện; VAD tự bỏ đoạn im lúc đọc thầm.
                    val bai = BaiDocCap(kenh, MicAndroid(), HenGioAndroid, SystemClock::elapsedRealtime, cau,
                        choTruocMs = 0,
                        recordTest = recordTest && kenh.recordTestArmed,
                        hien = { c, dong -> cauDangDoc.value = c?.let { "$dong. Đọc to:\n\n${it.chu}" }; nhatKy.add(dong) }) {
                        if (cont.isActive) cont.resume(it)
                    }
                    baiCap.value = bai
                    cont.invokeOnCancellation { bai.dung() }
                    bai.batDau()
                }
                baiCap.value = null
                ra.bufferedWriter().use { w ->
                    for (k in kq) {
                        w.write(JSONObject().put("id", k.id).put("profile", k.hoSo).put("text", k.text).put("by", k.by)
                            .put("loai", k.loai).put("co_tieng_ms", k.coTiengMs).put("het_tieng_ms", k.hetTiengMs)
                            .put("chot_ms", k.chotMs).put("gui_ngay_ms", k.guiNgayMs).put("mode", "cap")
                            .put("record_test_requested", recordTest).put("record_test_armed", recordTest && kenh.recordTestArmed)
                            .put("ly_do", k.lyDo ?: JSONObject.NULL).toString())
                        w.newLine()
                    }
                }
                nhatKy.add("Qua cáp: ${kq.count { it.loai == "final" }}/${cau.size} câu có chữ → ${ra.name}")
            } }, enabled = !dangChay.value, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("5. Đọc 30 câu qua cáp (Whisper trên máy tính)")
            }
            baiCap.value?.let { b ->
                Button(onClick = { b.guiNgay() }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                    Text("Gửi câu này (không chờ 5 giây im)")
                }
            }
            cauDangDoc.value?.let { Text(it, color = Nhan, fontSize = 22.sp, fontWeight = FontWeight.Bold) }
            if (dangChay.value) Text("Đang chạy…", color = Nhan, fontSize = 14.sp)
            Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState())) {
                for (dong in nhatKy) Text(dong, color = Chu, fontSize = 14.sp)
            }
        }
    }
}
