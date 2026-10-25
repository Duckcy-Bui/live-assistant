package vn.live.assistant.bimat

import vn.live.assistant.phien.Phien
import vn.live.assistant.phien.TrangThaiPhien

/** Hai bước: mở hộp rồi xác nhận xóa; hủy/ra màn khác không lưu bước dở. Không tự đọc key. */
class XacNhanXoaKey(private val duocXoa: () -> Boolean, private val xoa: () -> Boolean) {
    var buoc: Int = 0
        private set
    fun batDau(): Boolean {
        buoc = if (duocXoa()) 1 else 0
        return buoc == 1
    }
    fun xacNhan(): KetQuaXoaKey {
        if (buoc != 1) return KetQuaXoaKey.CHUA_XAC_NHAN
        huy() // Một lần gọi, kể cả callback lặp hoặc lỗi xóa.
        if (!duocXoa()) return KetQuaXoaKey.DANG_BAN
        return if (runCatching { xoa() }.getOrDefault(false)) KetQuaXoaKey.DA_XOA else KetQuaXoaKey.LOI
    }
    fun huy() { buoc = 0 }
    companion object {
        fun coTheXoa(s: TrangThaiPhien) = s.phien != Phien.DANG_CHAY && s.daDungHet
    }
}
enum class KetQuaXoaKey { CHUA_XAC_NHAN, DANG_BAN, DA_XOA, LOI }
