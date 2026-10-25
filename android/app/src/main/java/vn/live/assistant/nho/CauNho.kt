package vn.live.assistant.nho

/** Copy nháp PO t6.5c-privacy-copy-review §3; nhãn còn thiếu đã gửi PO, chờ §6.7. */
object CauNho {
    const val TIEU_DE = "Nhớ việc qua buổi"
    const val CHUA_MO = "Tính năng nhớ chưa mở trên bản này."
    const val HAN = "Giữ 30 ngày từ lần lưu hoặc sửa được xác nhận gần nhất. Xem không gia hạn. Khi app không chạy, tệp hết hạn được dọn ở lần mở lại."
    const val NHAP = "Chưa lưu. Hãy kiểm tra và sửa trước khi lưu; đóng app có thể mất bản nháp."
    const val LUU = "Lưu cho buổi sau"
    const val DA_XOA = "Đã xóa ghi chú đã chọn trên điện thoại."
    const val CHUA_XOA = "Chưa xác nhận được đã xóa hết. Hãy mở lại danh sách để kiểm tra."
    const val DA_DOI = "Ghi chú đã thay đổi. Mở lại bản mới trước khi lưu hoặc xóa."
    const val CHAN = "Có nội dung không được phép gửi hoặc lưu. Hãy bỏ phần đó rồi thử lại."
    const val LOI_GIO = "Chưa kiểm được thời hạn ghi chú vì giờ máy chưa hợp lệ. Kiểm tra ngày giờ của điện thoại rồi thử lại."
    const val RONG = "Chưa có ghi chú."
    const val SUA = "Sửa ghi chú"
    const val XOA = "Xóa ghi chú"
    const val XOA_HET = "Xóa toàn hồ sơ"
    const val XAC_NHAN = "Xác nhận xóa"
    const val LOI = "Chưa đọc hoặc lưu được ghi chú. Hãy mở lại danh sách để kiểm tra."
    const val SUA_TAT = "Bật nhớ cho hồ sơ để sửa ghi chú."
    val nhan = listOf("Tiêu đề", "Mục tiêu", "Đã làm", "Còn chờ", "Bước tiếp theo", "Chưa chắc")
    fun bat(ten: String) = "Bật nhớ cho hồ sơ $ten"
    fun hetHan(ngay: String) = "Hết hạn: $ngay."
    fun daLuu(ten: String) = "Đã lưu ghi chú cho hồ sơ $ten."
    fun tat(ten: String) = "Đã tắt nhớ cho hồ sơ $ten. Ghi chú cũ vẫn còn để xem hoặc xóa; thời hạn không đổi."
    fun xoa(ten: String, n: Int?) = if (n == null)
        "Xóa ghi chú này khỏi hồ sơ $ten trên điện thoại? Không xóa được chữ đã gửi tới ShopAIKey hoặc bản bạn đã chép ra ngoài."
        else "Xóa $n ghi chú của hồ sơ $ten trên điện thoại? Thao tác này không thay tiền đã phát sinh."
    fun loi(code: String) = when (code) {
        "stale_epoch", "stale_revision", "not_found" -> DA_DOI
        "confirmation_required" -> DA_DOI
        "clock_error" -> LOI_GIO
        "master_disabled", "profile_disabled" -> SUA_TAT
        "unsafe_content" -> CHAN
        else -> LOI
    }
}
