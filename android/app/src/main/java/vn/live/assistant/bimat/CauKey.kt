package vn.live.assistant.bimat

/** Câu chữ màn key. NHÁP, chờ la-po (android-a3-go-request mục 2 giao la-po soạn câu màn key). */
object CauKey {
    const val TIEU_DE = "Key dịch vụ trả lời"
    const val GIAI_THICH = "Nhập key Live Assistant một lần. Key được mã hoá và chỉ lưu trong điện thoại này, không sao lưu, " +
        "không hiện lại. Không gửi key qua tin nhắn hay chat."
    const val O_KEY = "Key"
    const val O_NHAN = "Nhãn phiên bản (ví dụ lak-1)"
    const val NUT_LUU = "Lưu key"
    const val NUT_XOA = "Xoá key"
    const val NUT_DE_SAU = "Để sau"
    const val NUT_NHAP = "Nhập key"
    const val NUT_NHAP_LAI = "Nhập lại key"
    const val O_DICH_VU = "Dịch vụ trả lời"
    const val CHUA_CO = "Chưa có key."
    fun daCo(nhan: String?) = if (nhan != null) "Đã có key, nhãn $nhan." else "Đã có key."
    fun daLuu(nhan: String) = "Đã lưu key, nhãn $nhan. Bộ nhớ tạm đã được xoá."
    const val DA_XOA = "Đã xoá key khỏi điện thoại."

    fun loi(ma: String): String = when (ma) {
        "rong" -> "Chưa nhập key."
        "qua_dai", "ky_tu_khong_hop_le" -> "Key chưa đúng dạng. Kiểm tra lại rồi nhập lại."
        "nhan_khong_hop_le" -> "Nhãn chỉ gồm chữ không dấu, số, dấu chấm, gạch ngang hoặc gạch dưới, tối đa 32 ký tự."
        "nhan_trung_key" -> "Nhãn không được lấy từ key. Đặt nhãn khác, ví dụ lak-1."
        else -> "Chưa lưu được key. Thử lại."
    }
}
