package vn.live.assistant.xemanh

import vn.live.assistant.chup.KhungChup

/**
 * Chế độ hiệu chỉnh A4, 0đ (lead 12:23): chỉ xem ảnh mẫu + đọc khung chụp + ghi nhật ký số, KHÔNG gọi brain/ShopAIKey,
 * không giữ hay ghi ảnh. Mỗi lần [lan] ghi một dòng "hieu_chinh lan=… <BangChungKhung>" khi có khung mới (seq khác lần
 * trước) hoặc ảnh đang hiện / mốc đã vẽ đổi, để QA lấy số khop_anh/gap/khung_sau_doi_anh_ms trên A06 trước GO.
 * Thuần Kotlin (nguồn khung, ảnh, đồng hồ, phép so, nhật ký đều truyền vào) để test JVM.
 */
class HieuChinhA4(
    private val layKhung: () -> KhungChup?,
    private val layAnh: () -> AnhDangHien?,
    private val dongHo: () -> Long,
    private val soPixel: (ByteArray, String) -> String?,
    private val nhatKy: (String) -> Unit,
) {
    private var soLan = 0
    private var truoc: Triple<Long?, Ca?, Long?>? = null

    /** Một nhịp (gọi ở luồng nền, ~1 s/lần). Trả true nếu đã ghi dòng mới. */
    fun lan(): Boolean {
        val k = layKhung()                       // MỘT snapshot khung
        val a = layAnh()                         // đọc MỘT lần: ảnh + mốc đã vẽ
        val khoa = Triple(k?.seq, a?.ca, a?.daVeLuc)
        if (khoa == truoc) return false
        truoc = khoa
        soLan++
        nhatKy("hieu_chinh lan=$soLan " + BangChungKhung.moTa(k, a, dongHo(), soPixel))
        return true
    }
}
