package vn.live.assistant.bimat

/** Câu chữ màn key: android-ui-copy mục 6.4 (la-po 0d51000). */
object CauKey {
    const val TIEU_DE = "Key dịch vụ trả lời"
    const val GIAI_THICH = "Nhập key Live Assistant để dùng dịch vụ trả lời. Key được lưu mã hóa trên điện thoại này, không sao " +
        "lưu hoặc chuyển sang máy khác. Key chỉ được gửi tới ShopAIKey khi gọi dịch vụ trả lời. Key đã lưu không hiện lại trên " +
        "màn hình. Không gửi key qua tin nhắn hay chat."
    const val O_KEY = "Key"
    const val O_NHAN = "Nhãn phiên bản (ví dụ lak-1)"
    const val NUT_LUU = "Lưu key"
    const val NUT_XOA = "Xóa key"
    const val NUT_DE_SAU = "Để sau"
    const val NUT_NHAP = "Nhập key"
    const val NUT_NHAP_LAI = "Nhập lại key"
    const val O_DICH_VU = "Dịch vụ trả lời"
    const val CHUA_CO = "Chưa có key."
    fun daCo(nhan: String?) = if (nhan != null) "Đã có key, nhãn $nhan." else "Đã có key."
    fun daLuu(nhan: String) = "Đã lưu key, nhãn $nhan."
    const val DA_XOA = "Đã xóa key đã lưu trong Live Assistant."

    fun loi(ma: String): String = when (ma) {
        "rong" -> "Chưa nhập key."
        "qua_dai", "ky_tu_khong_hop_le" -> "Key chưa đúng dạng. Kiểm tra lại rồi nhập lại."
        "nhan_khong_hop_le" -> "Nhãn gồm 1–32 ký tự: chữ A–Z hoặc a–z, số, dấu chấm, gạch ngang hoặc gạch dưới."
        "nhan_trung_key" -> "Nhãn không được lấy từ key. Đặt nhãn khác, ví dụ lak-1."
        "xoa_loi" -> "Chưa xóa được key. Thử lại."     // NHÁP (chờ la-po): 6.4 chưa có câu xóa không xong
        else -> "Chưa lưu được key. Thử lại."
    }
}
