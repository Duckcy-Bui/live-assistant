package vn.live.assistant.xemanh

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory

/** So khung JPEG đã gửi với ảnh mẫu A4 (SoAnh, 320×180 xám). Chỉ trả số và tên ảnh; không giữ hay ghi ảnh. Gọi ở luồng nền. */
object SoKhungAndroid {
    @Volatile private var mau: Map<String, FloatArray>? = null

    private fun xam320(b: Bitmap): FloatArray {
        val s = Bitmap.createScaledBitmap(b, SoAnh.RONG, SoAnh.CAO, true)
        val px = IntArray(SoAnh.RONG * SoAnh.CAO)
        s.getPixels(px, 0, SoAnh.RONG, 0, 0, SoAnh.RONG, SoAnh.CAO)
        if (s !== b) s.recycle()
        return SoAnh.xam(px)
    }

    private fun mau(ctx: Context): Map<String, FloatArray> = mau ?: BoAnhA4.SHA256.keys.associateWith { anh ->
        val byte = ctx.assets.open(BoAnhA4.tep(anh)).use { it.readBytes() }
        check(BoAnhA4.dungSha(anh, byte))
        val bm = BitmapFactory.decodeByteArray(byte, 0, byte.size)
        xam320(bm).also { bm.recycle() }
    }.also { mau = it }

    /** Giải mã sẵn 14 ảnh mẫu (gọi ở luồng nền khi mở màn xem ảnh) để lượt hỏi đầu không chịu thêm thời gian giải mã. */
    fun namTruoc(ctx: Context) { runCatching { mau(ctx) } }

    /** "khop_anh=… gan_nhat=… khop_gan_nhat=… gan_thu_hai=… khop_thu_hai=… gap=… hoa=0|1" (8 chữ số) cho khung [jpeg] so với
     *  ảnh [anh] đang hiện, hoặc null nếu không so được. Ngưỡng/cổng do QA + lead chốt, app chỉ ghi số. */
    fun moTa(ctx: Context, jpeg: ByteArray, anh: String): String? = runCatching {
        val m = mau(ctx)
        val dich = m[anh] ?: return null
        val k = BitmapFactory.decodeByteArray(jpeg, 0, jpeg.size) ?: return null
        // mọi ảnh mẫu A4 cùng 1280×720; màn xem ảnh vẽ FIT_CENTER toàn màn nên vùng ảnh trong khung là fit-center
        val (l, t, r, b) = SoAnh.vungAnh(k.width, k.height, 1280, 720).toList()
        val cat = Bitmap.createBitmap(k, l, t, r - l, b - t)
        val v = xam320(cat)
        if (cat !== k) cat.recycle(); k.recycle()
        val x = SoAnh.xepHang(v, m)
        "khop_anh=%.8f gan_nhat=%s khop_gan_nhat=%.8f gan_thu_hai=%s khop_thu_hai=%.8f gap=%.8f hoa=%d".format(
            java.util.Locale.ROOT, SoAnh.khop(v, dich), x.gan, x.khopGan, x.thuHai, x.khopThuHai, x.gap, if (x.hoa) 1 else 0)
    }.getOrNull()
}
