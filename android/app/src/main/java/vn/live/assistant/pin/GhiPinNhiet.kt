package vn.live.assistant.pin

import java.io.Closeable

/** Điều phối thuần Kotlin; mỗi tick chỉ dùng nguồn được inject, không tự mở API/Android/key. */
class GhiPinNhiet(private val kho: KhoPinNhiet, private val wall: () -> Long, private val mono: () -> Long,
    private val dangPhien: () -> Boolean, private val docGo: (Long) -> GoPinNhiet?, private val docPin: () -> MauPin) : Closeable {
    private var go: GoPinNhiet? = null
    private var tep: TepPinNhiet? = null
    private var start = 0L
    private var next = 0L
    private var last = 0L
    private var count = 0
    private var stopped = false
    private val used = mutableSetOf<String>()
    @Synchronized fun tick() {
        if (stopped) return
        try {
            val now = wall(); val at = mono()
            val allowed = if (dangPhien()) docGo(now) else null
            if (go != null && (allowed != go || at < last || at - start >= GoPinNhiet.TOI_DA_MS)) dungRun()
            kho.donQuaHan(now)
            if (allowed == null) return
            if (go == null && (allowed.runId in used || kho.daCoRun(allowed.runId))) return
            if (go != null && at < next) return
            val mau = docPin()
            if (mau.plugged != 0) return
            // Recheck phiên + cờ ngay trước tạo/ghi; không dùng snapshot trước lần đọc pin.
            if (!dangPhien() || docGo(wall()) != allowed) { dungRun(); return }
            if (go == null) {
                tep = kho.mo(allowed, now); go = allowed; used += allowed.runId
                start = at; next = at; count = 0
            }
            tep!!.ghi(mau.copy(elapsedMs = at, wallMs = now)); count++; last = at; next = at + NHI_P_MS
            if (count >= TOI_DA_MAU) dungRun()
        } catch (_: Exception) { dungRun(); stopped = true } // Chỉ tắt phép đo, không đụng phiên/âm/model/tiền.
    }
    private fun dungRun() { runCatching { tep?.close() }; tep = null; go = null }
    @Synchronized override fun close() { stopped = true; dungRun() }
    companion object {
        const val NHI_P_MS = 60_000L
        const val TOI_DA_MAU = 120
    }
}
