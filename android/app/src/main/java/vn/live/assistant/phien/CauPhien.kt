package vn.live.assistant.phien

import vn.live.assistant.giong.CauGoi
import vn.live.assistant.giong.DuongNghe
import vn.live.assistant.giong.PhienNghe
import vn.live.assistant.giong.TrangThaiGoi
import vn.live.assistant.giong.TrangThaiNghe

/** Câu chữ phiên theo docs/spec/android-ui-copy.md (mục 2, 4, 5, 6) và nhãn trạng thái chung của bản máy tính (docs/spec/ui-copy.md).
 *  Câu riêng bản A3: mục 6.1 (la-po 2ba3da2) và mục 3/6 (cb6ff13). */
object CauPhien {
    enum class Mau { TRUNG, NGHE, NOI, CHEN }

    /** Nhãn ngắn ở chip/khung nổi. "Đã dừng" chỉ khi nghe, nhìn, phát đều đã dừng (mục 6.1); còn chờ thì "Đang dừng…". */
    fun nhan(s: TrangThaiPhien): String = when (s.phien) {
        Phien.CHUA_BAT_DAU -> "Chưa bắt đầu"
        Phien.DA_DUNG -> if (s.daDungHet) "Đã dừng" else "Đang dừng…"
        Phien.DANG_CHAY -> when (s.luot) {
            Luot.CHUAN_BI -> "Đang chuẩn bị câu trả lời…"
            Luot.NOI -> "Đang nói"
            Luot.NOI_CHEN -> "Bạn vừa nói chen"
            Luot.CHO -> when (s.nghe) {
                Nghe.DANG_NGHE -> "Đang nghe"
                Nghe.TAM_DUNG -> "Đã tạm dừng nghe"
                else -> "Chưa sẵn sàng để nghe"
            }
        }
    }

    fun mau(s: TrangThaiPhien): Mau = when {
        s.phien != Phien.DANG_CHAY -> Mau.TRUNG
        s.luot == Luot.NOI || s.luot == Luot.CHUAN_BI -> Mau.NOI
        s.luot == Luot.NOI_CHEN -> Mau.CHEN
        s.nghe == Nghe.DANG_NGHE -> Mau.NGHE
        else -> Mau.TRUNG
    }

    /** Dòng trạng thái (cũng là nội dung thông báo phiên). null khi phiên không chạy. */
    fun dong(s: TrangThaiPhien): String? {
        if (s.phien != Phien.DANG_CHAY) return null
        return when (s.luot) {
            Luot.CHUAN_BI -> "Đang chuẩn bị câu trả lời…"
            Luot.NOI -> "Đang nói…"
            Luot.NOI_CHEN -> "Đã ngừng câu trả lời trước. Bạn cứ nói tiếp."
            Luot.CHO -> when (s.nghe) {
                Nghe.DANG_NGHE -> if (s.dangXem) "Đang nghe và xem phần bạn đã chia sẻ." else "Đang nghe câu hỏi."
                Nghe.TAM_DUNG -> if (s.dangXem) "Đang xem phần bạn đã chia sẻ; đã tạm dừng nghe."
                    else "Lời nói lúc này không thành câu hỏi. Phiên vẫn bật."
                else -> "Chưa sẵn sàng để nghe."
            }
        }
    }

    /** Dòng ở ô Nghe: thiếu micro, lỗi nghe, nghỉ khi trợ lý nói, câu thử, rồi trạng thái gói (CauGoi của la-voice).
     *  Đường cáp (L-61): không dùng câu gói Google; xác nhận bằng "Nhận giọng qua máy tính" khi đang nghe thật. */
    fun oNghe(s: TrangThaiPhien): String = when {
        s.phien == Phien.DANG_CHAY && !s.coMic -> "Chưa có quyền micro. Bấm Cho phép micro để bật nghe."
        s.ngheThat == TrangThaiNghe.LOI && (s.loiNghe == "insufficient_permissions" || s.loiNghe == "mic_loi") ->
            "Micro chưa sẵn sàng. Kiểm tra quyền micro của Live Assistant rồi thử lại."
        s.ngheThat == TrangThaiNghe.LOI && s.loiNghe == PhienNghe.MA_KHOA_BAN -> KHOA_BAN
        s.ngheThat == TrangThaiNghe.LOI && s.goiChoNghe -> "Dịch vụ nhận giọng trên máy vừa ngắt. Thử lại."
        s.nghe == Nghe.NGHI_KHI_NOI -> "Tạm nghỉ khi trợ lý nói"
        s.duongNghe == DuongNghe.CAP -> if (s.nghe == Nghe.DANG_NGHE) "Nhận giọng qua máy tính" else "Đang kiểm tra nhận giọng qua cáp…"
        s.nghe == Nghe.DANG_NGHE && s.goi.trangThai == TrangThaiGoi.DA_CO_GOI_CHUA_THU -> NOI_THU
        else -> CauGoi.cau(s.goi)
    }

    // --- L-61: hai chế độ nhận giọng (android-ui-copy mục 3.1, la-po ac13f66) ---
    const val NHOM_NHAN_GIONG = "Nhận giọng"
    const val DUONG_CAP = "Qua máy tính (cần cắm cáp)"
    const val GIAI_THICH_CAP = "Dùng Whisper trên máy tính của bạn để nhận giọng. Giữ điện thoại cắm cáp vào máy tính khi dùng."
    const val DUONG_MAY = "Trên điện thoại"
    const val GIAI_THICH_MAY = "Không cần cáp. Có thể nhận sai nhiều hơn, nhất là từ kỹ thuật."
    const val DANG_KIEM_CAP = "Đang kiểm tra nhận giọng qua cáp…"
    const val CHUA_NOI_CAP = "Chưa kết nối nhận giọng qua cáp. Kiểm tra cáp và máy tính."
    /** Lý do về đường điện thoại cho thấy đã có thiết lập cáp (có token) mà nối không được, kể cả mất cáp giữa chừng. */
    private val LOI_CAP = setOf("tu_choi", "het_han", "http_403", "khong_ready", "mat_cap")

    /** Nhãn chế độ theo đường THẬT đang dùng; chưa biết mà phiên đang nghe thì đang kiểm cáp. null nếu app không có chế độ cáp. */
    fun duong(s: TrangThaiPhien): String? = when {
        !s.coCheDoCap -> null
        s.duongNghe == DuongNghe.CAP -> DUONG_CAP
        s.duongNghe == DuongNghe.MAY -> DUONG_MAY
        s.phien == Phien.DANG_CHAY && s.coMic -> DANG_KIEM_CAP
        else -> null
    }

    fun giaiThichDuong(s: TrangThaiPhien): String? = when (s.duongNghe) {
        DuongNghe.CAP -> GIAI_THICH_CAP
        DuongNghe.MAY -> if (s.coCheDoCap) GIAI_THICH_MAY else null
        null -> null
    }

    /** Có thiết lập cáp mà không nối được (không báo khi chưa từng giao token: khong_co_token). */
    fun canhBaoCap(s: TrangThaiPhien): String? =
        if (s.coCheDoCap && s.duongNghe == DuongNghe.MAY && s.lyDoDuong in LOI_CAP) CHUA_NOI_CAP else null

    /** Nút Thử lại ở ô Nghe: PhienNghe dừng vì lỗi, hoặc gói ở trạng thái cần kiểm lại. */
    fun canThuLai(s: TrangThaiPhien): Boolean = s.phien == Phien.DANG_CHAY && s.coMic &&
        (s.ngheThat == TrangThaiNghe.LOI || s.goi.trangThai == TrangThaiGoi.DICH_VU_NGAT || s.goi.trangThai == TrangThaiGoi.KHONG_DOC_DUOC)

    fun chiaSe(s: TrangThaiPhien): String? = when (s.chiaSe) {
        ChiaSe.CHUA -> null
        ChiaSe.CHUA_XAC_NHAN -> "Chưa xác nhận được bạn đang chia sẻ một ứng dụng hay toàn màn hình. " +
            "Hãy kiểm tra lựa chọn trong hộp chia sẻ của Android."
        ChiaSe.MOT_APP -> "Đang chia sẻ một ứng dụng"
        ChiaSe.TOAN_MAN_HINH -> "Bạn đang chia sẻ toàn màn hình. Nội dung đang hiện, kể cả thông tin riêng nếu xuất hiện, " +
            "có thể được gửi cho trợ lý. Nên chọn chỉ một ứng dụng."
        ChiaSe.NGUOI_DUNG_HUY -> "Chưa chia sẻ ứng dụng. Bạn có thể chọn lại khi cần trợ lý xem."
        ChiaSe.DA_DUNG -> "Chia sẻ đã dừng. Chọn lại ứng dụng nếu muốn trợ lý tiếp tục xem."
    }

    /** Lỗi của dịch vụ trả lời (6.2); null khi không có hoặc là mã điều khiển. */
    fun loiTraLoi(s: TrangThaiPhien): String? = s.loiTraLoi?.let { CauLoiTraLoi.cau(it, s.phien == Phien.DANG_CHAY) }

    /** Dòng tiền: theo settlement của yêu cầu lượt hiện tại, hoặc notice chưa rõ tiền của client. */
    fun tien(s: TrangThaiPhien): String? =
        s.tienYeuCau?.let { CauLoiTraLoi.tien(it.phase, it.status, it.vnd) }
            ?: if (s.tienChuaRo) CauLoiTraLoi.TIEN_CHUA_RO_NOTICE else null

    /** Lỗi đọc của lượt, hoặc máy không có giọng vi offline (T2): cùng câu mục 3. */
    fun loiDoc(s: TrangThaiPhien): String? =
        if (s.loiDoc != null || s.giong == false) "Chưa dùng được giọng trong máy. Kiểm tra gói giọng tiếng Việt rồi thử lại." else null

    fun khungNoi(s: TrangThaiPhien): String? =
        if (s.coQuyenKhungNoi) null else "Chưa bật khung nổi. Bạn vẫn có thể mở Live Assistant để dùng các điều khiển đã có."

    fun thongBao(s: TrangThaiPhien): String? =
        if (s.coThongBao) null else "Thông báo của Live Assistant đang tắt. Bạn có thể bật trong Cài đặt để theo dõi phiên."

    /** Mục 4: chưa xác nhận đường nhận dạng thì dùng câu chưa sẵn sàng. Đoạn riêng tư A3 đầy đủ chỉ dùng khi đã nối
     *  model trả lời, nên bản này khi gói đã sẵn sàng không thêm câu (BAN_THU đã nói phần hình và model). */
    fun riengTu(s: TrangThaiPhien): String? =
        if (s.goi.ngheDuoc || s.duongNghe == DuongNghe.CAP) null else "Nhận giọng trên máy chưa sẵn sàng."

    // Mục 6.1 (la-po 2ba3da2): bản A3 chưa nối model.
    /** Chú thích ô Bản thử, bản đã có INTERNET (L-60). Có key: câu riêng tư mục 4 khi nhận giọng và giọng đọc trong máy
     *  đều đã xác nhận, kèm câu nút mẫu; chưa xác nhận thì riengTu đã hiện "Nhận giọng trên máy chưa sẵn sàng.". */
    fun banThu(s: TrangThaiPhien): String = when {
        !s.coKey -> BAN_THU_CHUA_KEY
        s.giong != true -> NUT_MAU_KHONG_GUI
        // L-61: đường cáp đã xác nhận (đang nghe thật qua máy tính) → đoạn riêng tư bản cáp
        s.duongNghe == DuongNghe.CAP && s.ngheThat in setOf(TrangThaiNghe.NGHE, TrangThaiNghe.TAM_NGHI_KHI_DOC) ->
            RIENG_TU_A3_CAP + " " + NUT_MAU_KHONG_GUI
        s.duongNghe != DuongNghe.CAP && s.goi.ngheDuoc -> RIENG_TU_A3 + " " + NUT_MAU_KHONG_GUI
        else -> NUT_MAU_KHONG_GUI
    }

    // Mục 4 (ac13f66): bản hội thoại A3 qua cáp, nguyên văn.
    const val RIENG_TU_A3_CAP = "Âm thanh được chuyển qua cáp tới máy tính của bạn để Whisper nhận giọng, không gửi lên mạng " +
        "ngoài để nhận giọng. Giọng Google đã tải đọc câu trả lời ngay trên điện thoại. Chữ câu hỏi và hình cần thiết từ phần " +
        "bạn đã chọn chia sẻ được gửi tới ShopAIKey để tạo câu trả lời. Live Assistant không lưu ảnh màn hình thành tệp hay vào album."

    // Mục 4 (bản hội thoại A3: nhận dạng và giọng Google đều trên máy, đã nối model), nguyên văn.
    const val RIENG_TU_A3 = "Khi gói tiếng Việt đã sẵn sàng, Google nhận giọng ngay trên điện thoại; âm thanh không được gửi đi " +
        "để nhận dạng. Giọng Google đã tải cũng đọc câu trả lời trong máy. Chữ câu hỏi và hình cần thiết từ phần bạn đã chọn " +
        "chia sẻ được gửi tới ShopAIKey để tạo câu trả lời. Live Assistant không lưu ảnh màn hình thành tệp hay vào album."
    // Câu nút mẫu tách từ 6.3/6.4.
    const val NUT_MAU_KHONG_GUI = "Nút “Thử một lượt trả lời mẫu” vẫn đọc câu có sẵn, không gửi yêu cầu trả lời."
    // Mục 6.5 (la-po f736365): đã có quyền mạng (L-60) nhưng chưa có key.
    const val BAN_THU_CHUA_KEY = "Chưa có key nên câu hỏi bạn nói chưa được gửi tới dịch vụ trả lời. " + NUT_MAU_KHONG_GUI

    // NHÁP (chờ la-po): đã có key nhưng app chưa có quyền mạng.
    const val BAN_THU_CO_KEY = "Bản nối thử đã có key nhưng chưa có quyền mạng nên câu hỏi bạn nói chưa được gửi tới dịch vụ " +
        "trả lời. Nút “Thử một lượt trả lời mẫu” vẫn đọc câu có sẵn, không gửi yêu cầu trả lời."

    // Mục 6.3 (la-po f57613c): bản nối, thay BAN_THU 6.1 của APK mẫu abba1e4.
    const val BAN_THU = "Bản nối thử chưa có key và quyền mạng nên câu hỏi bạn nói chưa được gửi tới dịch vụ trả lời. " +
        "Nút “Thử một lượt trả lời mẫu” vẫn đọc câu có sẵn, không gửi yêu cầu trả lời."
    const val NUT_THU = "Thử một lượt trả lời mẫu"
    const val CAU_HOI_MAU = "Câu hỏi mẫu của bản thử"
    // Mục 3/6 (la-po cb6ff13): đang nghe để kiểm câu thử đầu tiên, gói đã cài nhưng chưa xác nhận; nút Thử lại.
    const val NOI_THU = "Nói một câu để kiểm tra nhận giọng trên máy."
    const val THU_LAI = "Thử lại"
    // Mục 3 (la-po ef25e03): bộ nhận dạng đang bị màn khác (A2) giữ khoá, kể cả khi bên đó tạm dừng nghe.
    const val KHOA_BAN = "Bộ nhận giọng đang được dùng ở màn khác. Kết thúc phiên nghe hoặc lượt thử ở đó rồi bấm Thử lại."

    // Nút (mục 6)
    const val BAT_DAU = "Bắt đầu"
    const val DUNG_PHIEN = "Dừng phiên"
    const val TAM_NGHE = "Tạm dừng nghe"
    const val TIEP_NGHE = "Tiếp tục nghe"
    const val DUNG_CHIA_SE = "Dừng chia sẻ"
    const val CHON_UNG_DUNG = "Chọn ứng dụng"
    const val CHON_LAI = "Chọn lại ứng dụng"
    const val HUY_TRA_LOI = "Hủy câu trả lời"
    const val BAT_KHUNG = "Bật khung nổi"
    const val TAT_KHUNG = "Tắt khung nổi"
    const val MO_APP = "Mở Live Assistant"
    const val CHO_PHEP_MIC = "Cho phép micro"
    const val DE_SAU = "Để sau"

    // Thông báo (mục 6)
    const val KENH = "Phiên Live Assistant"
    const val TIEU_DE = "Live Assistant đang hoạt động"

    /** Giải thích trước hộp quyền của Android (mục 2). */
    data class GiaiThich(val tieuDe: String, val noiDung: String, val nutChinh: String, val nutPhu: String = DE_SAU)

    val MIC = GiaiThich("Cho phép dùng micro",
        "Live Assistant cần micro để nghe câu hỏi khi bạn bật nghe. Bạn có thể tạm dừng nghe hoặc Dừng phiên bất cứ lúc nào.",
        CHO_PHEP_MIC)
    val CHIA_SE = GiaiThich("Chọn một ứng dụng để chia sẻ",
        "Chọn ứng dụng bạn muốn trợ lý xem trong hộp thoại Android. Chỉ nội dung bạn đồng ý chia sẻ mới được dùng để trả lời.\n\n" +
            "Ưu tiên chọn một ứng dụng thay vì toàn màn hình.",
        CHON_UNG_DUNG)
    val KHUNG_NOI = GiaiThich("Cho phép khung nổi",
        "Hiện khung điều khiển Live Assistant trên ứng dụng khác để xem trạng thái và dừng nhanh. Quyền này không tự bật micro " +
            "hoặc chia sẻ hình.\n\nTrong Cài đặt Android, bật quyền cho Live Assistant rồi quay lại.",
        "Mở cài đặt khung nổi")
    val THONG_BAO = GiaiThich("Cho phép thông báo phiên",
        "Hiện trạng thái phiên để bạn biết khi nào trợ lý đang nghe hoặc xem.", "Cho phép thông báo")
    /** Mục 3: giải thích đặt cạnh nút Tải gói. */
    const val GIAI_THICH_TAI = "Cần tải gói tiếng Việt để Google nhận giọng ngay trên điện thoại. Việc tải dùng mạng qua " +
        "dịch vụ Google; chỉ bật nghe khi đã kiểm tra gói trên máy sẵn sàng."
}
