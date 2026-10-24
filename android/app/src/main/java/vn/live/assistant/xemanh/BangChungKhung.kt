package vn.live.assistant.xemanh

import vn.live.assistant.chup.KhungChup

/**
 * Phần bằng chứng A4 của một khung, dùng chung cho nhật ký request (PhienChung) và chế độ hiệu chỉnh 0đ (HieuChinhA4):
 * "seq=… ca=… anh=… khung_tuoi_ms=… khung_sau_doi_anh_ms=… [khop_anh=… gan_nhat=… …]". Mọi số lấy từ MỘT snapshot
 * khung [k] và MỘT lần đọc ảnh đang hiện [a]. khung_sau_doi_anh_ms < 0 = khung chụp trước khi ảnh mới được vẽ (cũ).
 * [soPixel] (jpeg, anh) → phần khop_anh, null = không so được.
 */
object BangChungKhung {
    fun moTa(k: KhungChup?, a: AnhDangHien?, bayGio: Long, soPixel: (ByteArray, String) -> String?): String {
        val ca = a?.ca
        val daVe = a?.daVeLuc
        return "seq=${k?.seq ?: "-"} ca=${ca?.id ?: "-"} anh=${ca?.anh ?: "-"} " +
            "khung_tuoi_ms=${k?.let { bayGio - it.chupLuc } ?: "-"} " +
            "khung_sau_doi_anh_ms=${if (k != null && ca != null && daVe != null) k.chupLuc - daVe else "-"}" +
            // lead 12:10: bằng chứng pixel, chỉ số (SoAnh 320×180)
            (if (k != null && ca != null) " " + (soPixel(k.jpeg, ca.anh) ?: "khop_anh=-") else "")
    }
}
