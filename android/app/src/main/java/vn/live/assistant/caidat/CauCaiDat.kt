package vn.live.assistant.caidat

import vn.live.assistant.phien.Phien
import vn.live.assistant.phien.TrangThaiPhien

/** Nguyên văn android-ui-copy §6.6, PO 026031f4; không dùng nhãn draft làm bản đã lưu. */
object CauCaiDat {
    const val TIEU_DE = "Cài đặt"
    const val HO_SO = "Hồ sơ"
    const val CHON_HO_SO = "Chọn hồ sơ"
    fun macDinh(ten: String) = "Mặc định: $ten"
    fun daLuu(ten: String) = "Hồ sơ đã lưu: $ten."
    const val GIAI_THICH_HO_SO = "Bản thử này chỉ lưu lựa chọn trên điện thoại. Chọn hồ sơ chưa đổi cách trợ lý trả lời."
    const val LUU = "Lưu cài đặt"
    const val VE_MAC_DINH = "Về mặc định"
    const val DA_LUU = "Đã lưu cài đặt trên điện thoại này."
    fun daLuuHoSo(ten: String) = "Đã lưu hồ sơ $ten. Chưa áp dụng hồ sơ này cho câu trả lời."
    const val CHON_MAC_DINH = "Đã chọn mặc định. Bấm Lưu cài đặt để lưu."
    const val DA_LUU_MAC_DINH = "Đã lưu cài đặt mặc định."
    // Biến thể bật nguyên văn PO33f226d4 §6.6.5; nhánh tắt dùng chính chuỗi cũ.
    fun giaiThichHoSo(bat: Boolean) = if (!bat) GIAI_THICH_HO_SO else
        "Hồ sơ đã lưu sẽ đổi cách trợ lý trả lời từ phiên sau. Chọn Chung để giữ cách trả lời như hiện tại. Phiên đang chạy không đổi."
    fun daLuuHoSo(h: HoSoHienThi, bat: Boolean) = when {
        !bat -> daLuuHoSo(h.ten)
        h.id == "chung" -> "Đã lưu hồ sơ Chung. Từ phiên sau, trợ lý giữ cách trả lời như hiện tại. Phiên đang chạy không đổi."
        else -> "Đã lưu hồ sơ ${h.ten}. Trợ lý sẽ dùng hồ sơ này từ phiên sau; phiên đang chạy không đổi."
    }
    fun daLuuMacDinh(h: HoSoHienThi, bat: Boolean) = when {
        !bat -> DA_LUU_MAC_DINH
        h.id == "chung" -> "Đã lưu cài đặt mặc định: Chung. Từ phiên sau, trợ lý giữ cách trả lời như hiện tại. Phiên đang chạy không đổi."
        else -> "Đã lưu cài đặt mặc định: ${h.ten}. Trợ lý sẽ dùng hồ sơ này từ phiên sau; phiên đang chạy không đổi."
    }
    const val KHONG_DOI = "Chưa có thay đổi."
    const val LOI_LUU = "Chưa lưu được cài đặt. Thử lại."
    const val LOI_DOC = "Chưa đọc được cài đặt đã lưu. Thử mở Cài đặt lại."
    const val DANG_HIEN_MAC_DINH = "Đang hiển thị mặc định; chưa xác nhận được cài đặt đã lưu."
    const val HO_SO_KHONG_CON = "Hồ sơ đã lưu không còn trong danh sách. Chọn lại hồ sơ rồi lưu."
    const val GIOI_HAN = "Trần chi phí"
    const val GIAI_THICH_TRAN = "Chỉ xem, chưa đổi được ở đây. Mỗi lượt thử vẫn cần được duyệt riêng."
    const val TRAN_NGAY = "Mỗi ngày"
    const val TRAN_GIO = "Mỗi giờ"
    const val GIONG = "Giọng đọc"
    const val GIONG_TREN_MAY = "Giọng Google trên máy"
    const val GIU_GIONG = "Giữ nguyên giọng đang dùng; chưa đổi giọng ở đây."
    // Mục3: chỉ nói offline khi nguồn thật đã xác nhận; lỗi theo mục6.4/mục3.
    const val GIONG_CHUA_SAN_SANG = "Chưa dùng được giọng trong máy. Kiểm tra gói giọng tiếng Việt rồi thử lại."
    const val DONG = "Đóng"
    const val XOA_TIEU_DE = "Xóa key đã lưu?"
    const val XOA_NOI_DUNG = "Xóa key đã lưu trong Live Assistant trên điện thoại này? Sau đó bạn cần nhập lại key để dùng dịch vụ trả lời. Thao tác này không thu hồi key trên ShopAIKey."
    const val XAC_NHAN_XOA = "Xác nhận xóa key"
    const val HUY = "Hủy"
    const val DA_HUY_XOA = "Đã hủy xóa key."
    const val PHIEN_DANG_CHAY = "Phiên đang chạy. Bấm Dừng phiên rồi thử xóa key lại."
    const val DANG_DON = "Đang dọn các yêu cầu còn lại. Chờ xong rồi thử xóa key."
    fun lyDoBan(s: TrangThaiPhien) = if (s.phien == Phien.DANG_CHAY) PHIEN_DANG_CHAY else DANG_DON
    fun moTa(id: String): String? = when (id) {
        "chung" -> "Hỏi đáp và hướng dẫn công việc hằng ngày."
        "code" -> "Giải thích lỗi, đọc mã và gợi ý cách kiểm tra."
        "nestwidget" -> "Tìm hiểu NestWidget, phân biệt điều đã thấy với điều cần kiểm chứng."
        "viet-tai-lieu" -> "Gợi ý viết, sửa và tóm tắt tài liệu, giữ đúng số và nguồn."
        else -> null
    }
}
