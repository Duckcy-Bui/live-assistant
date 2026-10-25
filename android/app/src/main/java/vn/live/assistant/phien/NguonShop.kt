package vn.live.assistant.phien

import vn.live.assistant.brain.BrainProfile
import vn.live.assistant.brain.BudgetLedger
import vn.live.assistant.brain.HistoryMessage
import vn.live.assistant.brain.MessagesCall
import vn.live.assistant.brain.MessagesHandle
import vn.live.assistant.brain.RunBudget
import vn.live.assistant.brain.ShopMessagesClient
import vn.live.assistant.brain.StartRejected
import vn.live.assistant.brain.TokenRate
import vn.live.assistant.brain.TurnBudgetGate
import vn.live.assistant.giong.GiaoChuTraLoi
import vn.live.assistant.giong.hetGiao
import java.util.concurrent.atomic.AtomicReference

/**
 * A3 nối (lead 02:12): nguồn trả lời qua ShopMessagesClient của la-brain (bb43909, STREAM.md).
 *
 * - Một client cho mỗi phiên (tạo ở [batDauPhien], [ketThucPhien] gọi shutdown và chờ đọc nốt usage).
 * - start() chạy ở [chayNen] (tính giá + mã hoá JSON kể cả ảnh). Mọi callback của client (chữ, delivery, settlement,
 *   notice) chỉ được post sang [chayChinh]: callback chạy trên luồng của client và trong khoá của client.
 * - Hủy/nói chen/Dừng phiên chỉ stopDelivery(lý do): client vẫn đọc nốt usage, không hủy HTTP, không tự thử lại.
 * - Không đọc key ở đây: [taoClient] đưa keyProvider; app chưa có màn key nên keyProvider báo lỗi → key_unavailable
 *   (0đ, chưa gửi). App cũng chưa có quyền INTERNET (chờ GO-request).
 */
/** Khung gửi kèm một lượt và mô tả của CHÍNH khung đó (seq, mốc chụp, ảnh mẫu A4…); không chứa nội dung ảnh. */
class KhungGui(val jpeg: ByteArray?, val moTa: String = "")

class NguonShop(
    private val taoClient: () -> ShopMessagesClient,
    private val ledger: BudgetLedger,
    private val hoSo: BrainProfile,
    private val gia: TokenRate,
    private val maPhien: () -> String,
    /** Khung gửi kèm (JPEG hoặc null khi không nhìn / chưa có khung) cùng mô tả cho nhật ký, lấy từ CÙNG một snapshot:
     *  ảnh gửi đi và dòng nhật ký luôn nói về một khung (QA P2 d1820e2). Gọi ở luồng nền. */
    private val layKhung: () -> KhungGui?,
    private val chayNen: (() -> Unit) -> Unit,
    private val chayChinh: (() -> Unit) -> Unit,
    /** Sự kiện tiền về phiên (đã ở luồng chính). */
    private val bao: (SuKien) -> Unit,
    private val nhatKy: (String) -> Unit = {},
    /** Lượt thử GO (L-60, RunBudget của la-brain) đọc mới ở mỗi lượt, ở luồng nền. Null → không gửi gì: "chua_co_luot_thu".
     *  Có thì truyền vào TurnBudgetGate: sổ giữ trần theo run_id và hạn dùng trong cùng giao dịch giữ chỗ. */
    private val layLuotThu: () -> RunBudget? = { null },
    /** Đồng hồ đơn điệu cùng DieuPhien (elapsedRealtime) cho mốc gui_ms; null = không ghi mốc. */
    private val dongHo: (() -> Long)? = null,
    /** Chốt đúng một lần đầu phiên; không đổi prompt/lịch sử khi người dùng lưu ID giữa phiên. */
    private val layHoSo: () -> BrainProfile = { hoSo },
) : NguonTraLoi {
    private val khoa = Any()
    private var client: ShopMessagesClient? = null
    private var sid = ""
    private var hoSoPhien: BrainProfile? = hoSo
    // Lượt đang giao, handle của nó (gán ở luồng nền) và lý do hủy của lượt. Lý do hủy được kiểm cả ở lớp này: client
    // có thể giao xong cả lượt trong khoảng giữa start() trả về và lúc gọi được stopDelivery.
    private var luotDang = 0
    private var handle: MessagesHandle? = null
    private var huyLuot = AtomicReference<String?>(null)
    /** Lịch sử hỏi–đáp có đoạn TTS đã Xong của phiên (tối đa 8 tin), chỉ đọc/ghi trên luồng chính. */
    private val lichSu = ArrayDeque<HistoryMessage>()
    /** Đời phiên, tăng ở batDauPhien và ketThucPhien (luồng chính). Callback đã xếp hàng của đời cũ không được ghi vào
     *  lịch sử đời mới (QA epoch 4874a42). Tiền/settle/trace của yêu cầu cũ vẫn chạy bình thường. */
    @Volatile private var doiPhien = 0

    override fun batDauPhien() {
        synchronized(khoa) {
            hoSoPhien = runCatching(layHoSo).getOrNull()
            sid = maPhien()
            client = taoClient()
            doiPhien++
            luotDang = 0; handle = null; huyLuot = AtomicReference(null)
        }
        lichSu.clear()
    }

    override fun hoi(luot: Int, cau: String, giao: GiaoChuTraLoi) {
        val c: ShopMessagesClient
        val id: String
        val bucket: String
        val profile: BrainProfile
        val doi = doiPhien
        val huy = AtomicReference<String?>(null)
        synchronized(khoa) {
            c = client ?: run { giao.onError("client_closed"); return }
            profile = hoSoPhien ?: run { giao.onError("profile_unavailable"); return }
            luotDang = luot; handle = null; huyLuot = huy
            // Chụp phiên theo lượt: tác vụ nền chạy muộn vẫn dùng đúng phiên lúc hỏi
            id = "$sid-$luot"
            bucket = "$sid:$luot:0"
        }
        val truoc = lichSu.toList()
        // Chỉ cặp có chữ thực sự được máy đọc báo Xong; vẫn giữ giới hạn 8 tin như trước.
        // Closure ghim đời phiên và lượt: ACK muộn không ghi vào phiên mới, callback trùng không nhân lịch sử.
        var daGhi = false
        giao.khiDocXong { kq ->
            if (!daGhi && doi == doiPhien && luotDang == luot) {
                daGhi = true
                if (kq.chuDaDoc.isNotBlank()) ghiLichSu(cau, kq.chuDaDoc)
            }
        }
        // Mọi giao chữ/kết thúc/lỗi của lượt chỉ chạy nếu còn đúng đời phiên lúc callback chạy trên luồng chính
        val giaoChinh: (GiaoChuTraLoi.() -> Unit) -> Unit = { viec -> chayChinh { if (doi == doiPhien) giao.viec() } }
        chayNen {
            // R1 (QA 02:32): hủy/thay lượt trước khi tác vụ nền kịp chạy thì không đọc ảnh, không start client
            synchronized(khoa) { if (luotDang != luot) huy.compareAndSet(null, "superseded") }
            huy.get()?.let { lyDo -> giaoChinh { onError(lyDo) }; return@chayNen }
            // L-60: chưa có lượt thử được duyệt → không đọc ảnh, không giữ chỗ, không start
            val luotThu = runCatching { layLuotThu() }.getOrNull()
                ?: run { nhatKy("chua_co_luot_thu luot=$luot"); giaoChinh { onError("chua_co_luot_thu") }; return@chayNen }
            nhatKy("luot_thu run=${luotThu.runId} go=${luotThu.goRef} tran=${luotThu.capVnd} het_han=${luotThu.expiresAtMillis}")
            try {
                val kg = layKhung()
                // yeu_cau = mã request (phiên-lượt) để ghép với sổ tiền; gui_ms = ngay trước start (sau lấy/so khung)
                nhatKy("khung luot=$luot yeu_cau=$id gui_ms=${dongHo?.invoke() ?: "-"} co_anh=${kg?.jpeg != null} ${kg?.moTa ?: ""}".trimEnd())
                val call = MessagesCall(id, profile, cau, gia, model = CauHinhTraLoi.MODEL, image = kg?.jpeg,
                    history = truoc, maxTokens = CauHinhTraLoi.MAX_TOKENS)
                val h = c.start(call, TurnBudgetGate(ledger, bucket, speculative = false, runBudget = luotThu)) { delta ->
                    if (huy.get() == null) giaoChinh { onText(delta) }
                }
                // Hủy đã đến trước khi có handle, hoặc lượt đã bị thay: dừng giao ngay (vẫn đọc nốt usage)
                val dung = synchronized(khoa) {
                    if (luotDang != luot) huy.compareAndSet(null, "superseded")
                    huy.get() ?: run { handle = h; null }
                }
                if (dung != null) h.stopDelivery(dung)
                h.delivery.whenComplete { r, e ->
                    val daHuy = huy.get()
                    nhatKy("delivery luot=$luot completed=${r?.completed} reason=${r?.reason} http=${r?.httpStatus} huy=$daHuy")
                    // Rào đời phiên tại lúc callback chạy trên luồng chính, không phải lúc xếp hàng
                    giaoChinh {
                        if (daHuy != null) onError(daHuy) else hetGiao(r?.completed, r?.reason, e)
                    }
                }
                h.settlement.whenComplete { r, _ ->
                    if (r == null) return@whenComplete
                    nhatKy("settlement luot=$luot outcome=${r.outcome} status=${r.status?.wire} vnd=${r.vnd} " +
                        "phase=${r.sendPhase.wire} reserved=${r.reserved} header_ms=${r.headerMs} chu_dau_ms=${r.firstTextMs}")
                    chayChinh { bao(SuKien.TienLuot(luot, TienYeuCau(r.sendPhase, r.status, r.vnd))) }
                }
            } catch (e: StartRejected) {
                nhatKy("start_rejected luot=$luot ma=${e.code.wire}")
                giaoChinh { onError(e.code.wire) }
            } catch (e: Exception) {
                // Lỗi khác ở luồng nền (lấy khung, dựng yêu cầu…): báo lỗi để lượt không kẹt CHUAN_BI và micro nghỉ mãi.
                // Chỉ ghi tên lớp, không ghi message (có thể chứa dữ liệu).
                nhatKy("runtime_error luot=$luot loai=${e.javaClass.simpleName}")
                giaoChinh { onError("runtime_error") }
            }
        }
    }

    override fun huy(lyDo: String) {
        // Lấy handle ra trong khoá của mình, gọi stopDelivery ngoài khoá (client có khoá riêng): không lồng khoá
        val h = synchronized(khoa) {
            huyLuot.compareAndSet(null, lyDo)
            val x = handle
            handle = null
            x
        }
        h?.stopDelivery(lyDo)
    }

    override fun ketThucPhien(xong: () -> Unit) {
        val c = synchronized(khoa) {
            val x = client
            client = null; handle = null; huyLuot.compareAndSet(null, "dung_phien")
            x
        }
        doiPhien++
        if (c == null) { xong(); return }
        c.shutdown().whenComplete { _, _ -> chayChinh(xong) }
    }

    private fun ghiLichSu(cau: String, traLoi: String) {
        lichSu.addLast(HistoryMessage("user", cau))
        lichSu.addLast(HistoryMessage("assistant", traLoi))
        while (lichSu.size > 8) lichSu.removeFirst()
    }
}
