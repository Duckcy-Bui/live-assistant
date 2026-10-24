package vn.live.assistant.xemanh

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Test

class SoAnhTest {
    @Test fun xamTheoRec601() {
        val v = SoAnh.xam(intArrayOf(0xFF000000.toInt(), 0xFFFFFFFF.toInt(), 0xFFFF0000.toInt()))
        assertEquals(0f, v[0], 1e-6f); assertEquals(1f, v[1], 1e-6f); assertEquals(0.299f, v[2], 1e-3f)
    }

    @Test fun khopLaMotTruTiLeDiemLechRo() {
        val a = FloatArray(100) { 0.5f }
        assertEquals(1.0, SoAnh.khop(a, a.copyOf()), 0.0)
        val b = a.copyOf().also { it[0] = 0.9f; it[1] = 0.7f }      // 1 điểm lệch > 0,25; 1 điểm lệch 0,2
        assertEquals(0.99, SoAnh.khop(a, b), 1e-9)
    }

    @Test fun vungAnhFitCenter() {
        assertArrayEquals(intArrayOf(128, 0, 1152, 576), SoAnh.vungAnh(1280, 576, 1280, 720))   // khung ngang 1280×576
        assertArrayEquals(intArrayOf(0, 478, 576, 802), SoAnh.vungAnh(576, 1280, 1280, 720))    // khung dọc
    }

    @Test fun xepHangGanNhatThuHaiGapVaHoa() {
        val k = FloatArray(10) { 0.1f }
        val mau = mapOf("c" to FloatArray(10) { if (it < 3) 0.9f else 0.1f }, "a" to FloatArray(10) { 0.1f },
                        "b" to FloatArray(10) { if (it < 1) 0.9f else 0.1f })
        val x = SoAnh.xepHang(k, mau)
        assertEquals(listOf("a", "b"), listOf(x.gan, x.thuHai))
        assertEquals(1.0, x.khopGan, 0.0); assertEquals(0.9, x.khopThuHai, 1e-12); assertEquals(0.1, x.gap, 1e-12)
        assertEquals(false, x.hoa)
        // hoà (QA 6fdf33b): cùng số điểm lệch → hoa, gap 0, chọn theo tên để cố định, không phụ thuộc thứ tự map
        val h = SoAnh.xepHang(k, mapOf("y" to FloatArray(10) { 0.1f }, "x" to FloatArray(10) { 0.1f }))
        assertEquals(listOf("x", "y", true), listOf(h.gan, h.thuHai, h.hoa)); assertEquals(0.0, h.gap, 0.0)
    }
}
