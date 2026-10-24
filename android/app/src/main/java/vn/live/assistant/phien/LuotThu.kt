package vn.live.assistant.phien

import vn.live.assistant.brain.StreamJson
import java.math.BigDecimal
import java.time.OffsetDateTime

// L-60 (lead 10:37): lượt thử trả tiền chỉ chạy khi có cấu hình GO do lead đặt vào vùng riêng của app (qua adb run-as,
// không chứa key). Thiếu / sai dạng / hết hạn → không gửi yêu cầu nào. Trần theo run_id do BudgetLedger.reserve của
// la-brain giữ atomic; ở đây chỉ đọc và kiểm dạng.

data class LuotThu(val runId: String, val capVnd: String, val goRef: String, val hetHanMs: Long?)

object CauHinhGo {
    /** Đường tương đối trong filesDir của app. */
    const val TEP = "go/a3-run.json"
    const val TOI_DA_BYTE = 4096
    private val MA = Regex("[A-Za-z0-9_.:-]{1,64}")
    private val KHOA = setOf("version", "run_id", "cap_vnd", "go_ref", "het_han")

    /** Schema thống nhất với la-brain RunBudget.fromGoJson (lead 10:41): version = 1 bắt buộc; run_id, cap_vnd, go_ref bắt
     *  buộc; het_han tuỳ chọn. null nếu sai dạng, có trường lạ (không nhận nhầm tệp chứa key), trần ≤0 hoặc > 5.000đ, hoặc
     *  đã hết hạn. */
    fun doc(json: String, bayGioMs: Long): LuotThu? = runCatching {
        require(json.toByteArray(Charsets.UTF_8).size <= TOI_DA_BYTE)
        @Suppress("UNCHECKED_CAST") val d = StreamJson.parse(json) as Map<String, Any?>
        require(d.keys.all { it in KHOA })
        require((d["version"] as StreamJson.Number).raw == "1")
        val runId = d["run_id"] as String
        val goRef = d["go_ref"] as String
        val cap = d["cap_vnd"] as String
        require(MA.matches(runId) && MA.matches(goRef))
        val c = BigDecimal(cap)
        require(c.signum() > 0 && c <= BigDecimal("5000"))
        val het = (d["het_han"] as String?)?.let { OffsetDateTime.parse(it).toInstant().toEpochMilli() }
        require(het == null || het > bayGioMs)
        LuotThu(runId, c.stripTrailingZeros().toPlainString(), goRef, het)
    }.getOrNull()
}
