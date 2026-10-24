package vn.live.assistant.giong

// A3 (L-58, la-voice): máy trạng thái gói nhận dạng vi-VN trên máy, theo bảng (2) của review android-ui-copy (la-voice
// 23:11) và số đo A2 trên A06 (vi-VN có trong supported_on_device nhưng chưa cài). Thuần Kotlin, không gọi Android:
// bản thật (NhanDangAndroid) chỉ đổi kết quả API thành HoTro / SuKienTai rồi đưa vào đây.
// KHÔNG có trạng thái nào dẫn sang nhận dạng mạng: thiếu gói thì chưa bật nghe.

enum class TrangThaiGoi {
    CHUA_KIEM,          // chưa hỏi dịch vụ
    KHONG_HO_TRO,       // máy không có nhận dạng trên máy, hoặc vi-VN không nằm trong supported_on_device
    CHUA_CO_GOI,        // vi-VN được hỗ trợ trên máy nhưng chưa cài (A06 lúc 22:42)
    DANG_CHO,           // dịch vụ đã nhận yêu cầu (pending / onScheduled), chưa có tiến độ
    DANG_TAI,           // có phần trăm thật
    DA_TAI_CHUA_KIEM,   // onSuccess: gọi lại checkRecognitionSupport (chưa báo sẵn sàng từ callback tải xong)
    DA_CO_GOI_CHUA_THU, // vi-VN trong installed_on_device, chưa nhận dạng được câu thử
    SAN_SANG,           // đã cài VÀ nhận dạng thử 1 câu được
    TAI_LOI,            // onError khi tải
    KHONG_DOC_DUOC,     // không đọc được trạng thái gói (lỗi checkRecognitionSupport)
    DICH_VU_NGAT,       // dịch vụ nhận dạng trên máy ngắt khi chưa xác nhận thiếu gói (đã có gói / chưa rõ)
}

/** Kết quả checkRecognitionSupport (hoặc lỗi đọc). Danh sách là mã ngôn ngữ như dịch vụ trả (vd "vi-VN"). */
data class HoTro(
    val coTrenMay: Boolean,
    val daCai: List<String> = emptyList(),
    val dangCho: List<String> = emptyList(),
    val hoTro: List<String> = emptyList(),
    val loi: String? = null,
)

sealed class SuKienTai {
    data class TienDo(val phanTram: Int) : SuKienTai()
    object DaLenLich : SuKienTai()
    object Xong : SuKienTai()
    data class Loi(val ma: String) : SuKienTai()
}

data class Goi(val trangThai: TrangThaiGoi, val phanTram: Int? = null, val loi: String? = null) {
    /** Chỉ SAN_SANG mới được bật nghe. */
    val ngheDuoc: Boolean get() = trangThai == TrangThaiGoi.SAN_SANG
}

/** Có ngôn ngữ `ma` trong danh sách dịch vụ trả: khớp mã đầy đủ hoặc cùng ngôn ngữ chính ("vi" ~ "vi-VN"). */
private fun List<String>.co(ma: String): Boolean {
    val muc = ma.lowercase().replace('_', '-')
    return any { val x = it.lowercase().replace('_', '-'); x == muc || x.substringBefore('-') == muc.substringBefore('-') }
}

object MayGoi {
    /** Từ kết quả kiểm hỗ trợ. `daThu`: đã nhận dạng thử 1 câu thành công sau khi thấy gói đã cài. */
    fun tuHoTro(h: HoTro, ngonNgu: String = "vi-VN", daThu: Boolean = false): Goi = when {
        h.loi != null -> Goi(TrangThaiGoi.KHONG_DOC_DUOC, loi = h.loi)
        !h.coTrenMay -> Goi(TrangThaiGoi.KHONG_HO_TRO)
        h.daCai.co(ngonNgu) -> if (daThu) Goi(TrangThaiGoi.SAN_SANG) else Goi(TrangThaiGoi.DA_CO_GOI_CHUA_THU)
        h.dangCho.co(ngonNgu) -> Goi(TrangThaiGoi.DANG_CHO)
        h.hoTro.co(ngonNgu) -> Goi(TrangThaiGoi.CHUA_CO_GOI)
        else -> Goi(TrangThaiGoi.KHONG_HO_TRO)
    }

    /** Sự kiện tải (triggerModelDownload + ModelDownloadListener). Tải xong thì chưa sẵn sàng: phải kiểm lại. */
    fun khiTai(cu: Goi, e: SuKienTai): Goi = when (e) {
        is SuKienTai.TienDo -> Goi(TrangThaiGoi.DANG_TAI, phanTram = e.phanTram.coerceIn(0, 100))
        SuKienTai.DaLenLich -> Goi(TrangThaiGoi.DANG_CHO)
        SuKienTai.Xong -> Goi(TrangThaiGoi.DA_TAI_CHUA_KIEM)
        is SuKienTai.Loi -> Goi(TrangThaiGoi.TAI_LOI, loi = e.ma)
    }

    /** Lỗi khi nhận dạng (android-ui-copy f494470): trạng thái đã xác nhận THIẾU gói thì language_unavailable /
     *  server_disconnected vẫn là "Chưa có gói" (A2: 17 + 16/33 câu), không phải mất mạng; đã có gói hoặc chưa rõ thì
     *  "dịch vụ trên máy vừa ngắt", không tự khẳng định thiếu gói. Lỗi khác giữ trạng thái. */
    fun khiLoiNhanDang(cu: Goi, ma: String): Goi = when {
        ma !in setOf("language_unavailable", "language_not_supported", "server_disconnected") -> cu
        cu.trangThai == TrangThaiGoi.CHUA_CO_GOI -> cu
        else -> Goi(TrangThaiGoi.DICH_VU_NGAT, loi = ma)
    }

    /** Có nên hiện nút Tải gói không. */
    fun choTai(g: Goi): Boolean = g.trangThai in setOf(TrangThaiGoi.CHUA_CO_GOI, TrangThaiGoi.TAI_LOI)
}

// Câu chữ: docs/spec/android-ui-copy.md mục 3 bản chốt la-po f494470 (gồm bảng ánh xạ trạng thái). Đổi chữ chỉ sửa ở đây.
object CauGoi {
    fun cau(g: Goi): String = when (g.trangThai) {
        TrangThaiGoi.CHUA_KIEM -> "Đang kiểm tra nhận giọng tiếng Việt trên máy…"
        TrangThaiGoi.KHONG_HO_TRO -> "Máy này chưa hỗ trợ nhận giọng tiếng Việt trên máy. Chưa bật nghe; cần chọn cách nhận giọng khác."
        TrangThaiGoi.CHUA_CO_GOI -> "Chưa có gói tiếng Việt trên máy. Bấm Tải gói nhận giọng tiếng Việt."
        TrangThaiGoi.DANG_CHO -> "Đang chờ dịch vụ Google tải gói tiếng Việt…"
        TrangThaiGoi.DANG_TAI -> "Đang tải gói tiếng Việt: ${g.phanTram ?: 0}%."
        TrangThaiGoi.DA_TAI_CHUA_KIEM -> "Đã tải xong. Đang kiểm tra nhận giọng tiếng Việt trên máy…"
        TrangThaiGoi.DA_CO_GOI_CHUA_THU -> "Đã có gói tiếng Việt. Cần kiểm tra nhận giọng trên máy."
        TrangThaiGoi.DICH_VU_NGAT -> "Dịch vụ nhận giọng trên máy vừa ngắt. Thử lại."
        TrangThaiGoi.SAN_SANG -> "Nhận giọng tiếng Việt trên máy đã sẵn sàng."
        TrangThaiGoi.TAI_LOI -> "Chưa tải được gói tiếng Việt. Kiểm tra mạng rồi thử lại."
        TrangThaiGoi.KHONG_DOC_DUOC -> "Chưa xác nhận được gói tiếng Việt trên máy. Chưa bật nghe."
    }
    const val NUT_TAI = "Tải gói nhận giọng tiếng Việt"
}
