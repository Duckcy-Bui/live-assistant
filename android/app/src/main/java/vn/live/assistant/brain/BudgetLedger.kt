package vn.live.assistant.brain

import java.math.BigDecimal
import java.time.Instant
import java.time.ZoneId

interface BrainClock {
    fun wallMillis(): Long
    fun monotonicMillis(): Long
}

data class LedgerRequest(
    val id: String, val day: String, val reserved: BigDecimal, val amount: BigDecimal,
    val status: CostStatus, val bucket: String?, val speculative: Boolean,
    val wallMillis: Long, val monotonicMillis: Long,
    val runId: String? = null, val runCapVnd: BigDecimal? = null,
)

/** Phải commit/rollback nguyên transaction, kể cả nhiều Ledger cùng dùng một store. */
interface LedgerTransaction {
    fun requests(): List<LedgerRequest>
    fun insert(request: LedgerRequest)
    fun update(request: LedgerRequest)
}
interface LedgerStore {
    fun <T> transaction(block: LedgerTransaction.() -> T): T
}

enum class Admission { RESERVED, DUPLICATE, BUDGET, SPECULATIVE_CAP, RUN_REQUIRED, RUN_BUDGET }
data class LedgerSnapshot(val day: String, val dayVnd: BigDecimal, val hourVnd: BigDecimal,
                          val requests: List<LedgerRequest>)

/** L-58: ngày cục bộ 5.000đ, giờ trượt 7.000đ luôn bật, không phụ thuộc observe/memory. */
class BudgetLedger(private val store: LedgerStore, private val clock: BrainClock) {
    companion object {
        val DAY_CAP: BigDecimal = BigDecimal("5000")
        val HOUR_CAP: BigDecimal = BigDecimal("7000")
        private val ZONE = ZoneId.of("Asia/Bangkok")
    }
    private fun day(wall: Long) = Instant.ofEpochMilli(wall).atZone(ZONE).toLocalDate().toString()
    private fun rolling(rows: List<LedgerRequest>, wall: Long, mono: Long) = Money.sum(
        rows.filter {
            // Giống oracle Python: lùi giờ hoặc reboot giữ khoản cũ một cách bảo thủ.
            maxOf(0L, minOf(wall - it.wallMillis, mono - it.monotonicMillis)) < 3_600_000L
        }.map { it.amount })

    fun reserve(id: String, upperVnd: String, bucket: String? = null,
                speculativeCapVnd: String? = null, runBudget: RunBudget? = null): Admission {
        val amount = Money.parse(upperVnd)
        val cap = speculativeCapVnd?.let(Money::parse)
        require(id.isNotEmpty() && id.codePointCount(0, id.length) <= 128) { "invalid_request_id" }
        return store.transaction {
            val rows = requests()
            if (rows.any { it.id == id }) return@transaction Admission.DUPLICATE
            val wall = clock.wallMillis(); val mono = clock.monotonicMillis(); val today = day(wall)
            if (runBudget != null) {
                val cohort = rows.filter { it.runId == runBudget.runId }
                if (!runBudget.validAt(wall) || cohort.any { it.runCapVnd?.compareTo(runBudget.cap) != 0 } ||
                    Money.sum(cohort.map { it.amount }) + amount > runBudget.cap)
                    return@transaction Admission.RUN_BUDGET
            }
            if (amount.signum() > 0) {
                val daily = Money.sum(rows.filter { it.day == today }.map { it.amount })
                if (daily >= DAY_CAP || daily + amount > DAY_CAP ||
                    rolling(rows, wall, mono) + amount > HOUR_CAP) return@transaction Admission.BUDGET
                if (bucket != null && cap != null) {
                    val subtotal = Money.sum(rows.filter { it.bucket == bucket && it.speculative }.map { it.amount })
                    if (subtotal + amount > cap) return@transaction Admission.SPECULATIVE_CAP
                }
            }
            // Khoản 0đ vẫn có ID duy nhất và metadata; không bỏ qua duplicate.
            insert(LedgerRequest(id, today, amount, amount, CostStatus.RESERVED, bucket,
                bucket != null && cap != null, wall, mono, runBudget?.runId, runBudget?.cap))
            Admission.RESERVED
        }
    }

    fun settle(id: String, vnd: String, status: CostStatus = CostStatus.ESTIMATED) {
        require(status == CostStatus.ESTIMATED || status == CostStatus.FINAL) { "invalid_status" }
        val amount = Money.parse(vnd)
        store.transaction {
            val row = requests().firstOrNull { it.id == id } ?: errorInput("not_reserved")
            if (row.status == CostStatus.FINAL || row.status == status) {
                require(row.amount.compareTo(amount) == 0) { "conflicting_settlement" }
                return@transaction // Không cộng hai lần, không hạ final về estimated.
            }
            update(row.copy(amount = amount, status = status))
        }
    }

    fun markUnknown(id: String) = store.transaction {
        requests().firstOrNull { it.id == id && it.status == CostStatus.RESERVED }?.let {
            update(it.copy(status = CostStatus.UNKNOWN))
        }
        Unit
    }

    fun snapshot(): LedgerSnapshot = store.transaction {
        val rows = requests().sortedBy { it.id }
        val wall = clock.wallMillis(); val mono = clock.monotonicMillis(); val today = day(wall)
        LedgerSnapshot(today, Money.sum(rows.filter { it.day == today }.map { it.amount }),
            rolling(rows, wall, mono), rows)
    }
    private fun errorInput(message: String): Nothing = throw IllegalArgumentException(message)
}

/** Admission thuần. Caller hedge có thể đợi promote khi trả SPECULATIVE_CAP; chưa có HTTP ở A3 này. */
class TurnBudgetGate(private val ledger: BudgetLedger, val bucket: String,
                     speculative: Boolean = true, private val capVnd: String = "40", val runBudget: RunBudget? = null) {
    @Volatile var speculative: Boolean = speculative
        private set
    @Synchronized fun promote() { speculative = false }
    @Synchronized fun reserve(id: String, upperVnd: String): Admission =
        ledger.reserve(id, upperVnd, bucket, if (speculative) capVnd else null, runBudget)
    /** Mọi POST phải qua đây; reserve không GO chỉ là primitive cục bộ (vectors/TTS 0đ). */
    @Synchronized fun reserveForPost(id: String, upperVnd: String): Admission =
        if (runBudget == null) Admission.RUN_REQUIRED else reserve(id, upperVnd)
    fun reserveHedge(id: String, upperVnd: String): Admission = reserve(id, upperVnd)
    fun settle(id: String, vnd: String, status: CostStatus) = ledger.settle(id, vnd, status)
    fun markUnknown(id: String) = ledger.markUnknown(id)
}
