package vn.live.assistant.pin

import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.PowerManager
import android.os.SystemClock
import kotlinx.coroutines.*
import vn.live.assistant.phien.Phien
import vn.live.assistant.phien.PhienChung

/** Tận dụng FGS phiên hiện có; không quyền mới, không mạng/micro/key/log nội dung. */
class PinNhietAndroid(ctx: Context) {
    private val app = ctx.applicationContext
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var job: Job? = null
    fun batDau() {
        if (job != null) return
        job = scope.launch {
            var recorder: GhiPinNhiet? = null
            try {
                val files = app.filesDir.toPath()
                recorder = GhiPinNhiet(KhoPinNhiet(files), System::currentTimeMillis, SystemClock::elapsedRealtime,
                    { isActive && PhienChung.trangThai.value.phien == Phien.DANG_CHAY },
                    { now -> GoPinNhiet.docTep(files, now) }, ::docPin)
                while (isActive) { recorder.tick(); delay(GhiPinNhiet.NHI_P_MS) }
            } catch (_: Exception) { /* lỗi phép đo không làm hỏng phiên hoặc in dữ liệu */ }
            finally { recorder?.close() }
        }
    }
    fun dung() { scope.cancel() } // finally của job đóng file sau tick đang chạy, không chạm session.
    private fun docPin(): MauPin {
        val intent = app.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val bm = app.getSystemService(BatteryManager::class.java)
        val pm = app.getSystemService(PowerManager::class.java)
        val level = runCatching { bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) }.getOrNull()?.takeIf { it in 0..100 }
        val temperature = intent?.takeIf { it.hasExtra(BatteryManager.EXTRA_TEMPERATURE) }
            ?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0)?.takeIf { it != Int.MIN_VALUE }
        val plugged = intent?.takeIf { it.hasExtra(BatteryManager.EXTRA_PLUGGED) }
            ?.getIntExtra(BatteryManager.EXTRA_PLUGGED, -1)?.takeIf { it >= 0 }
        val thermal = runCatching { pm.currentThermalStatus }.getOrNull()?.takeIf { it in 0..6 }
        return MauPin(level, temperature, plugged, thermal)
    }
    companion object {
        /** App mở cũng dọn quá hạn khi không bật đo; không tạo thư mục nếu chưa có. */
        fun donKhiMo(ctx: Context) {
            val app = ctx.applicationContext
            CoroutineScope(Dispatchers.IO).launch { runCatching { KhoPinNhiet(app.filesDir.toPath()).donQuaHan(System.currentTimeMillis()) } }
        }
    }
}
