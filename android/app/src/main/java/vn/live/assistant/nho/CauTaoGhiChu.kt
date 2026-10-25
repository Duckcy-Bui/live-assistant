package vn.live.assistant.nho

/** Nguyên văn PO a112039e android-ui-copy §6.8; lỗi nội dung kế thừa §6.7.2. */
object CauTaoGhiChu {
    const val TAO = "Tạo ghi chú"
    const val TIEU_DE = "Ghi chú tự viết"
    const val TU_GHI = "Tự ghi"
    const val NHAP = "Nháp tự viết, chưa lưu."
    const val PHAM_VI = "Bạn tự viết nội dung. Chỉ lưu trên điện thoại sau khi xác nhận, không gọi model."
    const val LUU = "Lưu ghi chú"
    const val TIEU_DE_XAC_NHAN = "Lưu ghi chú này?"
    const val XAC_NHAN = "Xác nhận"
    const val DANG_LUU = "Đang lưu ghi chú…"
    const val LOI_LUU = "Chưa xác nhận được đã tạo ghi chú. Mở lại danh sách để kiểm tra."
    const val CHUA_KIEM = "Chưa kiểm được số ghi chú. Mở lại danh sách rồi thử lại."
    const val DA_DOI = "Danh sách ghi chú đã thay đổi. Mở lại danh sách trước khi lưu."
    const val MASTER_TAT = "Ghi nhớ đang tắt trên bản này. Chưa thể tạo ghi chú mới."
    fun hoSoTat(ten: String) = "Ghi nhớ cho hồ sơ $ten đang tắt. Chưa thể tạo ghi chú mới."
    fun noiDung(ten: String) = "Lưu ghi chú tự viết này cho hồ sơ $ten trong Live Assistant trên điện thoại? Thao tác này không gọi model."
    fun day(ten: String) = "Hồ sơ $ten đã đủ 20 ghi chú còn hạn. Chưa lưu ghi chú mới; không tự xóa bản cũ. Bạn có thể xóa một bản rồi thử lại."
    fun daLuu(ten: String) = "Đã lưu ghi chú tự viết cho hồ sơ $ten."
    fun loi(code: String, ten: String, dangGhi: Boolean = false) = when (code) {
        "profile_full" -> day(ten)
        "stale_epoch", "stale_revision", "file_changed" -> DA_DOI
        "master_disabled" -> MASTER_TAT
        "profile_disabled" -> hoSoTat(ten)
        "unsafe_content", "invalid_content", "invalid_title", "invalid_next_step", "content_too_large" -> CauNho.loi(code, ten, true)
        "confirmation_required" -> LOI_LUU
        else -> if (dangGhi) LOI_LUU else CHUA_KIEM
    }
}
