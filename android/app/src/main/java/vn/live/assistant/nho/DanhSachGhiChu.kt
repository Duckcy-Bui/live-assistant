package vn.live.assistant.nho

import vn.live.assistant.brain.memory.NoteListing
import vn.live.assistant.brain.memory.UnavailableNote

/** Cùng tập đã được kho xác nhận: bản đọc được và bản chỉ có metadata. */
internal val NoteListing.tongSoGhiChu: Int get() = (notes.map { it.id } + unavailable.map { it.id }).toSet().size
internal val NoteListing.mucKhongHienThi: List<UnavailableNote> get() = unavailable.distinctBy { it.id }

/** Trạng thái hộp UI giữ số lượng từ ĐÚNG snapshot đã ràng buộc vào token.
 * Không đọc lại content, không bịa MemoryNote hoặc dùng số từ danh sách đang tải khác. */
internal class XacNhanXoaGhiChu private constructor(
    val token: QuanLyGhiChu.XacNhan, val tatCa: Boolean, val soLuong: Int, val soKhongHienThi: Int,
) {
    fun noiDung(ten: String): String {
        val chinh = CauNho.xoa(ten, if (tatCa) soLuong else null)
        return if (tatCa && soKhongHienThi > 0) chinh + "\n" + CauNho.trongSoKhongHienThi(soKhongHienThi) else chinh
    }
    companion object {
        fun mo(controller: QuanLyGhiChu, profile: String, snapshot: NoteListing, id: String? = null): XacNhanXoaGhiChu {
            val token = controller.buocHai(controller.batDauXoa(profile, snapshot, id))
            return XacNhanXoaGhiChu(token, id == null, if (id == null) snapshot.tongSoGhiChu else 1,
                if (id == null) snapshot.mucKhongHienThi.size else if (snapshot.unavailable.any { it.id == id }) 1 else 0)
        }
    }
}
