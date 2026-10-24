package vn.live.assistant.phien

import vn.live.assistant.brain.CostStatus
import vn.live.assistant.brain.SendPhase

/** android-ui-copy mục 6.2 (la-po dfe24e4, khớp bảng mã la-brain f6054e6/bb43909). Không hiện nguyên mã. */
object CauLoiTraLoi {
    /** Mã điều khiển: người dùng/app tự dừng, không phải lỗi dịch vụ. */
    val DIEU_KHIEN = setOf("user_stop", "huy", "dung_phien", "session_stop", "barge_in", "superseded", "hedge_lost")

    /** Câu cho mã lỗi trả lời; null nếu là mã điều khiển. [phienBat]: thêm "Phiên vẫn bật." chỉ khi phiên còn bật. */
    fun cau(ma: String, phienBat: Boolean): String? = when (ma) {
        in DIEU_KHIEN, "complete" -> null
        "invalid_frame", "request_too_large" -> "Chưa chuẩn bị được câu hỏi hoặc hình hợp lệ để gửi. Nhờ team kiểm tra bản thử."
        "invalid_model", "invalid_price" -> "Cấu hình dịch vụ trả lời chưa sẵn sàng. Nhờ team kiểm tra bản thử."
        // Mục 6.2/6.5 (la-po a5b0895): chưa có cấu hình lượt thử được duyệt, chặn trước gửi
        "chua_co_luot_thu" -> "Chưa có lượt thử được duyệt nên câu hỏi chưa được gửi tới dịch vụ trả lời."
        "transport_stalled" -> "Yêu cầu trước chưa kết thúc. Chưa thể gửi câu hỏi mới."
        // budgetReason hiện chỉ UNKNOWN: luôn dùng câu quỹ chung (câu ngày/giờ là dự phòng, chưa dùng)
        "budget_denied" -> "Quỹ còn lại không đủ cho câu trả lời mới." + if (phienBat) " Phiên vẫn bật." else ""
        "key_unavailable" -> "Chưa lấy được key cho dịch vụ trả lời. Nhờ team kiểm tra cấu hình key."
        "invalid_key" -> "Key cho dịch vụ trả lời chưa hợp lệ. Nhờ team kiểm tra lại."
        "permission_denied" -> "App chưa được phép kết nối dịch vụ trả lời. Nhờ team kiểm tra bản app."
        "dns_error", "connect_error", "tls_error", "connect_timeout" -> "Chưa kết nối được dịch vụ trả lời."
        "http_error" -> "Dịch vụ trả lời báo lỗi. Chưa trả lời được câu này."
        "network_error" -> "Kết nối tới dịch vụ trả lời bị lỗi. Câu trả lời có thể chưa đầy đủ."
        "header_timeout" -> "Dịch vụ trả lời chưa phản hồi kịp. Chưa có câu trả lời cho lượt này."
        "first_text_timeout" -> "Dịch vụ trả lời chậm. Chưa có câu trả lời cho lượt này."
        "total_turn_timeout" -> "Đã hết thời gian chờ mà chưa có câu trả lời."
        "total_after_text_timeout" -> "Câu trả lời chưa xong đã hết thời gian chờ. Phần đã nhận có thể chưa đủ."
        "final_audio_timeout" -> "Đã hết thời gian chờ phát câu trả lời."
        "not_sse", "invalid_sse" -> "Dịch vụ trả lời gửi dữ liệu chưa đọc được. Chưa trả lời được câu này."
        "upstream_error", "truncated_stream" -> "Chưa nhận được câu trả lời đầy đủ từ dịch vụ."
        "empty_response" -> "Dịch vụ chưa trả về nội dung trả lời. Câu hỏi này chưa được trả lời."
        "idle_30s", "drain_90s", "pool_full" -> "Đã ngừng chờ dịch vụ trả lời."
        // Mã nội bộ/vòng đời còn lại (missing_usage, ledger_error, client_closed, …): câu chung mục 6.3 (la-po f57613c),
        // không quy thành lỗi kết nối
        else -> "App gặp lỗi khi xử lý yêu cầu này. Nhờ team kiểm tra bản thử."
    }

    /** Notice của client khi một yêu cầu đã gửi bị ép đóng mà chưa rõ tiền. */
    const val TIEN_CHUA_RO_NOTICE = "Chưa xác định được tiền của một yêu cầu đã gửi. Khoản giữ chỗ vẫn tính vào trần tiền."

    /** Dòng tiền của yêu cầu theo settlement. 0đ CHỈ khi NOT_SENT + FINAL + vnd = 0 cùng lúc; không suy từ delivery. */
    fun tien(phase: SendPhase, status: CostStatus?, vnd: String?): String? = when {
        phase == SendPhase.NOT_SENT && status == CostStatus.FINAL && vnd != null && vnd.toBigDecimalOrNull()?.signum() == 0 ->
            "Yêu cầu này chưa được gửi nên không phát sinh tiền."
        phase == SendPhase.BODY_STARTED && status == CostStatus.UNKNOWN -> "Chưa xác định được tiền của yêu cầu đã gửi."
        // Mục 6.3: chỉ số settlement đã chốt hợp lệ (FINAL/ESTIMATED), không dùng RESERVED/UNKNOWN/null
        phase == SendPhase.BODY_STARTED && vnd != null && (status == CostStatus.FINAL || status == CostStatus.ESTIMATED) ->
            "Tiền của yêu cầu: ${vnd}đ."
        else -> null
    }
}
