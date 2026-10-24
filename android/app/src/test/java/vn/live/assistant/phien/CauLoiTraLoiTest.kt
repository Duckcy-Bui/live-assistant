package vn.live.assistant.phien

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import vn.live.assistant.brain.CostStatus
import vn.live.assistant.brain.SendPhase
import vn.live.assistant.brain.StartCode

class CauLoiTraLoiTest {
    @Test fun maTheoMuc62() {
        assertEquals("App chưa được phép kết nối dịch vụ trả lời. Nhờ team kiểm tra bản app.", CauLoiTraLoi.cau("permission_denied", true))
        assertEquals("Chưa lấy được key cho dịch vụ trả lời. Nhờ team kiểm tra cấu hình key.", CauLoiTraLoi.cau("key_unavailable", true))
        assertEquals("Dịch vụ trả lời báo lỗi. Chưa trả lời được câu này.", CauLoiTraLoi.cau("http_error", true))
        assertEquals("Dịch vụ chưa trả về nội dung trả lời. Câu hỏi này chưa được trả lời.", CauLoiTraLoi.cau("empty_response", true))
        assertEquals("Chưa kết nối được dịch vụ trả lời.", CauLoiTraLoi.cau("tls_error", true))
        // "Phiên vẫn bật" chỉ khi phiên còn bật
        assertEquals("Quỹ còn lại không đủ cho câu trả lời mới. Phiên vẫn bật.", CauLoiTraLoi.cau("budget_denied", true))
        assertEquals("Quỹ còn lại không đủ cho câu trả lời mới.", CauLoiTraLoi.cau("budget_denied", false))
        // mã điều khiển không phải lỗi dịch vụ
        for (ma in listOf("huy", "dung_phien", "barge_in", "superseded", "session_stop", "user_stop", "hedge_lost"))
            assertNull(ma, CauLoiTraLoi.cau(ma, true))
        // mã nội bộ: câu chung 6.3, không quy thành lỗi kết nối
        for (ma in listOf("missing_usage", "ledger_error", "client_closed"))
            assertEquals("App gặp lỗi khi xử lý yêu cầu này. Nhờ team kiểm tra bản thử.", CauLoiTraLoi.cau(ma, true))
        assertNull(CauLoiTraLoi.cau("complete", true))
        // mọi mã StartRejected đều có câu (không hiện nguyên mã)
        for (c in StartCode.entries) assertEquals(true, CauLoiTraLoi.cau(c.wire, true)?.contains("_") == false)
    }

    @Test fun tien0dChiKhiChuaGuiVaDaChot0() {
        val khong = "Yêu cầu này chưa được gửi nên không phát sinh tiền."
        assertEquals(khong, CauLoiTraLoi.tien(SendPhase.NOT_SENT, CostStatus.FINAL, "0"))
        // chưa reserve: status/vnd null, không tự đổi 0
        assertNull(CauLoiTraLoi.tien(SendPhase.NOT_SENT, null, null))
        assertNull(CauLoiTraLoi.tien(SendPhase.NOT_SENT, CostStatus.UNKNOWN, "12"))
        // đã gửi: không bao giờ báo không phát sinh tiền
        assertEquals("Chưa xác định được tiền của yêu cầu đã gửi.", CauLoiTraLoi.tien(SendPhase.BODY_STARTED, CostStatus.UNKNOWN, "40"))
        assertEquals("Tiền của yêu cầu: 3.4đ.", CauLoiTraLoi.tien(SendPhase.BODY_STARTED, CostStatus.ESTIMATED, "3.4"))
        assertEquals("Tiền của yêu cầu: 3.4đ.", CauLoiTraLoi.tien(SendPhase.BODY_STARTED, CostStatus.FINAL, "3.4"))
        // số giữ chỗ chưa chốt không hiện như tiền
        assertNull(CauLoiTraLoi.tien(SendPhase.BODY_STARTED, CostStatus.RESERVED, "40"))
        assertNull(CauLoiTraLoi.tien(SendPhase.BODY_STARTED, null, null))
    }
}
