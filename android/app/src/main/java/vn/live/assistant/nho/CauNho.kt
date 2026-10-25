package vn.live.assistant.nho

/** Nguyên văn PO a4ac3111 android-ui-copy §6.7; giải thích hạn kế thừa privacy-review §3. */
object CauNho {
    const val MO = "Xem ghi chú"
    const val TIEU_DE = "Ghi chú đã lưu"
    const val CHUA_MO = "Ghi nhớ đang tắt trên bản này. Bạn vẫn có thể xem hoặc xóa ghi chú đã lưu."
    const val PHAM_VI = "Xem, sửa và xóa ở màn này chỉ diễn ra trên điện thoại, không gọi model."
    const val HAN = "Giữ 30 ngày từ lần lưu hoặc sửa được xác nhận gần nhất. Xem không gia hạn. Khi app không chạy, tệp hết hạn được dọn ở lần mở lại."
    const val NHAP = "Chưa lưu thay đổi."
    const val LUU = "Lưu thay đổi"
    const val DA_XOA = "Đã xóa ghi chú trên điện thoại."
    const val CHUA_XOA = "Chưa xác nhận được đã xóa hết. Mở lại danh sách để kiểm tra."
    const val DA_DOI = "Ghi chú đã thay đổi. Mở lại bản mới trước khi sửa hoặc xóa."
    const val HET_XAC_NHAN = "Xác nhận xóa không còn hiệu lực. Mở lại danh sách rồi xác nhận lại."
    const val KHONG_CON = "Ghi chú này không còn hoặc đã hết hạn. Mở lại danh sách."
    const val CHAN = "Có nội dung không được phép lưu. Hãy bỏ phần đó rồi thử lại."
    const val KHONG_HOP_LE = "Nội dung ghi chú chưa hợp lệ. Kiểm tra các ô rồi lưu lại."
    const val RONG = "Chưa có ghi chú."
    const val CHUA_GHI = "Chưa ghi nội dung."
    const val SUA = "Sửa ghi chú"
    const val XOA = "Xóa ghi chú"
    const val XOA_HET = "Xóa toàn bộ ghi chú"
    const val XAC_NHAN = "Xác nhận xóa"
    const val LOI_DOC = "Chưa đọc được ghi chú. Thử lại."
    const val LOI_LUU = "Chưa xác nhận được đã lưu. Mở lại ghi chú để kiểm tra."
    const val DANG_DOC = "Đang đọc ghi chú…"
    const val DANG_LUU = "Đang lưu thay đổi…"
    const val DANG_XOA = "Đang xóa ghi chú…"
    const val QUAY_LAI = "Quay lại"
    const val THU_LAI = "Thử lại"
    const val NGUON = "Nguồn ghi nhận"
    const val PHAM_VI_XOA = "Không xóa được chữ đã gửi tới ShopAIKey hoặc bản bạn đã chép ra ngoài. Tiền đã phát sinh không đổi."
    val nhan = listOf("Tên việc", "Mục tiêu", "Việc đã ghi nhận", "Việc còn dở", "Bước tiếp theo", "Điều chưa chắc")
    // Nguyên văn PO0e830b88 android-ui-copy §6.9; số là vị trí hiển thị, không phải ID.
    const val KHONG_HIEN_THI = "Ghi chú không hiển thị được"
    const val GIAI_THICH_KHONG_HIEN_THI = "Không thể hiển thị nội dung ghi chú này; bạn vẫn có thể xóa ghi chú."
    fun khongHienThi(n: Int, nhieu: Boolean) = if (nhieu) "$KHONG_HIEN_THI (mục $n)" else KHONG_HIEN_THI
    fun trongSoKhongHienThi(u: Int) = "Trong số này có $u ghi chú không hiển thị được."
    fun bat(ten: String) = "Bật nhớ cho hồ sơ $ten"
    fun hoSo(ten: String) = "Hồ sơ đang xem: $ten."
    fun hetHan(ngay: String) = "Hết hạn: $ngay."
    fun daLuu(ten: String) = "Đã lưu thay đổi cho hồ sơ $ten."
    fun daXoaHet(ten: String) = "Đã xóa toàn bộ ghi chú của hồ sơ $ten trên điện thoại."
    fun tat(ten: String) = "Đã tắt nhớ cho hồ sơ $ten. Ghi chú cũ vẫn còn để xem hoặc xóa; thời hạn không đổi."
    fun khoaHoSo(ten: String) = "Ghi nhớ cho hồ sơ $ten đang tắt. Bạn vẫn có thể xem hoặc xóa ghi chú đã lưu."
    fun tieuDeXoa(all: Boolean) = if (all) "Xóa toàn bộ ghi chú?" else "Xóa ghi chú này?"
    fun xoa(ten: String, n: Int?) = if (n == null) "Xóa ghi chú này khỏi hồ sơ $ten trên điện thoại?"
        else "Xóa $n ghi chú của hồ sơ $ten trên điện thoại? Hồ sơ vẫn được giữ lại."
    fun nguon(source: String) = when (source) {
        "assistant_said" -> "Trợ lý đã nói"
        "user_confirmed" -> "Bạn đã xác nhận"
        else -> "Bạn cho biết"
    }
    fun loi(code: String, ten: String, saving: Boolean = false) = when (code) {
        "stale_epoch", "stale_revision", "file_changed" -> DA_DOI
        "not_found" -> KHONG_CON
        "confirmation_required" -> HET_XAC_NHAN
        "master_disabled" -> CHUA_MO
        "profile_disabled" -> khoaHoSo(ten)
        "unsafe_content" -> CHAN
        "invalid_content", "invalid_title", "invalid_next_step", "invalid_source", "content_too_large" -> KHONG_HOP_LE
        else -> if (saving) LOI_LUU else LOI_DOC
    }
}
