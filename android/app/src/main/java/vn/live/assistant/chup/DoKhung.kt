package vn.live.assistant.chup

// A2 (L-58): phần tính toán thuần của spike chụp màn hình, không phụ thuộc Android, để unit test trên JVM.

/** Kích thước khung gửi: giữ tỉ lệ, cạnh dài tối đa [canhDaiToiDa] (bản máy tính dùng 1280), làm chẵn cho bộ mã hoá. */
data class KichThuoc(val rong: Int, val cao: Int)

fun kichThuocKhung(rongManHinh: Int, caoManHinh: Int, canhDaiToiDa: Int = 1280): KichThuoc {
    require(rongManHinh > 0 && caoManHinh > 0 && canhDaiToiDa > 0) { "kích thước phải dương" }
    val dai = maxOf(rongManHinh, caoManHinh)
    val tiLe = if (dai > canhDaiToiDa) canhDaiToiDa.toDouble() / dai else 1.0
    fun chan(x: Double) = maxOf(2, (Math.round(x).toInt() / 2) * 2)
    return KichThuoc(chan(rongManHinh * tiLe), chan(caoManHinh * tiLe))
}

/**
 * Số điểm ảnh mỗi hàng của bộ đệm ImageReader (RGBA_8888): rowStride có thể lớn hơn width * pixelStride (đệm cuối hàng).
 * Trả về chiều rộng bitmap cần cấp để chép nguyên bộ đệm, rồi cắt về [rong].
 */
fun rongBoDem(rong: Int, rowStride: Int, pixelStride: Int): Int {
    require(pixelStride > 0 && rowStride >= rong * pixelStride) { "rowStride nhỏ hơn hàng điểm ảnh" }
    require(rowStride % pixelStride == 0) { "rowStride không chia hết pixelStride" }
    return rowStride / pixelStride
}

/** Thống kê một đại lượng (ms, byte): số mẫu, nhỏ nhất, trung bình, p95, lớn nhất. Giữ tối đa [toiDa] mẫu gần nhất. */
class ThongKe(private val toiDa: Int = 600) {
    private val mau = ArrayDeque<Double>()
    val soMau: Int get() = mau.size

    fun them(x: Double) {
        require(x.isFinite() && x >= 0) { "mẫu phải là số không âm" }
        mau.addLast(x)
        while (mau.size > toiDa) mau.removeFirst()
    }

    fun tomTat(): TomTat? {
        if (mau.isEmpty()) return null
        val s = mau.sorted()
        val p95 = s[minOf(s.size - 1, Math.ceil(0.95 * s.size).toInt() - 1)]
        return TomTat(s.size, s.first(), s.average(), p95, s.last())
    }
}

data class TomTat(val n: Int, val min: Double, val tb: Double, val p95: Double, val max: Double)

/** Một dòng số đo cho logcat (tag LA-A2): chỉ số, không có nội dung ảnh. */
fun dongSoDo(khung: Int, khongDoi: Int, kt: KichThuoc, maHoaMs: TomTat?, chepMs: TomTat?, kb: TomTat?,
             choKhungDau: Int = 0, khongHien: Int = 0): String {
    fun f(t: TomTat?) = t?.let { "%.1f/%.1f/%.1f/%.1f".format(java.util.Locale.ROOT, it.min, it.tb, it.p95, it.max) } ?: "-"
    return "khung=$khung khong_doi=$khongDoi cho_khung_dau=$choKhungDau khong_hien=$khongHien kich_thuoc=${kt.rong}x${kt.cao} " +
        "ma_hoa_ms(min/tb/p95/max)=${f(maHoaMs)} chep_ms=${f(chepMs)} kb=${f(kb)}"
}

fun dongSoDo(s: SoDoChup): String =
    dongSoDo(s.khung, s.khongDoi, s.kichThuoc ?: KichThuoc(0, 0), s.maHoaMs, s.chepMs, s.kb, s.choKhungDau, s.khongHien)
