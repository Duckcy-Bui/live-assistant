package vn.live.assistant.brain

import android.content.Context
import android.content.ContextWrapper
import android.database.DatabaseErrorHandler
import android.database.sqlite.SQLiteDatabase
import android.os.Process
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import java.io.File
import java.time.Instant
import java.util.UUID
import java.util.concurrent.Callable
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** Chỉ chuyển đường DB của fixture, không sửa adapter production hoặc tên DB thật. */
internal class LedgerFixtureContext(base: Context, val directory: File) : ContextWrapper(base) {
    override fun getApplicationContext(): Context = this
    override fun getDatabasePath(name: String): File {
        require(name == "brain-ledger-v1.db")
        return File(directory, name)
    }
    override fun openOrCreateDatabase(name: String, mode: Int, factory: SQLiteDatabase.CursorFactory?): SQLiteDatabase =
        openOrCreateDatabase(name, mode, factory, null)
    override fun openOrCreateDatabase(name: String, mode: Int, factory: SQLiteDatabase.CursorFactory?,
                                      handler: DatabaseErrorHandler?): SQLiteDatabase {
        check(directory.isDirectory)
        return SQLiteDatabase.openDatabase(getDatabasePath(name).path, factory,
            SQLiteDatabase.CREATE_IF_NECESSARY or SQLiteDatabase.ENABLE_WRITE_AHEAD_LOGGING, handler)
    }
}

internal class LedgerFixtureClock : BrainClock {
    var wall = Instant.parse("2026-10-24T16:50:00Z").toEpochMilli() // 23:50 +07
    var mono = 1_000_000L
    override fun wallMillis() = wall
    override fun monotonicMillis() = mono
    fun advance(ms: Long) { wall += ms; mono += ms }
}

class SqliteLedgerStoreInstrumentationTest {
    private lateinit var context: LedgerFixtureContext
    private lateinit var clock: LedgerFixtureClock
    private val stores = mutableListOf<SqliteLedgerStore>()
    private fun store() = SqliteLedgerStore(context).also { stores += it }
    @Before fun setup() {
        val base = LedgerTestEnvironment.instrumentation.targetContext
        val directory = File(base.cacheDir, "ledger-instrumentation/${UUID.randomUUID()}")
        check(directory.mkdirs())
        context = LedgerFixtureContext(base, directory)
        clock = LedgerFixtureClock()
        assertNotEquals(base.getDatabasePath("brain-ledger-v1.db").canonicalPath,
                        context.getDatabasePath("brain-ledger-v1.db").canonicalPath)
    }
    @After fun cleanup() {
        stores.asReversed().forEach { it.close() }
        // Chỉ thư mục UUID do chính test này tạo, không xoá DB app đang dùng.
        check(context.directory.deleteRecursively())
    }

    @Test fun concurrentAdmissionAcrossTwoHelpersCannotExceedDailyCap() {
        val first = BudgetLedger(store(), clock)
        val second = BudgetLedger(store(), clock)
        first.snapshot(); second.snapshot() // Schema xong trước cuộc đua admission.
        val ready = CountDownLatch(2); val go = CountDownLatch(1)
        val pool = Executors.newFixedThreadPool(2)
        try {
            val futures = listOf(first, second).mapIndexed { i, ledger -> pool.submit(Callable {
                ready.countDown(); check(go.await(10, TimeUnit.SECONDS))
                ledger.reserve("race-$i", "3000", "session:turn:utt")
            }) }
            check(ready.await(10, TimeUnit.SECONDS)); go.countDown()
            val answers = futures.map { it.get(15, TimeUnit.SECONDS) }
            assertEquals(1, answers.count { it == Admission.RESERVED })
            assertEquals(1, answers.count { it == Admission.BUDGET })
            val snapshot = first.snapshot()
            assertEquals("3000", Money.text(snapshot.dayVnd))
            assertEquals(1, snapshot.requests.size)
            assertEquals(snapshot, second.snapshot())
        } finally { go.countDown(); pool.shutdownNow(); check(pool.awaitTermination(15, TimeUnit.SECONDS)) }
    }

    @Test fun runBudgetIsAtomicAcrossHelpersAndDurableAcrossReopen() {
        val a=store(); val b=store(); val l1=BudgetLedger(a,clock); val l2=BudgetLedger(b,clock)
        l1.snapshot(); l2.snapshot()
        val run=RunBudget("fixture-run","300","L-60")
        val ready=CountDownLatch(2); val go=CountDownLatch(1); val pool=Executors.newFixedThreadPool(2)
        try {
            val futures=listOf(l1,l2).mapIndexed { i,l -> pool.submit(Callable {
                ready.countDown(); check(go.await(10,TimeUnit.SECONDS))
                l.reserve("run-$i","200","sid-$i:1:0",runBudget=run)
            }) }
            check(ready.await(10,TimeUnit.SECONDS)); go.countDown()
            val answers=futures.map { it.get(15,TimeUnit.SECONDS) }
            assertEquals(1,answers.count { it==Admission.RESERVED })
            assertEquals(1,answers.count { it==Admission.RUN_BUDGET })
        } finally { go.countDown(); pool.shutdownNow(); check(pool.awaitTermination(15,TimeUnit.SECONDS)) }
        val id=l1.snapshot().requests.single().id
        l1.markUnknown(id); a.close(); b.close()
        val reopened=BudgetLedger(store(),clock)
        val row=reopened.snapshot().requests.single()
        assertEquals("fixture-run",row.runId); assertEquals("300",Money.text(row.runCapVnd!!))
        assertEquals(CostStatus.UNKNOWN,row.status); assertEquals("200",Money.text(row.amount))
        assertEquals(Admission.RUN_BUDGET,reopened.reserve("overflow","100.01",runBudget=run))
        assertEquals(Admission.RUN_BUDGET,reopened.reserve("reprice","1",runBudget=run.copy(capVnd="400")))
        assertEquals(Admission.RESERVED,reopened.reserve("fits","100",runBudget=run))
        assertEquals("300",Money.text(reopened.snapshot().dayVnd))
    }

    @Test fun migrateV1PreservesMoneyAndDoesNotInventRunMetadata() {
        val path=context.getDatabasePath("brain-ledger-v1.db")
        SQLiteDatabase.openOrCreateDatabase(path,null).use { db ->
            db.execSQL("""CREATE TABLE requests (id TEXT PRIMARY KEY, day TEXT NOT NULL,
                reserved TEXT NOT NULL, amount TEXT NOT NULL, status TEXT NOT NULL, bucket TEXT,
                speculative INTEGER NOT NULL, wall_ms INTEGER NOT NULL, mono_ms INTEGER NOT NULL)""")
            db.execSQL("INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?)",
                arrayOf<Any>("v1","2026-10-24","40","40","unknown","sid:1:0",0,clock.wall,clock.mono))
            db.version=1
        }
        val original=store(); val ledger=BudgetLedger(original,clock)
        val old=ledger.snapshot().requests.single()
        assertEquals("40",Money.text(old.amount)); assertEquals(CostStatus.UNKNOWN,old.status)
        assertNull(old.runId); assertNull(old.runCapVnd)
        val run=RunBudget("new-run","300","L-60")
        assertEquals(Admission.RESERVED,ledger.reserve("new","300",runBudget=run))
        original.close()
        val reopened=BudgetLedger(store(),clock)
        assertEquals("340",Money.text(reopened.snapshot().dayVnd))
        assertEquals(old,reopened.snapshot().requests.first { it.id=="v1" })
        assertEquals(Admission.RUN_BUDGET,reopened.reserve("too-much","0.01",runBudget=run))
    }

    @Test fun transactionFailureRollsBackInsertedRow() {
        val sql = store()
        try {
            sql.transaction {
                insert(LedgerRequest("rollback", "2026-10-24", Money.parse("20"), Money.parse("20"),
                    CostStatus.RESERVED, null, false, clock.wall, clock.mono))
                throw IllegalStateException("fixture_rollback")
            }
            fail("Expected rollback")
        } catch (expected: IllegalStateException) { assertEquals("fixture_rollback", expected.message) }
        assertTrue(BudgetLedger(sql, clock).snapshot().requests.isEmpty())
    }

    @Test fun settlementIsIdempotentAndConflictingFinalCannotReplaceIt() {
        val ledger = BudgetLedger(store(), clock)
        assertEquals(Admission.RESERVED, ledger.reserve("settle", "40", "sid:1:utt"))
        ledger.settle("settle", "7.125", CostStatus.ESTIMATED)
        ledger.settle("settle", "7.125", CostStatus.ESTIMATED)
        ledger.settle("settle", "7.125", CostStatus.FINAL)
        ledger.settle("settle", "7.125", CostStatus.FINAL)
        try { ledger.settle("settle", "8", CostStatus.FINAL); fail("Conflicting final accepted") }
        catch (expected: IllegalArgumentException) { assertEquals("conflicting_settlement", expected.message) }
        ledger.markUnknown("settle")
        val row = ledger.snapshot().requests.single()
        assertEquals(CostStatus.FINAL, row.status)
        assertEquals("40", Money.text(row.reserved)); assertEquals("7.125", Money.text(row.amount))
        assertEquals("sid:1:utt", row.bucket)
        assertEquals("7.125", Money.text(ledger.snapshot().dayVnd))
    }

    @Test fun unknownRetainsFullReservationAndBlocksPaidAdmissionAfterReopen() {
        val original = store(); val ledger = BudgetLedger(original, clock)
        assertEquals(Admission.RESERVED, ledger.reserve("unknown", "5000"))
        ledger.markUnknown("unknown"); original.close()
        val reopened = BudgetLedger(store(), clock)
        val row = reopened.snapshot().requests.single()
        assertEquals(CostStatus.UNKNOWN, row.status)
        assertEquals("5000", Money.text(row.reserved)); assertEquals(row.reserved, row.amount)
        assertEquals(Admission.BUDGET, reopened.reserve("paid", "0.01"))
        assertEquals(Admission.RESERVED, reopened.reserve("free", "0"))
        assertEquals(Admission.DUPLICATE, reopened.reserve("unknown", "0"))
    }

    @Test fun reopenPreservesRowsAndHourCapAcrossMidnight() {
        val original = store(); val ledger = BudgetLedger(original, clock)
        assertEquals(Admission.RESERVED, ledger.reserve("yesterday", "5000"))
        ledger.settle("yesterday", "5000", CostStatus.FINAL)
        clock.advance(20 * 60_000L); original.close()
        val reopened = BudgetLedger(store(), clock)
        assertEquals("0", Money.text(reopened.snapshot().dayVnd))
        assertEquals("5000", Money.text(reopened.snapshot().hourVnd))
        assertEquals(Admission.RESERVED, reopened.reserve("today", "2000"))
        assertEquals(Admission.BUDGET, reopened.reserve("hour-overflow", "0.01"))
        assertEquals("7000", Money.text(reopened.snapshot().hourVnd))
    }
}

/** Hai invocation instrumentation khác PID; dữ liệu fixture giữ nguyên giữa seed và verify. */
internal object LedgerRestartProbe {
    fun run(base: Context, mode: String, token: String): String {
        require(Regex("[a-f0-9]{32}").matches(token)) { "invalid_fixture_token" }
        val directory = File(base.cacheDir, "ledger-instrumentation-restart/$token")
        val context = LedgerFixtureContext(base, directory)
        val pidFile = File(directory, "seed.pid")
        val clock = LedgerFixtureClock()
        if (mode == "seed") {
            check(!directory.exists() && directory.mkdirs()) { "fixture_already_exists" }
            SqliteLedgerStore(context).use { sql ->
                val ledger = BudgetLedger(sql, clock)
                check(ledger.reserve("reserved", "20", "sid:1:utt", "40") == Admission.RESERVED)
                check(ledger.reserve("unknown", "30") == Admission.RESERVED); ledger.markUnknown("unknown")
                check(ledger.reserve("final", "40") == Admission.RESERVED)
                ledger.settle("final", "7.125", CostStatus.FINAL)
            }
            pidFile.writeText(Process.myPid().toString())
            return "LEDGER_RESTART_SEEDED token=$token pid=${Process.myPid()}"
        }
        check(pidFile.isFile && context.getDatabasePath("brain-ledger-v1.db").isFile) { "missing_seed" }
        val beforePid = pidFile.readText().toInt()
        check(beforePid != Process.myPid()) { "process_not_restarted" }
        SqliteLedgerStore(context).use { sql ->
            val ledger = BudgetLedger(sql, clock); val snapshot = ledger.snapshot()
            check(snapshot.requests.size == 3)
            check(Money.text(snapshot.dayVnd) == "57.125" && snapshot.hourVnd == snapshot.dayVnd)
            val rows = snapshot.requests.associateBy { it.id }
            check(rows.getValue("reserved").status == CostStatus.RESERVED)
            check(rows.getValue("reserved").bucket == "sid:1:utt" && rows.getValue("reserved").speculative)
            check(Money.text(rows.getValue("reserved").amount) == "20")
            check(rows.getValue("unknown").status == CostStatus.UNKNOWN)
            check(Money.text(rows.getValue("unknown").reserved) == "30")
            check(Money.text(rows.getValue("unknown").amount) == "30")
            check(rows.getValue("final").status == CostStatus.FINAL)
            check(Money.text(rows.getValue("final").reserved) == "40")
            check(Money.text(rows.getValue("final").amount) == "7.125")
            check(ledger.reserve("reserved", "1") == Admission.DUPLICATE)
            check(ledger.snapshot() == snapshot)
        }
        return "LEDGER_RESTART_VERIFIED token=$token before_pid=$beforePid pid=${Process.myPid()}"
    }
}
