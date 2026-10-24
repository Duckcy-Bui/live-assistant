package vn.live.assistant.brain

/** Adapter JVM test có rollback, không dùng Android SQLite stub làm bằng chứng persistence. */
class TestLedgerStore(initial: List<LedgerRequest> = emptyList()) : LedgerStore {
    private var rows = initial.associateBy { it.id }.toMutableMap()
    @Synchronized override fun <T> transaction(block: LedgerTransaction.() -> T): T {
        val next = rows.toMutableMap()
        val tx = object : LedgerTransaction {
            override fun requests() = next.values.toList()
            override fun insert(request: LedgerRequest) {
                require(request.id !in next)
                next[request.id] = request
            }
            override fun update(request: LedgerRequest) {
                require(request.id in next)
                next[request.id] = request
            }
        }
        val result = tx.block()
        rows = next
        return result
    }
    fun reopen() = transaction { TestLedgerStore(requests()) }
}
class TestClock : BrainClock {
    var wall = java.time.ZonedDateTime.parse("2026-10-23T23:59:00+07:00[Asia/Bangkok]").toInstant().toEpochMilli()
    var mono = 100_000_000L
    override fun wallMillis() = wall
    override fun monotonicMillis() = mono
}
