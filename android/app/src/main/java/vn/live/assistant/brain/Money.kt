package vn.live.assistant.brain

import java.math.BigDecimal

/** Tiền đi qua chuỗi thập phân, không qua Float/Double; không làm tròn khi cộng sổ. */
object Money {
    val ZERO: BigDecimal = BigDecimal.ZERO
    fun parse(text: String): BigDecimal = BigDecimal(text).also {
        require(it.signum() >= 0) { "invalid_money" }
    }
    fun text(value: BigDecimal): String = value.stripTrailingZeros().toPlainString()
    fun sum(values: Iterable<BigDecimal>): BigDecimal = values.fold(ZERO, BigDecimal::add)
}

enum class CostStatus(val wire: String) {
    RESERVED("reserved"), ESTIMATED("estimated"), FINAL("final"), UNKNOWN("unknown");
    companion object {
        fun parse(value: String): CostStatus = entries.firstOrNull { it.wire == value }
            ?: throw IllegalArgumentException("invalid_status")
    }
}
