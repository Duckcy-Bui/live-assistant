package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class BrainInvariantsTest {
    @Test fun admissionAtomicAcrossTwoLedgersAndZeroStillAllowed() {
        val store = TestLedgerStore(); val clock = TestClock()
        val ledgers = listOf(BudgetLedger(store, clock), BudgetLedger(store, clock))
        val pool = Executors.newFixedThreadPool(2); val start = CountDownLatch(1)
        try {
            val futures = ledgers.mapIndexed { index, ledger -> pool.submit<Admission> {
                check(start.await(5, TimeUnit.SECONDS)); ledger.reserve("request-$index", "3000")
            } }
            start.countDown()
            val results = futures.map { it.get(5, TimeUnit.SECONDS) }
            assertEquals(1, results.count { it == Admission.RESERVED })
            assertEquals(1, results.count { it == Admission.BUDGET })
            assertEquals("3000", Money.text(ledgers[0].snapshot().dayVnd))
            assertEquals(Admission.RESERVED, ledgers[0].reserve("rest", "2000"))
            assertEquals(Admission.RESERVED, ledgers[1].reserve("local", "0"))
            assertEquals(Admission.DUPLICATE, ledgers[0].reserve("local", "0"))
            assertEquals(Admission.BUDGET, ledgers[0].reserve("paid", ".0000001"))
        } finally { pool.shutdownNow() }
    }

    @Test fun failedStoreTransactionDoesNotPartiallyAdmit() {
        val store = TestLedgerStore(); val clock = TestClock()
        val failing = object : LedgerStore {
            override fun <T> transaction(block: LedgerTransaction.() -> T): T = store.transaction {
                block()
                throw IllegalStateException("fixture_commit_failed")
            }
        }
        assertThrows(IllegalStateException::class.java) { BudgetLedger(failing, clock).reserve("r", "5000") }
        assertEquals(emptyList<LedgerRequest>(), BudgetLedger(store, clock).snapshot().requests)
    }

    @Test fun promotedMetadataDoesNotSpendSpeculativeBucket() {
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        val draft = TurnBudgetGate(ledger, "sid:1:utt", true)
        assertEquals(Admission.RESERVED, draft.reserve("draft", "39"))
        assertEquals(Admission.SPECULATIVE_CAP, draft.reserveHedge("deferred", "50"))
        assertFalse(ledger.snapshot().requests.any { it.id == "deferred" })
        draft.promote()
        assertEquals(Admission.RESERVED, draft.reserveHedge("deferred", "50"))
        val sameBucketDraft = TurnBudgetGate(ledger, "sid:1:utt", true)
        assertEquals(Admission.RESERVED, sameBucketDraft.reserve("last-spec", "1"))
        assertEquals(Admission.SPECULATIVE_CAP, sameBucketDraft.reserve("over", ".01"))
        assertEquals(setOf("sid:1:utt"), ledger.snapshot().requests.map { it.bucket }.toSet())
        assertEquals("90", Money.text(ledger.snapshot().dayVnd))
    }

    @Test fun unknownIsNotRefundedAndFinalNeverDowngraded() {
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        ledger.reserve("r", "12.5"); ledger.markUnknown("r")
        assertEquals("12.5", Money.text(ledger.snapshot().dayVnd))
        ledger.settle("r", "7.00", CostStatus.FINAL)
        ledger.markUnknown("r"); ledger.settle("r", "7", CostStatus.ESTIMATED)
        assertEquals(CostStatus.FINAL, ledger.snapshot().requests.single().status)
        assertThrows(IllegalArgumentException::class.java) { ledger.settle("r", "6", CostStatus.FINAL) }
        assertEquals("7", Money.text(ledger.snapshot().dayVnd))
    }

    @Test fun admissionRetainsFullReserveWhenUsageExceedsBound() {
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        ledger.reserve("r", "20"); ledger.settle("r", "5001", CostStatus.ESTIMATED)
        assertEquals("5001", Money.text(ledger.snapshot().dayVnd))
        assertEquals(Admission.BUDGET, ledger.reserve("next", ".01"))
        assertEquals(Admission.RESERVED, ledger.reserve("local", "0"))
    }

    @Test fun headroomRejectsMissingOrChangedRateButNeverGrantsGo() {
        val a = UsageSnapshot("2026-10-23", "fixture", "3250", "100")
        val b = a.copy(totalVnd = "19100")
        for (rate in listOf(null, "1", "0", "-1", "NaN", "Infinity", "true")) {
            assertEquals(mapOf("error" to "scope_changed"),
                Reconciliation.beforeAndroidGo(a, b.copy(creditToVnd = rate), "1000", "0"))
        }
        val result = Reconciliation.beforeAndroidGo(a, b.copy(creditToVnd = "3250.00"), "1000", "0")
        assertEquals(true, result["headroom_ok"])
        assertEquals(false, result["grants_go"])
    }

    @Test fun cleanAndWithinTenAreIndependentAndUnknownIncluded() {
        val a = UsageSnapshot("2026-10-23", "fixture", "3250", "100")
        val b = a.copy(totalVnd = "140")
        val held = Reconciliation.compare(a, b, listOf(AuditRequest("r", "40", CostStatus.RESERVED)))
        assertEquals(true, held["within10"]); assertEquals(false, held["drain_clean"])
        val unknown = Reconciliation.compare(a, b, listOf(AuditRequest("r", "40", CostStatus.UNKNOWN)))
        assertEquals("40", unknown["unknown_or_reserved_vnd"])
        assertEquals(listOf("r"), unknown["unknown_ids"])
    }

    @Test fun cacheBreakpointNeverCoversHistoryOrDynamicSuffix() {
        val p = BrainProfile("chung", "Chung", "Ổn định", "STT_ONLY_SENTINEL")
        val b = PromptBuilder.build(p, "Câu hỏi", history = listOf(HistoryMessage("user", "Cũ")),
            cacheSystemPrompt = true, systemSuffix = "Không có ảnh hiện tại")
        @Suppress("UNCHECKED_CAST") val system = b["system"] as List<Map<String, Any?>>
        assertEquals(2, system.size)
        assertEquals("Ổn định", system[0]["text"])
        assertTrue(system[0].containsKey("cache_control"))
        assertFalse(system[1].containsKey("cache_control"))
        assertEquals("\n\nKhông có ảnh hiện tại", system[1]["text"])
        assertFalse(b.toString().contains("STT_ONLY_SENTINEL"))
        assertFalse(b["messages"].toString().contains("cache_control"))
        assertFalse(PromptBuilder.build(p, "Câu hỏi").toString().contains("cache_control"))
        assertFalse(PromptBuilder.build(p, "Câu hỏi", "claude-haiku-4-5-20251001").containsKey("thinking"))
    }

    @Test fun missingPriceFailsClosedAndReserveUsesHighestCachePrice() {
        val rate = TokenRate("1", "5", ".1", "2")
        assertNull(Pricing.estimate(TokenUsage(1, 1, cacheWrite = 1), rate.copy(cacheWrite = null)))
        val held = Pricing.reserveRequest(rate, "é🐈", "system", maxTokens = 240)
        val expected = Pricing.estimate(TokenUsage(256 + 6 + 6, 240), rate.copy(input = "2"))!!.vnd
        assertEquals(0, expected.compareTo(held))
        assertThrows(IllegalArgumentException::class.java) { Money.parse("NaN") }
        assertThrows(IllegalArgumentException::class.java) { Money.parse("-0.1") }
    }

    @Test fun imageBoundRejectsInvalidJpegAndDimensions() {
        assertThrows(IllegalArgumentException::class.java) { Pricing.jpegDimensions(byteArrayOf(-1, -40, -1, -39)) }
        // SOF0, 1280×720; không decode ảnh/không lấy khung riêng tư.
        val image = byteArrayOf(-1, -40, -1, -64, 0, 8, 8, 2, -48, 5, 0, 0)
        assertEquals(1280 to 720, Pricing.jpegDimensions(image))
        val rate = TokenRate("1", "5", ".1", "1.25")
        assertTrue(Pricing.reserveRequest(rate, "", "", image = image) > Pricing.reserveRequest(rate, "", ""))
        val tooWide = image.copyOf().apply { this[10] = 1 }
        assertThrows(IllegalArgumentException::class.java) { Pricing.jpegDimensions(tooWide) }
    }
}
