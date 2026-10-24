package vn.live.assistant.xemanh

import android.app.Activity
import android.graphics.BitmapFactory
import android.graphics.Color
import android.os.Bundle
import android.os.SystemClock
import android.util.Log
import android.view.MotionEvent
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.widget.ImageView

/** Ảnh A4 đang hiện trên màn xem ảnh (cùng process với phiên): để nhật ký request ghi ảnh nào và khung chụp có sau lúc
 *  đổi ảnh không. Không chứa nội dung ảnh hay câu hỏi. */
object TrangThaiXemAnh {
    @Volatile var hienTai: Ca? = null
        private set
    @Volatile var doiLuc: Long = 0L          // SystemClock.elapsedRealtime lúc ảnh hiện tại được vẽ
        private set
    internal fun dat(ca: Ca?, luc: Long) { hienTai = ca; doiLuc = luc }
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
        if (isFinishing) TrangThaiXemAnh.dat(null, SystemClock.elapsedRealtime())
        super.onDestroy()
    }

    private fun hien(i: Int) {
        chiSo = i.coerceIn(0, BoAnhA4.CA.lastIndex)
        val ca = BoAnhA4.CA[chiSo]
        val b = runCatching { assets.open(BoAnhA4.tep(ca.anh)).use { it.readBytes() } }.getOrNull()
        if (b == null || !BoAnhA4.dungSha(ca.anh, b)) {
            anh.setImageDrawable(null)
            TrangThaiXemAnh.dat(null, SystemClock.elapsedRealtime())
            Log.w(TAG, "xem_anh_sai_sha ca=${ca.id} anh=${ca.anh}")
            return
        }
        anh.setImageBitmap(BitmapFactory.decodeByteArray(b, 0, b.size))
        // Mốc đổi ảnh lấy sau khi khung kế tiếp đã vẽ, để so với lúc chụp được khung mới
        anh.post {
            TrangThaiXemAnh.dat(ca, SystemClock.elapsedRealtime())
            Log.i(TAG, "xem_anh ca=${ca.id} anh=${ca.anh} sha=${BoAnhA4.SHA256[ca.anh]!!.take(12)}")
        }
    }

    companion object {
        private const val TAG = "LA-A3"
        private const val K_CHI_SO = "chi_so"
    }
}
