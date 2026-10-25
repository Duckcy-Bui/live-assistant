package vn.live.assistant.chup

import android.content.Context
import android.content.Intent
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import vn.live.assistant.MainActivity
import vn.live.assistant.phien.CauPhien
import vn.live.assistant.phien.Phien
import vn.live.assistant.phien.PhienChung
import vn.live.assistant.phien.SuKien
import vn.live.assistant.phien.TrangThaiPhien

/**
 * Khung nổi trên app khác (SYSTEM_ALERT_WINDOW, TYPE_APPLICATION_OVERLAY), kéo được. A3: hiện trạng thái phiên và các
 * nút Hủy câu trả lời / Dừng phiên / Mở Live Assistant (android-ui-copy mục 6, artboard 4 L-53 rút gọn). Tắt khung nổi
 * chỉ ẩn khung, không kết thúc phiên. View thường (không Compose) như A2.
 */
object KhungNoi {
    private var view: View? = null
    private var job: Job? = null
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)

    val dangHien: Boolean get() = view != null
    fun coQuyen(ctx: Context): Boolean = Settings.canDrawOverlays(ctx)

    fun hien(ctx: Context): Boolean {
        if (view != null) return true
        if (!coQuyen(ctx)) return false
        val app = ctx.applicationContext
        val wm = app.getSystemService(WindowManager::class.java)
        val dp = app.resources.displayMetrics.density
        val nhan = TextView(app).apply { textSize = 15f }
        val dong = TextView(app).apply { setTextColor(0xFFE8EAED.toInt()); textSize = 14f }
        fun nut(chu: String, bam: () -> Unit) = Button(app).apply {
            text = chu; isAllCaps = false; minHeight = (48 * dp).toInt(); minWidth = (48 * dp).toInt(); setOnClickListener { bam() }
        }
        val huy = nut(CauPhien.HUY_TRA_LOI) { PhienChung.gui(SuKien.HuyTraLoi) }
        val dung = nut(CauPhien.DUNG_PHIEN) { PhienChung.gui(SuKien.DungPhien) }
        val mo = nut(CauPhien.MO_APP) {
            app.startActivity(Intent(app, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP))
        }
        val khung = LinearLayout(app).apply {
            orientation = LinearLayout.VERTICAL
            val pad = (12 * dp).toInt(); setPadding(pad, pad, pad, pad)
            background = GradientDrawable().apply { setColor(0xF015181B.toInt()); cornerRadius = 16 * dp; setStroke(1, 0xFF2A2F35.toInt()) }
            addView(nhan); addView(dong); addView(huy); addView(dung); addView(mo)
        }
        val lp = WindowManager.LayoutParams(
            (240 * dp).toInt(), WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT,
        ).apply { gravity = Gravity.TOP or Gravity.START; x = (16 * dp).toInt(); y = (120 * dp).toInt() }
        // Kéo khung bằng phần chữ
        var x0 = 0; var y0 = 0; var tx = 0f; var ty = 0f
        val keo = View.OnTouchListener { _, e ->
            when (e.action) {
                MotionEvent.ACTION_DOWN -> { x0 = lp.x; y0 = lp.y; tx = e.rawX; ty = e.rawY; true }
                MotionEvent.ACTION_MOVE -> { lp.x = x0 + (e.rawX - tx).toInt(); lp.y = y0 + (e.rawY - ty).toInt(); wm.updateViewLayout(khung, lp); true }
                else -> false
            }
        }
        nhan.setOnTouchListener(keo); dong.setOnTouchListener(keo)
        wm.addView(khung, lp)
        view = khung
        job = scope.launch {
            PhienChung.trangThai.collect { s ->
                nhan.text = CauPhien.nhan(s); nhan.setTextColor(mauChu(s))
                val d = CauPhien.dong(s); dong.text = d.orEmpty(); dong.visibility = if (d == null) View.GONE else View.VISIBLE
                huy.visibility = if (s.dangTraLoi) View.VISIBLE else View.GONE
                dung.visibility = if (s.phien == Phien.DANG_CHAY) View.VISIBLE else View.GONE
            }
        }
        return true
    }

    fun an(ctx: Context) {
        val v = view ?: return
        job?.cancel(); job = null
        ctx.applicationContext.getSystemService(WindowManager::class.java).removeView(v)
        view = null
    }

    /** Token chữ L-53: --nhan (nghe), --noi-chu, --chen-chu, --phu. Màu chỉ bổ trợ chữ. */
    private fun mauChu(s: TrangThaiPhien): Int = when (CauPhien.mau(s)) {
        CauPhien.Mau.NGHE -> 0xFF7FD8CC.toInt()
        CauPhien.Mau.NOI -> 0xFFF3D9A8.toInt()
        CauPhien.Mau.CHEN -> 0xFFF2B48A.toInt()
        CauPhien.Mau.TRUNG -> 0xFFA3AAB4.toInt()
    }
}
