package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test
import java.net.URL
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.Callable
import java.util.concurrent.atomic.AtomicInteger

class RunBudgetTest {
    private fun run(cap: String = "300", id: String = "a3") = RunBudget(id, cap, "L-60")
    @Test fun schemaRejectsMissingExtraDuplicateTypesAndInvalidMoney() {
        val good = """{"version":1,"run_id":"a3-1","cap_vnd":"300","go_ref":"L-60"}"""
        assertEquals(run(id = "a3-1"), RunBudget.fromGoJson(good))
        assertNotNull(RunBudget.fromGoJson(good.replace("300", "1000")))
        assertNotNull(RunBudget.fromGoJson(good.replace("300", "5000")))
        for (bad in listOf(good.replace("\"version\":1,", ""), good.replace(":1,", ":true,"),
            good.replace(":1,", ":1.0,"), good.replace("\"300\"", "300"),
            good.replace("300", "0"), good.replace("300", "5000.01"), good.replace("300", "NaN"), good.replace("300", "1e-2147483647"),
            good.replace("300", "-1"), good.replace("a3-1", "with space"),
            good.dropLast(1)+",\"unknown\":0}", good.dropLast(1)+",\"version\":1}",
            good.dropLast(1)+",\"het_han\":null}", good.dropLast(1)+",\"het_han\":\"2026-10-24\"}"))
            assertNull(bad, RunBudget.fromGoJson(bad))
        val expires = RunBudget.fromGoJson(good.dropLast(1)+",\"het_han\":\"2026-10-24T18:00:00+07:00\"}")!!
        assertTrue(expires.validAt(expires.expiresAtMillis!!-1)); assertFalse(expires.validAt(expires.expiresAtMillis))
        assertNull(RunBudget.fromGoJson(" ".repeat(4097)+good))
    }
    @Test fun concurrentAdmissionUsesOneTransactionForRunAndDailyHourCaps() {
        val store = TestLedgerStore(); val clock = TestClock()
        val ready = CountDownLatch(2); val go = CountDownLatch(1); val pool = Executors.newFixedThreadPool(2)
        try {
            val futures = (1..2).map { i -> pool.submit(Callable {
                ready.countDown(); check(go.await(5,TimeUnit.SECONDS))
                BudgetLedger(store,clock).reserve("r$i", "200", runBudget=run())
            }) }
            assertTrue(ready.await(5,TimeUnit.SECONDS)); go.countDown()
            val results = futures.map { it.get(5,TimeUnit.SECONDS) }
            assertEquals(1,results.count { it==Admission.RESERVED }); assertEquals(1,results.count { it==Admission.RUN_BUDGET })
            assertEquals("200", Money.text(BudgetLedger(store,clock).snapshot().dayVnd))
        } finally { go.countDown(); pool.shutdownNow(); assertTrue(pool.awaitTermination(5,TimeUnit.SECONDS)) }
    }
    @Test fun unknownAndReservationSurviveReopenAndNewSessionDoesNotResetRun() {
        val store=TestLedgerStore(); val clock=TestClock(); val ledger=BudgetLedger(store,clock)
        assertEquals(Admission.RESERVED,ledger.reserve("one","200","sid1:1:0",runBudget=run()))
        ledger.markUnknown("one")
        val reopened=BudgetLedger(store.reopen(),clock)
        assertEquals(Admission.RUN_BUDGET,reopened.reserve("two","100.0000001","sid2:1:0",runBudget=run()))
        assertEquals(Admission.RESERVED,reopened.reserve("two","100","sid2:1:0",runBudget=run()))
        assertEquals(Admission.RUN_BUDGET,reopened.reserve("three","0.01",runBudget=run()))
        assertEquals("300",Money.text(reopened.snapshot().dayVnd))
        assertEquals(CostStatus.UNKNOWN,reopened.snapshot().requests.first { it.id=="one" }.status)
        assertTrue(reopened.snapshot().requests.all { it.runId=="a3" && it.runCapVnd?.compareTo(Money.parse("300"))==0 })
    }
    @Test fun actualSettlementFreesOnlyUnusedReserveAndCannotRepriceExistingRun() {
        val l=BudgetLedger(TestLedgerStore(),TestClock())
        assertEquals(Admission.RESERVED,l.reserve("one","250",runBudget=run()))
        l.settle("one","30",CostStatus.FINAL); l.settle("one","30",CostStatus.FINAL)
        assertEquals(Admission.RUN_BUDGET,l.reserve("bad","1",runBudget=run("301")))
        assertEquals(Admission.RUN_BUDGET,l.reserve("bad2","1",runBudget=run("299")))
        assertEquals(Admission.RESERVED,l.reserve("two","270",runBudget=run("300.0")))
        assertEquals(Admission.DUPLICATE,l.reserve("two","1",runBudget=run()))
        assertEquals("300",Money.text(l.snapshot().dayVnd))
        assertEquals(Admission.RESERVED,l.reserve("other","1",runBudget=run(id="a4")))
    }
    @Test fun dailyAndHourStillBindAcrossDifferentRunsAndMidnightDoesNotResetRun() {
        val clock=TestClock(); val l=BudgetLedger(TestLedgerStore(),clock)
        assertEquals(Admission.RESERVED,l.reserve("old","4900"))
        assertEquals(Admission.BUDGET,l.reserve("r","101",runBudget=run()))
        assertEquals(Admission.RESERVED,l.reserve("r","100",runBudget=run()))
        clock.wall+=120_000; clock.mono+=120_000
        assertEquals(Admission.RUN_BUDGET,l.reserve("r2","201",runBudget=run()))
        assertEquals(Admission.BUDGET,l.reserve("hour","2001",runBudget=run("5000", "second")))
        assertEquals(Admission.RESERVED,l.reserve("r2","200",runBudget=run()))
    }
    @Test fun expiredRunRejectsInTransactionWithoutRow() {
        val clock=TestClock(); val l=BudgetLedger(TestLedgerStore(),clock)
        val exp=RunBudget("expired","300","lead",clock.wall)
        assertEquals(Admission.RUN_BUDGET,l.reserve("r","1",runBudget=exp))
        assertTrue(l.snapshot().requests.isEmpty())
    }
    @Test fun clientMissingRunAndCapDenialNeverReadKeyOrOpenHttp() {
        for (mode in listOf("missing","full","expired")) {
            val reads=AtomicInteger(); val opens=AtomicInteger(); val clock=TestClock()
            val l=BudgetLedger(TestLedgerStore(),clock)
            val r=when(mode) { "missing"->null; "expired"->RunBudget("a3","300","L-60",clock.wall); else->run() }
            if(mode=="full") { l.reserve("old","300",runBudget=r); l.markUnknown("old") }
            val client=ShopMessagesClient({ reads.incrementAndGet(); "fixture_only" }, timer=ManualStreamTimer(),
                endpoint=URL("http://127.0.0.1:17171/v1/messages"))
            client.openConnection={ opens.incrementAndGet(); error("must_not_open") }
            try {
                val h=client.start(call(),TurnBudgetGate(l,"sid:1:0",false,runBudget=r)) { fail("Unexpected text") }
                val s=h.settlement.toCompletableFuture().get(5,TimeUnit.SECONDS)
                assertEquals("budget_denied",s.outcome); assertEquals(BudgetReason.GO,s.budgetReason)
                assertEquals(BudgetReason.GO,h.delivery.toCompletableFuture().get(5,TimeUnit.SECONDS).budgetReason)
                assertEquals(SendPhase.NOT_SENT,s.sendPhase); assertFalse(s.reserved); assertNull(s.status)
                assertEquals(0,reads.get()); assertEquals(0,opens.get())
                assertEquals(if(mode=="full") 1 else 0,l.snapshot().requests.size)
            } finally { client.shutdown().toCompletableFuture().get(5,TimeUnit.SECONDS) }
        }
    }
}
