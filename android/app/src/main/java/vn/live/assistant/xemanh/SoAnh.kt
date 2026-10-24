package vn.live.assistant.xemanh

import kotlin.math.abs
import kotlin.math.roundToInt

// A4 (lead 12:10): bằng chứng pixel khung đã gửi ↔ ảnh mẫu của câu, chỉ số (không ghi ảnh). Thuần Kotlin để test JVM.
// 32×18 xám như đề xuất ban đầu không phân biệt được ảnh (fixture: general-01/05 và các cặp khác đều > 0,99 ở mọi thước
// đo trung bình), nên dùng tỉ lệ điểm lệch rõ ở 320×180: cùng ảnh qua khung JPEG mô phỏng lệch 0; general-01/05 lệch
// 0,00023; các cặp khác ≥ 0,01 (android/tools/khop_anh_fixture.py). Ngưỡng chấp nhận do QA đề xuất từ fixture/máy.
object SoAnh {
    const val RONG = 320
    const val CAO = 180
    const val NGUONG_LECH = 0.25f

    /** ARGB → độ sáng 0..1 (Rec.601). */
    fun xam(argb: IntArray): FloatArray = FloatArray(argb.size) { i ->
        val p = argb[i]
        (0.299f * ((p shr 16) and 255) + 0.587f * ((p shr 8) and 255) + 0.114f * (p and 255)) / 255f
    }

    /** Số điểm có |a − b| > [nguong]. */
    fun soLech(a: FloatArray, b: FloatArray, nguong: Float = NGUONG_LECH): Int {
        require(a.size == b.size && a.isNotEmpty())
        var lech = 0
        for (i in a.indices) if (abs(a[i] - b[i]) > nguong) lech++
        return lech
    }

    /** 1 − tỉ lệ điểm có |a − b| > [nguong]. 1 = không điểm nào lệch rõ. */
    fun khop(a: FloatArray, b: FloatArray, nguong: Float = NGUONG_LECH): Double =
        1.0 - soLech(a, b, nguong).toDouble() / a.size

    /** Vùng ảnh [rongAnh]×[caoAnh] khi vẽ FIT_CENTER trong khung [rongKhung]×[caoKhung]: (trái, trên, phải, dưới). */
    fun vungAnh(rongKhung: Int, caoKhung: Int, rongAnh: Int, caoAnh: Int): IntArray {
        val ty = minOf(rongKhung.toDouble() / rongAnh, caoKhung.toDouble() / caoAnh)
        val w = (rongAnh * ty).roundToInt(); val h = (caoAnh * ty).roundToInt()
        val l = (rongKhung - w) / 2; val t = (caoKhung - h) / 2
        return intArrayOf(l, t, l + w, t + h)
    }

    /** Ảnh gần nhất và thứ hai trong bộ mẫu (QA 6fdf33b, lead 12:23). Đếm điểm lệch nên hoà là so số nguyên, không so số thực. */
    class XepHang(val gan: String, val lechGan: Int, val thuHai: String, val lechThuHai: Int, val tong: Int) {
        val khopGan: Double get() = 1.0 - lechGan.toDouble() / tong
        val khopThuHai: Double get() = 1.0 - lechThuHai.toDouble() / tong
        val gap: Double get() = (lechThuHai - lechGan).toDouble() / tong
        val hoa: Boolean get() = lechGan == lechThuHai
    }

    /** Xếp [mau] (tên → vector, ≥ 2 ảnh) theo số điểm lệch với [khung] tăng dần, cùng số lệch thì theo tên để kết quả cố định. */
    fun xepHang(khung: FloatArray, mau: Map<String, FloatArray>): XepHang {
        require(mau.size >= 2)
        val x = mau.map { (ten, v) -> ten to soLech(khung, v) }.sortedWith(compareBy({ it.second }, { it.first }))
        return XepHang(x[0].first, x[0].second, x[1].first, x[1].second, khung.size)
    }
}
