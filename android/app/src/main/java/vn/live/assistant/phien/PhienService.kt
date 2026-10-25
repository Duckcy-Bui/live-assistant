package vn.live.assistant.phien

import android.app.ForegroundServiceStartNotAllowedException
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.IBinder
import android.util.Log
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import vn.live.assistant.MainActivity
import vn.live.assistant.pin.PinNhietAndroid

/**
 * A3 (lead 23:45): foreground service loại microphone trong lúc phiên bật và có micro, để bộ nhận dạng trên máy vẫn nghe
 * khi app ở nền. Android 14+ chỉ cho bắt đầu FGS microphone khi app đang ở trước (người dùng vừa bấm Bắt đầu hoặc cho
 * phép micro), nên PhienChung khởi động ngay lúc đó. Thông báo theo android-ui-copy mục 6: kênh "Phiên Live Assistant",
 * chạm để Mở Live Assistant, nút Dừng phiên. Tự dừng khi phiên không còn chạy. Mọi việc trên luồng chính.
 */
class PhienService : Service() {
    private var theoPhien: Job? = null
    private var dangChay = false
    private var pinNhiet: PinNhietAndroid? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == DUNG_PHIEN) {
            PhienChung.gui(SuKien.DungPhien)
            if (!dangChay) stopSelf()
            return START_NOT_STICKY
        }
        if (dangChay) return START_NOT_STICKY
        try {
            startForeground(ID_THONG_BAO, thongBao(PhienChung.trangThai.value), ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        } catch (e: Exception) {
            // ForegroundServiceStartNotAllowedException / SecurityException (thiếu RECORD_AUDIO): chỉ mất phần nghe ở nền
            Log.w(TAG, "không bắt đầu được dịch vụ phiên: ${e.javaClass.simpleName}")
            stopSelf()
            return START_NOT_STICKY
        }
        dangChay = true
        pinNhiet = PinNhietAndroid(this).also { it.batDau() }
        val nm = getSystemService(NotificationManager::class.java)
        theoPhien = CoroutineScope(Dispatchers.Main).launch {
            PhienChung.trangThai.collect { tt ->
                if (!dangChay) return@collect
                // Dừng phiên rồi vẫn giữ dịch vụ (app sống) tới khi client đọc nốt usage xong (donDep=false)
                if ((tt.phien != Phien.DANG_CHAY || !tt.coMic) && !tt.donDep) dung() else nm.notify(ID_THONG_BAO, thongBao(tt))
            }
        }
        return START_NOT_STICKY
    }

    private fun dung() {
        dangChay = false
        pinNhiet?.dung(); pinNhiet = null
        theoPhien?.cancel(); theoPhien = null
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() { if (dangChay) dung(); super.onDestroy() }

    private fun thongBao(tt: TrangThaiPhien): Notification {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(KENH, CauPhien.KENH, NotificationManager.IMPORTANCE_LOW))
        val mo = PendingIntent.getActivity(this, 0,
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP),
            PendingIntent.FLAG_IMMUTABLE)
        val dungPhien = PendingIntent.getService(this, 1,
            Intent(this, PhienService::class.java).setAction(DUNG_PHIEN), PendingIntent.FLAG_IMMUTABLE)
        return Notification.Builder(this, KENH)
            .setContentTitle(CauPhien.TIEU_DE)
            .setContentText(CauPhien.dong(tt) ?: CauPhien.nhan(tt))
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setContentIntent(mo)
            .addAction(Notification.Action.Builder(null, CauPhien.DUNG_PHIEN, dungPhien).build())
            .build()
    }

    companion object {
        private const val TAG = "LA-A3"
        const val KENH = "la_phien"
        private const val ID_THONG_BAO = 3
        private const val DUNG_PHIEN = "vn.live.assistant.PHIEN_DUNG"

        /** Gọi khi app đang ở trước. Lỗi khởi động (app đã ở nền) chỉ ghi log: phiên vẫn chạy khi app mở. */
        fun batDau(ctx: Context) {
            try {
                ctx.startForegroundService(Intent(ctx, PhienService::class.java))
            } catch (e: ForegroundServiceStartNotAllowedException) {
                Log.w(TAG, "không bắt đầu được dịch vụ phiên khi app ở nền")
            }
        }
    }
}
