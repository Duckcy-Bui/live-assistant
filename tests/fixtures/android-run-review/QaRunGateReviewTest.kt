package vn.live.assistant.phien

import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.brain.*
import vn.live.assistant.giong.GiaoChuTraLoi

class QaRunGateReviewTest {
    private fun exercise(expireWhileCapturing: Boolean, goPresent: Boolean, keyUnavailable: Boolean) {
        val clock = TestClock()
        val ledger = BudgetLedger(TestLedgerStore(), clock)
        val run = RunBudget("qa-run", "300", "fixture-go", if (expireWhileCapturing) clock.wall + 1 else null)
        val frameReads = AtomicInteger(); val keyReads = AtomicInteger(); val httpOpens = AtomicInteger()
        val finished = CountDownLatch(1)
        val errors = java.util.concurrent.CopyOnWriteArrayList<String>()
        val client = ShopMessagesClient(keyProvider = {
            keyReads.incrementAndGet()
            val row = ledger.snapshot().requests.single()
            assertEquals(CostStatus.RESERVED, row.status)
            assertEquals(run.runId, row.runId)
            assertEquals(0, row.runCapVnd!!.compareTo(run.cap))
            if (keyUnavailable) throw IllegalStateException("fixture-only-no-key")
            "fixture-only-not-a-real-key"
        }, timer = ManualStreamTimer())
        client.openConnection = { httpOpens.incrementAndGet(); error("HTTP must stay closed") }
        val source = NguonShop(
            taoClient = { client }, ledger = ledger,
            hoSo = BrainProfile("chung", "Chung", "Chỉ fixture.", "STT"), gia = fixtureRate,
            maPhien = { "qa-session" }, layKhung = {
                frameReads.incrementAndGet()
                if (expireWhileCapturing) clock.wall += 1
                null
            }, chayNen = { it() }, chayChinh = { it() }, bao = {},
            layLuotThu = { run.takeIf { goPresent } },
        )
        val output = object : GiaoChuTraLoi {
            override fun onText(delta: String) { fail("Unexpected text") }
            override fun onEnd() { finished.countDown() }
            override fun onError(ma: String) { errors += ma; finished.countDown() }
        }
        try {
            source.batDauPhien(); source.hoi(1, "fixture question", output)
            assertTrue(finished.await(5, TimeUnit.SECONDS))
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals(0, httpOpens.get())
            if (!goPresent) {
                assertEquals(listOf("chua_co_luot_thu"), errors)
                assertEquals(0, frameReads.get()); assertEquals(0, keyReads.get())
                assertTrue(ledger.snapshot().requests.isEmpty())
            } else if (expireWhileCapturing) {
                assertEquals(listOf("budget_denied"), errors)
                assertEquals(1, frameReads.get()); assertEquals(0, keyReads.get())
                assertTrue(ledger.snapshot().requests.isEmpty())
            } else {
                assertEquals(listOf("key_unavailable"), errors)
                assertEquals(1, keyReads.get())
                val row = ledger.snapshot().requests.single()
                assertEquals(CostStatus.FINAL, row.status)
                assertEquals("0", Money.text(row.amount)); assertEquals(run.runId, row.runId)
                assertTrue(row.reserved.signum() > 0)
            }
        } finally { client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) }
    }

    @Test fun noGoStopsBeforeFrameReservationKeyAndHttp() = exercise(false, false, false)
    @Test fun expiryAfterFrameSnapshotStillStopsBeforeKeyAndHttp() = exercise(true, true, false)
    @Test fun keyProviderSeesCommittedRunReservationAndFailureSettlesZero() = exercise(false, true, true)
}
