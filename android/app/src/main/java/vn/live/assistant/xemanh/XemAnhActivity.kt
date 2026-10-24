package vn.live.assistant.xemanh

import android.app.Activity
import android.graphics.BitmapFactory
import android.graphics.Color
import android.os.Bundle
import android.os.SystemClock
import android.util.Log
import android.view.Choreographer
import android.view.ViewTreeObserver
import android.view.MotionEvent
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.widget.ImageView

/** Ảnh A4 đang hiện + mốc đã vẽ (null = đã gắn ảnh nhưng chưa qua khung vẽ), BẤT BIẾN, đổi bằng một tham chiếu. */
class AnhDangHien(val ca: Ca, val daVeLuc: Long?)

/** Ảnh A4 đang hiện trên màn xem ảnh (cùng process với phiên): để nhật ký request ghi ảnh nào và khung chụp có sau lúc
 *  ảnh được vẽ không. Một tham chiếu volatile duy nhất (QA P2 d1820e2). Không chứa nội dung ảnh hay câu hỏi. */
object TrangThaiXemAnh {
    @Volatile var hien: AnhDangHien? = null
        private set
    val hienTai: Ca? get() = hien?.ca
    val daVeLuc: Long? get() = hien?.daVeLuc
    internal fun dat(a: AnhDangHien?) { hien = a }
}

/**
 * Màn xem ảnh mẫu A4 (android-a4-cases mục Chuẩn bị): chỉ MỘT ảnh nguồn mỗi lúc, nền đen, không chữ, không câu hỏi/đáp
 * án/mã câu. Task riêng (taskAffinity) với biểu tượng "Ảnh mẫu A4", nên trong hộp chia sẻ Android chọn "Một ứng dụng"
 * là chọn đúng màn này, không lẫn màn chính Live Assistant. Ngang + toàn màn hình (ảnh 1280×720 vào khung chụp
 * 1280×576 thay vì ~576×324 ở màn dọc). Chạm 1/3 phải: câu sau; 1/3 trái: câu trước. Ảnh lệch SHA ghim thì không hiện.
 */
class XemAnhActivity : Activity() {
    private lateinit var anh: ImageView
    private var chiSo = 0

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val ung = applicationContext
        Thread({ SoKhungAndroid.namTruoc(ung) }, "la-a4-mau").apply { isDaemon = true }.start()
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        anh = ImageView(this).apply {
            setBackgroundColor(Color.BLACK)
            scaleType = ImageView.ScaleType.FIT_CENTER
            setOnTouchListener { v, e ->
                if (e.action == MotionEvent.ACTION_UP) {
                    when {
                        e.x > v.width * 2 / 3f -> hien(chiSo + 1)
                        e.x < v.width / 3f -> hien(chiSo - 1)
                    }
                    v.performClick()
                }
                true
            }
        }
        setContentView(anh)
        chiSo = savedInstanceState?.getInt(K_CHI_SO) ?: 0
        hien(chiSo)
    }

    override fun onResume() {
        super.onResume()
        window.insetsController?.let {
            it.hide(WindowInsets.Type.systemBars())
            it.systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putInt(K_CHI_SO, chiSo)
    }

    override fun onDestroy() {
        if (isFinishing) TrangThaiXemAnh.dat(null)
        super.onDestroy()
    }

    private fun hien(i: Int) {
        chiSo = i.coerceIn(0, BoAnhA4.CA.lastIndex)
        val ca = BoAnhA4.CA[chiSo]
        val b = runCatching { assets.open(BoAnhA4.tep(ca.anh)).use { it.readBytes() } }.getOrNull()
        if (b == null || !BoAnhA4.dungSha(ca.anh, b)) {
            anh.setImageDrawable(null)
            TrangThaiXemAnh.dat(null)
            Log.w(TAG, "xem_anh_sai_sha ca=${ca.id} anh=${ca.anh}")
            return
        }
        val muc = AnhDangHien(ca, null)
        TrangThaiXemAnh.dat(muc)                 // chưa vẽ: khung_sau_doi_anh_ms của request lúc này là "-"
        anh.setImageBitmap(BitmapFactory.decodeByteArray(b, 0, b.size))
        // Mốc đã vẽ (lead 11:53): OnDrawListener báo cây view sắp vẽ ảnh mới; khung Choreographer KẾ TIẾP chỉ bắt đầu sau
        // khi khung đó đã vẽ xong và gửi đi, nên lấy mốc ở đó. Đây là mốc app đã vẽ, chưa phải mốc hệ thống ghép lên màn.
        val vt = anh.viewTreeObserver
        val nghe = object : ViewTreeObserver.OnDrawListener {
            override fun onDraw() {
                anh.post { if (vt.isAlive) vt.removeOnDrawListener(this) }
                Choreographer.getInstance().postFrameCallback {
                    if (TrangThaiXemAnh.hien !== muc) return@postFrameCallback   // đã chuyển ảnh khác
                    val luc = SystemClock.elapsedRealtime()
                    TrangThaiXemAnh.dat(AnhDangHien(ca, luc))
                    Log.i(TAG, "xem_anh ca=${ca.id} anh=${ca.anh} sha=${BoAnhA4.SHA256[ca.anh]!!.take(12)} da_ve_ms=$luc")
                }
            }
        }
        vt.addOnDrawListener(nghe)
        anh.invalidate()
    }

    companion object {
        private const val TAG = "LA-A3"
        private const val K_CHI_SO = "chi_so"
    }
}
