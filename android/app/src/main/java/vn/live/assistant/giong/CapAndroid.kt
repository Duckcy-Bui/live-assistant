package vn.live.assistant.giong

import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

// L-61 (la-voice): phần Android của đường cáp — kênh /stt trên KetNoiWs, micro AudioRecord, thử nối cáp.
// Không lưu âm, không log chữ. Token /stt do android/tools/cap-noi.sh chép vào files/stt-usb.token (run-as, bản debug).

/** Kênh /stt: một luồng đọc, một luồng ghi (mạng không chạy trên luồng chính, giữ thứ tự khung). */
class KenhCapWs private constructor(private val ws: KetNoiWs, private val chay: (() -> Unit) -> Unit,
                                   private val recordTest: Boolean) : KenhCap {
    override var nghe: ((SuKienCap) -> Unit)? = null
    private val ghi = Executors.newSingleThreadExecutor { r -> Thread(r, "la-cap-ghi").apply { isDaemon = true } }
    private val choGhi = AtomicInteger(0)
    private val sanSang = CountDownLatch(1)
    @Volatile private var coReady = false
    /** ACK armed từ PC, không có nghĩa từng tệp âm đã lưu. */
    @Volatile var recordTestArmed = false
        private set

    companion object {
        const val CONG = KetNoiWs.CONG_STT
        const val FILE_TOKEN = "stt-usb.token"
        const val HEADER_TOKEN = "X-LA-STT-Token"
        private const val TOI_DA_CHO_GHI = 100              // ~4 s âm: PC nghẽn thì bỏ âm, không phình bộ nhớ

        /** Chạy trên luồng nền: nối 127.0.0.1:[cong], gửi hello, chờ ready. Trả (kênh, null) hoặc (null, lý do). */
        fun mo(token: String, hoSo: String, chay: (() -> Unit) -> Unit,
               hanNoiMs: Int = 500, hanReadyMs: Long = 1000, recordTest: Boolean = false): Pair<KenhCapWs?, String?> {
            val ws = try {
                KetNoiWs.noi(mapOf(HEADER_TOKEN to token), hanNoiMs, hanReadyMs.toInt())   // luôn 127.0.0.1:8771/stt
            } catch (e: LoiKetNoi) { return null to e.ma }
            val k = KenhCapWs(ws, chay, recordTest)
            k.batDauDoc()
            runCatching { ws.guiChu(JsonPhang.viet(GhiAmBaiCap.hello(hoSo, recordTest))) }
            if (!k.sanSang.await(hanReadyMs, TimeUnit.MILLISECONDS) || !k.coReady) {
                ws.dong(); k.ghi.shutdown()
                return null to "khong_ready"
            }
            return k to null
        }
    }

    private fun batDauDoc() = Thread({
        ws.docMai(chu = { s ->
            if (!coReady) {
                val ready = JsonPhang.doc(s)
                if (ready?.get("type") == "ready") {
                    recordTestArmed = GhiAmBaiCap.armed(recordTest, ready)
                    coReady = true; sanSang.countDown()
                }
            } else SuKienCap.tuJson(s)?.let { e -> chay { nghe?.invoke(e) } }
        }, dong = { ma ->
            sanSang.countDown()
            if (coReady) chay { nghe?.invoke(SuKienCap.Dong(ma)) }
        })
    }, "la-cap-doc").apply { isDaemon = true }.start()

    override fun gui(m: Map<String, Any?>) {
        val s = JsonPhang.viet(m)
        runCatching { ghi.execute { runCatching { ws.guiChu(s) } } }
    }

    override fun guiAm(pcm: ByteArray) {
        if (choGhi.get() > TOI_DA_CHO_GHI) return
        choGhi.incrementAndGet()
        runCatching { ghi.execute { choGhi.decrementAndGet(); runCatching { ws.guiBin(pcm) } } }
    }

    override fun dong() {
        runCatching { ghi.execute { ws.dong() } }
        ghi.shutdown()
    }
}

/** Micro 16 kHz mono s16le, khung ĐỦ 40 ms (1280 byte; /stt từ chối khung < 640 byte). Bên gọi đã có quyền RECORD_AUDIO
 *  (trang kiểm trước khi bật nghe). */
class MicAndroid : MicCap {
    @Volatile private var dangChay = false
    private var rec: AudioRecord? = null
    private var luong: Thread? = null

    @SuppressLint("MissingPermission")
    override fun batDau(nhan: (ByteArray) -> Unit): Boolean {
        if (dangChay) return true
        val toiThieu = AudioRecord.getMinBufferSize(16000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
        val r = try {
            AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, 16000, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT, maxOf(toiThieu, 1280 * 4))
        } catch (_: Exception) { return false }
        if (r.state != AudioRecord.STATE_INITIALIZED) { r.release(); return false }
        try { r.startRecording() } catch (_: Exception) { r.release(); return false }
        rec = r
        dangChay = true
        luong = Thread({
            val buf = ByteArray(1280)
            var co = 0
            while (dangChay) {
                val n = r.read(buf, co, buf.size - co)
                if (n < 0) break
                co += n
                if (co == buf.size) { nhan(buf.copyOf()); co = 0 }     // chỉ gửi khung đủ 1280 byte
            }
        }, "la-mic-cap").apply { isDaemon = true; start() }
        return true
    }

    override fun dung() {
        dangChay = false
        luong?.join(500); luong = null
        rec?.let { runCatching { it.stop() }; it.release() }
        rec = null
    }
}

/** Cho ChonDuongNghe.thuCap: đọc token, nối /stt trên luồng nền, trả kết quả trên luồng chính. */
fun thuCapAndroid(ctx: Context, hoSo: () -> String = { "chung" }): ((KenhCap?, String?) -> Unit) -> Unit = { ketQua ->
    val hs = hoSo()
    val tep = File(ctx.filesDir, KenhCapWs.FILE_TOKEN)
    Thread({
        val token = runCatching { tep.readText().trim() }.getOrNull()
        val (k, lyDo) = if (token.isNullOrEmpty()) null to "khong_co_token"
            else runCatching { KenhCapWs.mo(token, hs, chayTrenLuongChinh) }.getOrElse { null to "loi" }
        chayTrenLuongChinh { ketQua(k, lyDo) }
    }, "la-thu-cap").apply { isDaemon = true }.start()
}
