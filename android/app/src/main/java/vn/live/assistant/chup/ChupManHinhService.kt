package vn.live.assistant.chup

import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.os.SystemClock
import android.util.Log
import android.view.WindowManager
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import vn.live.assistant.MainActivity
import vn.live.assistant.phien.CauPhien
import vn.live.assistant.phien.PhienChung
import vn.live.assistant.phien.PhienService
import vn.live.assistant.phien.TrangThaiPhien
import java.io.ByteArrayOutputStream

/**
 * A2 (L-58, android-plan mục 3): spike chụp màn hình bằng MediaProjection trong foreground service loại mediaProjection.
 * Mỗi giây lấy khung mới nhất của ImageReader, nén JPEG chất lượng 90 vào RAM (chỉ giữ khung cuối, không ghi đĩa,
 * không gửi đi), đo thời gian chép + mã hoá và kích thước. Không có khung mới (màn hình không đổi) thì đếm "không đổi".
 * Số đo ra logcat tag LA-A2 và TrangThai (màn hình chính, khung nổi).
 *
 * Android 14+: phải startForeground(type mediaProjection) SAU khi người dùng đồng ý và TRƯỚC getMediaProjection; phải
 * đăng ký MediaProjection.Callback trước createVirtualDisplay; mỗi lần đồng ý chỉ dùng được một lần.
 */
class ChupManHinhService : Service() {
    private var projection: MediaProjection? = null
    private var display: VirtualDisplay? = null
    private var reader: ImageReader? = null
    private var luong: HandlerThread? = null
    private var handler: Handler? = null
    private var bitmap: Bitmap? = null
    private var kt = KichThuoc(2, 2)
    private var densityDpi = 160

    private val maHoa = ThongKe()
    private val chep = ThongKe()
    private val kb = ThongKe()
    private var soKhung = 0
    private var khongDoi = 0        // đã có khung, nội dung đang hiện, nhưng không có khung mới (màn hình không đổi)
    private var choKhungDau = 0     // chưa từng có khung nào
    private var khongHien = 0       // chia sẻ một app mà app đó không ở trên màn hình: hệ thống không gửi khung
    @Volatile private var noiDungHien = true
    @Volatile var khungCuoi: ByteArray? = null   // chỉ trong RAM; bị thay mỗi giây
    @Volatile private var khungMoiLuc: Long? = null  // elapsedRealtime lúc lấy được khung mới gần nhất (A4: so với lúc đổi ảnh)
        private set

    override fun onBind(intent: Intent?): IBinder? = null

    private var theoPhien: Job? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        // Nút Dừng chia sẻ trong thông báo: chỉ dừng nguồn hình, không ngụ ý micro đã tắt (mục 6).
        if (intent?.action == DUNG_CHIA_SE) {
            val h = handler
            if (h != null) h.post { dung() } else stopSelf()
            return START_NOT_STICKY
        }
        val ketQua = intent?.getIntExtra(KQ, Activity.RESULT_CANCELED) ?: Activity.RESULT_CANCELED
        val duLieu: Intent? = intent?.getParcelableExtra(DL, Intent::class.java)
        if (ketQua != Activity.RESULT_OK || duLieu == null || projection != null) { stopSelf(); return START_NOT_STICKY }
        startForeground(ID_THONG_BAO, thongBao(PhienChung.trangThai.value), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
        // Mọi việc với projection/VirtualDisplay/ImageReader chạy trên MỘT luồng (cùng luồng nhận callback). Chạy batDau
        // trên luồng chính trong khi onCapturedContentResize chạy trên luồng này từng làm VirtualDisplay gắn vào
        // ImageReader đã đóng ("BufferQueue has been abandoned", khung=0 mãi; A06 23:15).
        luong = HandlerThread("la-a2-chup").also { it.start() }
        handler = Handler(luong!!.looper)
        // Thông báo theo trạng thái phiên. Cập nhật trên luồng chụp: sau dung() luồng đã dừng nên không đăng lại thông báo.
        val nm = getSystemService(NotificationManager::class.java)
        theoPhien = CoroutineScope(Dispatchers.Main).launch {
            PhienChung.trangThai.collect { tt -> handler?.post { if (projection != null) nm.notify(ID_THONG_BAO, thongBao(tt)) } }
        }
        handler!!.post {
            try {
                batDau(ketQua, duLieu)
            } catch (e: Exception) {
                Log.w(TAG, "không bắt đầu được: ${e.javaClass.simpleName}")
                TrangThai.dat(SoDoChup(loi = "Không bắt đầu chụp được (${e.javaClass.simpleName})."))
                dung()
            }
        }
        return START_NOT_STICKY
    }

    private fun batDau(ketQua: Int, duLieu: Intent) {
        val mpm = getSystemService(MediaProjectionManager::class.java)
        val p = mpm.getMediaProjection(ketQua, duLieu) ?: error("không có MediaProjection")
        projection = p
        p.registerCallback(object : MediaProjection.Callback() {
            override fun onStop() { handler?.post { dung() } }   // người dùng bấm dừng ở thanh trạng thái
            // Android 14+: chia sẻ một app thì kích thước nội dung có thể đổi
            override fun onCapturedContentResize(width: Int, height: Int) { handler?.post { doiKichThuoc(width, height) } }
            override fun onCapturedContentVisibilityChanged(isVisible: Boolean) {
                noiDungHien = isVisible
                Log.i(TAG, "noi_dung_hien=$isVisible")
            }
        }, handler)
        val m = getSystemService(WindowManager::class.java).maximumWindowMetrics.bounds
        densityDpi = resources.displayMetrics.densityDpi
        kt = kichThuocKhung(m.width(), m.height())
        taoReader()
        display = p.createVirtualDisplay("la-a2", kt.rong, kt.cao, densityDpi,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, reader!!.surface, null, handler)
        TrangThai.dat(SoDoChup(dangChup = true, kichThuoc = kt))
        dangChay = this
        handler!!.postDelayed(nhip, CHU_KY_MS)
        Log.i(TAG, "bat_dau kich_thuoc=${kt.rong}x${kt.cao} dpi=$densityDpi")
    }

    private fun taoReader() {
        reader?.close()
        reader = ImageReader.newInstance(kt.rong, kt.cao, PixelFormat.RGBA_8888, 2)
        bitmap = null
    }

    private fun doiKichThuoc(w: Int, h: Int) {
        if (projection == null || w <= 0 || h <= 0) return
        val moi = kichThuocKhung(w, h)
        if (moi == kt) return                          // hệ thống báo lại đúng kích thước đang dùng: không làm gì
        kt = moi
        val d = display ?: return                      // chưa tạo VirtualDisplay: batDau sẽ dùng kt mới
        // Gắn surface mới TRƯỚC rồi mới đóng reader cũ, để VirtualDisplay không bao giờ trỏ vào hàng đợi đã đóng
        val cu = reader
        reader = ImageReader.newInstance(kt.rong, kt.cao, PixelFormat.RGBA_8888, 2)
        bitmap = null
        d.resize(kt.rong, kt.cao, densityDpi)
        d.surface = reader!!.surface
        cu?.close()
        Log.i(TAG, "doi_kich_thuoc=${kt.rong}x${kt.cao}")
    }

    private val nhip = object : Runnable {
        override fun run() {
            if (projection == null) return
            layKhung()
            handler?.postDelayed(this, CHU_KY_MS)
        }
    }

    private fun layKhung() {
        val anh = reader?.acquireLatestImage()
        if (anh == null) {
            when {
                !noiDungHien -> khongHien++
                soKhung == 0 -> choKhungDau++
                else -> khongDoi++                        // không có khung mới: màn hình không đổi
            }
            capNhat(); return
        }
        try {
            val t0 = SystemClock.elapsedRealtimeNanos()
            val mp = anh.planes[0]
            val rongDem = rongBoDem(anh.width, mp.rowStride, mp.pixelStride)
            val bm = bitmap?.takeIf { it.width == rongDem && it.height == anh.height }
                ?: Bitmap.createBitmap(rongDem, anh.height, Bitmap.Config.ARGB_8888).also { bitmap = it }
            bm.copyPixelsFromBuffer(mp.buffer)
            val nguon = if (rongDem == anh.width) bm else Bitmap.createBitmap(bm, 0, 0, anh.width, anh.height)
            val t1 = SystemClock.elapsedRealtimeNanos()
            val ra = ByteArrayOutputStream(256 * 1024)
            nguon.compress(Bitmap.CompressFormat.JPEG, CHAT_LUONG, ra)
            val t2 = SystemClock.elapsedRealtimeNanos()
            if (nguon !== bm) nguon.recycle()
            khungCuoi = ra.toByteArray()
            khungMoiLuc = SystemClock.elapsedRealtime()
            soKhung++
            chep.them((t1 - t0) / 1e6)
            maHoa.them((t2 - t1) / 1e6)
            kb.them(khungCuoi!!.size / 1024.0)
        } finally {
            anh.close()
        }
        capNhat()
    }

    private fun capNhat() {
        val s = SoDoChup(true, soKhung, khongDoi, kt, maHoa.tomTat(), chep.tomTat(), kb.tomTat(), choKhungDau = choKhungDau, khongHien = khongHien)
        TrangThai.dat(s)
        if ((soKhung + khongDoi + choKhungDau + khongHien) % 10 == 0) Log.i(TAG, dongSoDo(s))
    }

    private fun dung() {
        if (dangChay === this) dangChay = null
        theoPhien?.cancel(); theoPhien = null
        handler?.removeCallbacks(nhip)
        display?.release(); display = null
        reader?.close(); reader = null
        projection?.stop(); projection = null
        bitmap = null
        khungCuoi = null
        luong?.quitSafely(); luong = null; handler = null
        Log.i(TAG, "dung " + dongSoDo(SoDoChup(false, soKhung, khongDoi, kt, maHoa.tomTat(), chep.tomTat(), kb.tomTat(), choKhungDau = choKhungDau, khongHien = khongHien)))
        TrangThai.dat(TrangThai.soDo.value.copy(dangChup = false))
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() { if (projection != null) dung(); super.onDestroy() }

    /** android-ui-copy mục 5/6: cùng kênh Phiên Live Assistant với PhienService (thông báo đó có Dừng phiên); thông báo
     *  này nói phạm vi chia sẻ và có nút Dừng chia sẻ. Chạm để Mở Live Assistant. */
    private fun thongBao(tt: TrangThaiPhien): Notification {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(PhienService.KENH, CauPhien.KENH, NotificationManager.IMPORTANCE_LOW))
        val mo = PendingIntent.getActivity(this, 0,
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP),
            PendingIntent.FLAG_IMMUTABLE)
        val dungChiaSe = PendingIntent.getService(this, 1,
            Intent(this, ChupManHinhService::class.java).setAction(DUNG_CHIA_SE), PendingIntent.FLAG_IMMUTABLE)
        val chu = CauPhien.chiaSe(tt) ?: CauPhien.dong(tt) ?: CauPhien.nhan(tt)
        return Notification.Builder(this, PhienService.KENH)
            .setContentTitle(CauPhien.TIEU_DE)
            .setContentText(chu)
            .setStyle(Notification.BigTextStyle().bigText(chu))
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setContentIntent(mo)
            .addAction(Notification.Action.Builder(null, CauPhien.DUNG_CHIA_SE, dungChiaSe).build())
            .build()
    }

    companion object {
        const val TAG = "LA-A2"
        private const val ID_THONG_BAO = 2
        private const val CHU_KY_MS = 1000L
        private const val CHAT_LUONG = 90      // như bản máy tính (T4.39: JPEG 0,9)
        private const val KQ = "ket_qua"
        private const val DL = "du_lieu"
        private const val DUNG_CHIA_SE = "vn.live.assistant.DUNG_CHIA_SE"

        fun batDau(ctx: Context, ketQua: Int, duLieu: Intent) {
            ctx.startForegroundService(Intent(ctx, ChupManHinhService::class.java).putExtra(KQ, ketQua).putExtra(DL, duLieu))
        }
        @Volatile private var dangChay: ChupManHinhService? = null

        /** A3 nối: khung JPEG của phần đang chia sẻ để gửi kèm câu hỏi, hoặc null khi không chụp hoặc nội dung được chia sẻ
         *  đang không hiện (onCapturedContentVisibilityChanged=false: khung cuối là hình cũ, không phải hiện tại). Màn
         *  hình không đổi thì khung cuối vẫn là hiện tại (hệ thống không gửi khung mới khi không có gì đổi). */
        /** elapsedRealtime lúc service lấy được khung mới gần nhất, hoặc null khi không chụp / chưa có khung. */
        fun khungMoiLuc(): Long? = dangChay?.khungMoiLuc

        fun khungHienTai(): ByteArray? {
            val s = dangChay ?: return null
            return if (s.noiDungHien) s.khungCuoi else null
        }

        /** Dừng từ màn hình chính hoặc khung nổi (kể cả khi app ở nền): không startService, chỉ báo service đang chạy. */
        fun dung() {
            val s = dangChay ?: return
            s.handler?.post { s.dung() }
        }
    }
}
