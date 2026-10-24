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

    /** 1 − tỉ lệ điểm có |a − b| > [nguong]. 1 = không điểm nào lệch rõ. */
    fun khop(a: FloatArray, b: FloatArray, nguong: Float = NGUONG_LECH): Double {
        require(a.size == b.size && a.isNotEmpty())
        var lech = 0
        for (i in a.indices) if (abs(a[i] - b[i]) > nguong) lech++
        return 1.0 - lech.toDouble() / a.size
    }

    /** Vùng ảnh [rongAnh]×[caoAnh] khi vẽ FIT_CENTER trong khung [rongKhung]×[caoKhung]: (trái, trên, phải, dưới). */
    fun vungAnh(rongKhung: Int, caoKhung: Int, rongAnh: Int, caoAnh: Int): IntArray {
        val ty = minOf(rongKhung.toDouble() / rongAnh, caoKhung.toDouble() / caoAnh)
        val w = (rongAnh * ty).roundToInt(); val h = (caoAnh * ty).roundToInt()
        val l = (rongKhung - w) / 2; val t = (caoKhung - h) / 2
        return intArrayOf(l, t, l + w, t + h)
    }

    /** Ảnh có độ khớp cao nhất trong [mau] (tên → vector) với [khung], kèm độ khớp đó. */
    fun ganNhat(khung: FloatArray, mau: Map<String, FloatArray>): Pair<String, Double> =
        mau.map { (ten, v) -> ten to khop(khung, v) }.maxByOrNull { it.second }!!
}
