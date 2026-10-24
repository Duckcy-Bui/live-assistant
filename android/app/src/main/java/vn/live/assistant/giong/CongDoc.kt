package vn.live.assistant.giong

// A3 (L-58, la-voice, lead 23:49): cổng trước máy đọc. TextToSpeech khởi tạo bất đồng bộ (review la-voice T2 trên
// c7123f7): lượt tới trước khi giọng sẵn sàng thì GIỮ trong hàng đợi tối đa choToiDaMs rồi mới báo lỗi; máy không có giọng
// offline hoặc engine lỗi thì báo ngay, giao diện biết từ đầu (TrangThaiGiong). Thuần Kotlin: test JVM với MayDoc giả.
// Bản Android: MayDocAndroid.taoCong (chọn giọng offline bằng ChonGiong, làm nóng engine bằng synthesizeToFile ra file
// tạm — không phát loa — để lần đọc đầu không chậm ~1 s như A06 23:23, rồi mới báo SanSang).

sealed class TrangThaiGiong {
    object DangKhoiTao : TrangThaiGiong()
    data class SanSang(val giong: GiongChon) : TrangThaiGiong()
    object KhongCoGiongOffline : TrangThaiGiong()
    data class Loi(val ma: String) : TrangThaiGiong()
}

class CongDoc(
    private val may: MayDoc,
    private val henGio: HenGio,
    private val choToiDaMs: Long = 5000,
    private val bao: (TrangThaiGiong) -> Unit = {},
) : MayDoc {
    override var nghe: ((SuKienDoc) -> Unit)? = null
    var trangThai: TrangThaiGiong = TrangThaiGiong.DangKhoiTao
        private set
    private val hangDoi = mutableListOf<Pair<String, String>>()
    private var huyCho: (() -> Unit)? = null

    init { may.nghe = { e -> nghe?.invoke(e) } }

    override fun doc(id: String, doan: String) {
        when (val t = trangThai) {
            is TrangThaiGiong.SanSang -> may.doc(id, doan)
            TrangThaiGiong.DangKhoiTao -> {
                hangDoi += id to doan
                if (huyCho == null) huyCho = henGio.hen(choToiDaMs) { huyCho = null; boHangDoi("giong_chua_san_sang") }
            }
            TrangThaiGiong.KhongCoGiongOffline -> nghe?.invoke(SuKienDoc.Loi(id, "khong_co_giong_offline"))
            is TrangThaiGiong.Loi -> nghe?.invoke(SuKienDoc.Loi(id, "giong_loi_${t.ma}"))
        }
    }

    override fun dung() {
        hangDoi.clear()
        huyCho?.invoke(); huyCho = null
        may.dung()
    }

    /** Bản Android gọi khi khởi tạo/làm nóng xong. Sẵn sàng thì đọc hết hàng đợi; không thì báo lỗi cho từng đoạn. */
    fun capNhat(t: TrangThaiGiong) {
        trangThai = t
        bao(t)
        if (t == TrangThaiGiong.DangKhoiTao) return
        huyCho?.invoke(); huyCho = null
        when (t) {
            is TrangThaiGiong.SanSang -> { val ds = hangDoi.toList(); hangDoi.clear(); ds.forEach { (id, doan) -> may.doc(id, doan) } }
            TrangThaiGiong.KhongCoGiongOffline -> boHangDoi("khong_co_giong_offline")
            is TrangThaiGiong.Loi -> boHangDoi("giong_loi_${t.ma}")
            else -> {}
        }
    }

    private fun boHangDoi(ma: String) {
        val ds = hangDoi.toList()
        hangDoi.clear()
        ds.forEach { (id, _) -> nghe?.invoke(SuKienDoc.Loi(id, ma)) }
    }
}
