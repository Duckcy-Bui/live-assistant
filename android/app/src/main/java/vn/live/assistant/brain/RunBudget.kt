package vn.live.assistant.brain

import java.math.BigDecimal
import java.time.OffsetDateTime

/** GO metadata, không phải chữ ký/secret. App đọc file riêng đã được lead đặt; không tự sinh run. */
data class RunBudget(val runId: String, val capVnd: String, val goRef: String,
                     val expiresAtMillis: Long? = null) {
    val cap: BigDecimal = run {
        require(capVnd.length <= 64 && Regex("[0-9]+(\\.[0-9]+)?").matches(capVnd)) { "invalid_run_cap" }
        Money.parse(capVnd)
    }
    init {
        require(Regex("[A-Za-z0-9_.:-]{1,64}").matches(runId)) { "invalid_run_id" }
        require(Regex("[A-Za-z0-9_.:-]{1,64}").matches(goRef)) { "invalid_go_ref" }
        require(cap.signum() > 0 && cap <= BudgetLedger.DAY_CAP) { "invalid_run_cap" }
        require(expiresAtMillis == null || expiresAtMillis > 0) { "invalid_run_expiry" }
    }
    fun validAt(wallMillis: Long) = expiresAtMillis == null || wallMillis < expiresAtMillis
    companion object {
        /** Fail closed; không trả nội dung JSON/lỗi parse cho log. Không đọc file/key trong brain. */
        fun fromGoJson(text: String): RunBudget? = try {
            require(text.toByteArray(Charsets.UTF_8).size <= 4096)
            val obj = StreamJson.parse(text) as? Map<*, *> ?: error("invalid_go")
            val required = setOf("version", "run_id", "cap_vnd", "go_ref")
            require(obj.keys.containsAll(required) && (obj.keys - required).all { it == "het_han" })
            require((obj["version"] as? StreamJson.Number)?.raw == "1")
            val expiry = if (obj.containsKey("het_han"))
                OffsetDateTime.parse(obj["het_han"] as String).toInstant().toEpochMilli() else null
            RunBudget(obj["run_id"] as String, obj["cap_vnd"] as String, obj["go_ref"] as String, expiry)
        } catch (_: Exception) { null }
    }
}
