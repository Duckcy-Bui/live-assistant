package vn.live.assistant.trogiup

import kotlin.math.pow

/** Màu màn chính là ARGB đục; không lấy ngưỡng từ màu nút đã bị alpha/disabled. */
object MauTroNang {
    const val NEN: Long = 0xFF101214
    const val KHOI: Long = 0xFF15181B
    const val O: Long = 0xFF1A1D21
    const val CHU: Long = 0xFFE8EAED
    const val PHU: Long = 0xFFA3AAB4
    const val NHAN: Long = 0xFF7FD8CC
    const val NGHE: Long = 0xFF2F8F84
    const val CHU_NUT: Long = NEN
    const val VIEN_NUT: Long = 0xFF68717D
    const val NOI_CHU: Long = 0xFFF3D9A8
    const val NOI_NEN: Long = 0xFF2A2213
    const val CHEN_CHU: Long = 0xFFF2B48A
    fun tuongPhan(a: Long, b: Long): Double {
        fun sang(c: Long): Double {
            require(c ushr 24 == 255L)
            fun channel(shift: Int): Double {
                val v = ((c shr shift) and 255).toDouble() / 255
                return if (v <= 0.04045) v / 12.92 else ((v + 0.055) / 1.055).pow(2.4)
            }
            return 0.2126 * channel(16) + 0.7152 * channel(8) + 0.0722 * channel(0)
        }
        val x = sang(a); val y = sang(b)
        return (maxOf(x,y) + 0.05) / (minOf(x,y) + 0.05)
    }
}
