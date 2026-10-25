package vn.live.assistant.giong

// A3 (L-58, la-voice): đọc câu trả lời theo đoạn như SpeechStream của bản máy tính: chữ đến dần → CatCau cắt đoạn →
// làm sạch → giao cho MayDoc ngay (máy đọc xếp hàng QUEUE_ADD). Đoạn rỗng sau làm sạch bị bỏ. Một đoạn lỗi thì dừng phần
// còn lại (không đổi sang giọng mạng hay shop). huy() dừng ngay, sự kiện đến muộn bị bỏ.
// Thuần Kotlin: đồng hồ và MayDoc được truyền vào, test JVM dùng bản giả.
//
// Nhận chữ theo dòng (lead 23:59): DocTheoDoan là GiaoChuTraLoi, khớp on_text của server/brain/engine.py — client brain
// gọi onText mỗi delta, rồi onEnd (như speech.end()) hoặc onError (như speech.cancel('error') của brain/session.py:
// dừng đọc, bỏ chữ còn trong CatCau). Client gọi từ luồng mạng thì dùng giaoQua(chạy trên luồng chính), vì DocTheoDoan
// và sự kiện MayDocAndroid cùng chạy trên luồng chính. Mỗi lượt một DocTheoDoan: lượt mới phải huy() lượt cũ trước
// (như speak() mới cancel stream cũ ở voice/session.py); lượt cũ kết thúc muộn không gỡ `nghe` của lượt mới.

/** Máy đọc: bản thật bọc TextToSpeech (MayDocAndroid), bản giả trong test. Sự kiện có thể đến từ luồng khác; bản thật
 *  chuyển về luồng chính trước khi gọi `nghe`. */
interface MayDoc {
    var nghe: ((SuKienDoc) -> Unit)?
    fun doc(id: String, doan: String)
    fun dung()
}

/** Giao chữ trả lời theo dòng: onText theo thứ tự, rồi đúng một lần onEnd hoặc onError. Gọi sau khi đã kết thúc thì bị bỏ. */
interface GiaoChuTraLoi {
    fun onText(delta: String)
    fun onEnd()
    fun onError(ma: String)
    /** Nguồn nhận kết quả đọc của CHÍNH lượt này, trên luồng chính; delivery LLM không phải ACK TTS.
     *  Bản chỉ giao chữ chưa nối máy đọc giữ mặc định: không tự nhận là đã đọc. */
    fun khiDocXong(nhan: (KetQuaDoc) -> Unit) {}
}

/** Nối với ShopMessagesClient của la-brain (0f0a948, STREAM.md): delivery xong với DeliveryResult(completed, reason)
 *  hoặc exception → onEnd / onError. Không dùng message của exception (brain: không lộ nội dung lỗi).
 *  ```
 *  val g = doc.giaoQua(chayTrenLuongChinh)
 *  val h = client.start(call, gate) { delta -> g.onText(delta) }          // worker của client
 *  h.delivery.whenComplete { r, e -> g.hetGiao(r?.completed, r?.reason, e) }
 *  // DocTheoDoan kết thúc vì huy/lỗi máy đọc → caller gọi h.stopDelivery("huy"); onError đến muộn bị bỏ.
 *  ``` */
fun GiaoChuTraLoi.hetGiao(completed: Boolean?, reason: String?, loi: Throwable?) {
    if (loi == null && completed == true) onEnd() else onError(reason ?: if (loi != null) "ngoai_le" else "khong_ro")
}

sealed class SuKienDoc {
    abstract val id: String
    data class CoAm(override val id: String) : SuKienDoc()      // âm đầu tiên của đoạn (onAudioAvailable/onStart)
    data class Xong(override val id: String) : SuKienDoc()
    data class Loi(override val id: String, val ma: String) : SuKienDoc()
}

data class KetQuaDoc(
    val hoanThanh: Boolean,
    val soDoan: Int,
    val daDoc: Int,
    val lyDo: String?,                  // null | "huy" | "loi:<mã>" (máy đọc) | "loi:tra_loi_<mã>" (onError của brain)
    val doanDauSanSangMs: Long?,        // từ lúc bắt đầu tới khi có đoạn đầu (≈ first_sentence_ready_ms)
    val amDauMs: Long?,                 // từ lúc bắt đầu tới callback âm đầu của engine (chưa phải tiếng loa, QA 23:5x)
    val chuDauMs: Long? = null,         // từ lúc bắt đầu tới delta có chữ đầu tiên (≈ first_text_ms của brain)
    val chuDaDoc: String = "",          // raw của các đoạn Xong, đúng thứ tự; không ước phần câu đang đọc
)

class DocTheoDoan(
    private val luot: Int,
    private val may: MayDoc,
    private val dongHo: () -> Long,
    private val catCau: CatCau = CatCau(),
    private val xong: (KetQuaDoc) -> Unit,
) : GiaoChuTraLoi {
    private val t0 = dongHo()
    private val doan = mutableListOf<String>()       // id theo thứ tự
    private val daXong = mutableSetOf<String>()
    private val chuDoan = mutableMapOf<String, String>()
    private var nhanDaDoc: ((KetQuaDoc) -> Unit)? = null
    private var ketQua: KetQuaDoc? = null
    private var doanDau: Long? = null
    private var amDau: Long? = null
    private var chuDau: Long? = null
    private var hetChu = false
    private var ketThuc = false
    private val ngheCuaToi: (SuKienDoc) -> Unit = { e -> khiCoSuKien(e) }

    init {
        may.nghe = ngheCuaToi
    }

    fun feed(chu: String) {
        if (ketThuc || hetChu) return
        if (chuDau == null && chu.isNotBlank()) chuDau = dongHo() - t0
        catCau.feed(chu).forEach { giao(it) }
    }

    override fun onText(delta: String) = feed(delta)
    override fun onEnd() = end()

    override fun khiDocXong(nhan: (KetQuaDoc) -> Unit) {
        nhanDaDoc = nhan
        ketQua?.let(nhan)
    }

    /** Brain lỗi giữa chừng: dừng đọc, bỏ chữ chưa cắt (như speech.cancel('error')). Sau onEnd thì bỏ qua. */
    override fun onError(ma: String) {
        if (ketThuc || hetChu) return
        may.dung()
        ket(false, "loi:tra_loi_$ma")
    }

    /** Bọc để client brain gọi từ luồng khác: mỗi lời gọi được đẩy qua `chay` (Android: Handler luồng chính, FIFO). */
    fun giaoQua(chay: (() -> Unit) -> Unit): GiaoChuTraLoi = object : GiaoChuTraLoi {
        override fun onText(delta: String) = chay { feed(delta) }
        override fun onEnd() = chay { end() }
        override fun onError(ma: String) = chay { this@DocTheoDoan.onError(ma) }
        override fun khiDocXong(nhan: (KetQuaDoc) -> Unit) = chay { this@DocTheoDoan.khiDocXong(nhan) }
    }

    fun end() {
        if (ketThuc || hetChu) return
        catCau.flush().forEach { giao(it) }
        hetChu = true
        kiemXong()
    }

    fun huy() {
        if (ketThuc) return
        may.dung()
        ket(false, "huy")
    }

    private fun giao(raw: String) {
        val say = lamSachDeDoc(raw)
        if (say.isEmpty()) return
        val id = "$luot-${doan.size}"
        if (doanDau == null) doanDau = dongHo() - t0
        doan += id
        chuDoan[id] = raw
        may.doc(id, say)
    }

    private fun khiCoSuKien(e: SuKienDoc) {
        if (ketThuc || e.id !in doan) return
        when (e) {
            is SuKienDoc.CoAm -> if (amDau == null) amDau = dongHo() - t0
            is SuKienDoc.Xong -> { daXong += e.id; kiemXong() }
            is SuKienDoc.Loi -> { may.dung(); ket(false, "loi:${e.ma}") }
        }
    }

    private fun kiemXong() {
        if (hetChu && daXong.size == doan.size) ket(true, null)
    }

    private fun ket(ok: Boolean, lyDo: String?) {
        ketThuc = true
        if (may.nghe === ngheCuaToi) may.nghe = null      // lượt mới đã gắn nghe của nó thì không gỡ
        val kq = KetQuaDoc(ok, doan.size, daXong.size, lyDo, doanDau, amDau, chuDau,
            doan.filter { it in daXong }.joinToString(" ") { chuDoan.getValue(it) })
        ketQua = kq
        // Chốt history trước callback UI (callback đó có thể bắt đầu lượt mới).
        nhanDaDoc?.invoke(kq)
        nhanDaDoc = null
        xong(kq)
    }
}
