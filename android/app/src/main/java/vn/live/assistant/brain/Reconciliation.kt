package vn.live.assistant.brain

/** Mốc usage do caller cung cấp; không gọi shop hay suy ra ngày shop. */
data class UsageSnapshot(val day: String, val keyRef: String, val creditToVnd: String?, val totalVnd: String)
data class AuditRequest(val id: String, val vnd: String, val status: CostStatus)

object Reconciliation {
    private fun sameScope(a: UsageSnapshot, b: UsageSnapshot): Boolean {
        val x = runCatching { Money.parse(requireNotNull(a.creditToVnd)) }.getOrNull() ?: return false
        val y = runCatching { Money.parse(requireNotNull(b.creditToVnd)) }.getOrNull() ?: return false
        return a.day == b.day && a.keyRef == b.keyRef && x.signum() > 0 && x.compareTo(y) == 0
    }
    fun compare(before: UsageSnapshot, after: UsageSnapshot, requests: List<AuditRequest>,
                pendingIds: List<String> = emptyList()): Map<String, Any?> {
        if (!sameScope(before, after)) return mapOf("error" to "scope_changed")
        val delta = Money.parse(after.totalVnd) - Money.parse(before.totalVnd)
        if (delta.signum() < 0) return mapOf("error" to "usage_decreased")
        if (requests.map { it.id }.toSet().size != requests.size) return mapOf("error" to "duplicate_request")
        val total = Money.sum(requests.map { Money.parse(it.vnd) })
        val unresolved = Money.sum(requests.filter {
            it.status == CostStatus.RESERVED || it.status == CostStatus.UNKNOWN
        }.map { Money.parse(it.vnd) })
        val clean = pendingIds.isEmpty() && requests.none { it.status == CostStatus.RESERVED }
        val difference = total - delta
        return mapOf("ledger_vnd" to Money.text(total), "shop_delta_vnd" to Money.text(delta),
            "difference_vnd" to Money.text(difference), "unknown_or_reserved_vnd" to Money.text(unresolved),
            "within10" to (difference.abs() <= delta.movePointLeft(1)),
            "drain_clean" to clean, "ready_for_review" to clean,
            "unknown_ids" to requests.filter { it.status == CostStatus.UNKNOWN }.map { it.id })
    }

    /** Chỉ tính headroom, KHÔNG cấp quyền GO kể cả khi đủ tiền. */
    fun beforeAndroidGo(dayStart: UsageSnapshot, beforeGo: UsageSnapshot,
                        runCapVnd: String, androidDayVnd: String): Map<String, Any?> {
        if (!sameScope(dayStart, beforeGo)) return mapOf("error" to "scope_changed")
        val spent = Money.parse(beforeGo.totalVnd) - Money.parse(dayStart.totalVnd)
        if (spent.signum() < 0) return mapOf("error" to "usage_decreased")
        val run = Money.parse(runCapVnd); val local = Money.parse(androidDayVnd)
        return mapOf("team_day_vnd" to Money.text(spent), "headroom_ok" to
            (run.signum() > 0 && spent + run <= Money.parse("20000") && local + run <= BudgetLedger.DAY_CAP),
            "grants_go" to false)
    }
}
