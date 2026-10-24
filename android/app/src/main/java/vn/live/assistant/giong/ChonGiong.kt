package vn.live.assistant.giong

// A3 (L-58, la-voice): chọn giọng đọc vi-VN CHỈ trong máy. App không có quyền INTERNET nên giọng *-network không dùng
// được (chọn nhầm sẽ lỗi, không phải âm thầm đi mạng). A06 lúc 22:43 có 11 giọng: 6 không cần mạng, 5 cần mạng.
// Tên kỹ thuật (vi-vn-x-gft-local…) giữ trong log; người dùng thấy "Giọng 1…n" (góp ý la-voice cho android-ui-copy).

/** Thông tin một giọng, lấy từ android.speech.tts.Voice (bản thật) hoặc bản giả trong test. */
data class GiongInfo(
    val ma: String,
    val locale: String,
    val canMang: Boolean,
    val chuaCai: Boolean,
    val chatLuong: Int = 0,
)

data class GiongChon(val ma: String, val ten: String)

object ChonGiong {
    /** Giọng vi dùng được không cần mạng, thứ tự ổn định theo mã; tên hiển thị Giọng 1…n. */
    fun trenMay(ds: List<GiongInfo>, ngonNgu: String = "vi"): List<GiongChon> =
        ds.filter { it.locale.lowercase().replace('_', '-').substringBefore('-') == ngonNgu && !it.canMang && !it.chuaCai }
            .sortedBy { it.ma }
            .mapIndexed { i, g -> GiongChon(g.ma, "Giọng ${i + 1}") }

    /** Giọng đã lưu còn hợp lệ thì giữ; không thì lấy giọng đầu; không có giọng nào thì null (chưa đọc được trong máy). */
    fun chon(dsTrenMay: List<GiongChon>, daLuu: String?): GiongChon? =
        dsTrenMay.firstOrNull { it.ma == daLuu } ?: dsTrenMay.firstOrNull()
}
