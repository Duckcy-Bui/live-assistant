package vn.live.assistant.phien

import vn.live.assistant.brain.RunBudget

// L-60 (lead 10:37/10:46): lượt thử trả tiền chỉ chạy khi có tệp GO do lead đặt vào vùng riêng của app (qua adb run-as,
// không chứa key). Schema và kiểm dạng do la-brain RunBudget.fromGoJson giữ (một nguồn); trần theo run_id được
// BudgetLedger.reserve kiểm atomic cùng giao dịch ngày/giờ, kể cả hạn dùng (expiresAtMillis).
object CauHinhGo {
    /** Đường tương đối trong filesDir của app. */
    const val TEP = "go/a3-run.json"
    const val TOI_DA_BYTE = 4096

    /** RunBudget từ nội dung tệp, hoặc null nếu thiếu/sai dạng/đã hết hạn tại [bayGioMs]. */
    fun doc(text: String, bayGioMs: Long): RunBudget? = RunBudget.fromGoJson(text)?.takeIf { it.validAt(bayGioMs) }
}
