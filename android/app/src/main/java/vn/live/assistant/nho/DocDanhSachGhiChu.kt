package vn.live.assistant.nho

import vn.live.assistant.brain.memory.NoteListing

/** Kết quả chỉ có giá trị cho lần đọc hiện tại. Bắt đầu/lỗi bỏ kết quả cũ;
 * callback cũ/khác hồ sơ không được biến lần đọc mới thành thành công rỗng. */
data class DocDanhSachGhiChu private constructor(val lan: Long, val profile: String?,
    val trangThai: TrangThai, val ketQua: NoteListing?) {
    enum class TrangThai { CHUA_DOC, DANG_DOC, THANH_CONG, LOI }
    constructor() : this(0, null, TrangThai.CHUA_DOC, null)
    val hienRong: Boolean get() = trangThai == TrangThai.THANH_CONG && ketQua?.notes?.isEmpty() == true
    fun batDau(profile: String) = DocDanhSachGhiChu(Math.addExact(lan, 1), profile, TrangThai.DANG_DOC, null)
    private fun dangCho(yeuCau: DocDanhSachGhiChu) = trangThai == TrangThai.DANG_DOC &&
        lan == yeuCau.lan && profile == yeuCau.profile
    fun thanhCong(yeuCau: DocDanhSachGhiChu, rows: NoteListing) =
        if (dangCho(yeuCau)) copy(trangThai = TrangThai.THANH_CONG, ketQua = rows) else this
    fun thatBai(yeuCau: DocDanhSachGhiChu) = if (dangCho(yeuCau)) loi() else this
    fun loi() = copy(trangThai = TrangThai.LOI, ketQua = null)
}
