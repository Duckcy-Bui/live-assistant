package vn.live.assistant.chup

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

// A2: trạng thái chụp màn hình dùng chung giữa service, màn hình chính và khung nổi. Chỉ số đo, không có ảnh.
data class SoDoChup(
    val dangChup: Boolean = false,
    val khung: Int = 0,
    val khongDoi: Int = 0,
    val kichThuoc: KichThuoc? = null,
    val maHoaMs: TomTat? = null,
    val chepMs: TomTat? = null,
    val kb: TomTat? = null,
    val loi: String? = null,
    val choKhungDau: Int = 0,
    val khongHien: Int = 0,
)

object TrangThai {
    private val _soDo = MutableStateFlow(SoDoChup())
    val soDo: StateFlow<SoDoChup> = _soDo
    fun dat(s: SoDoChup) { _soDo.value = s }
}
