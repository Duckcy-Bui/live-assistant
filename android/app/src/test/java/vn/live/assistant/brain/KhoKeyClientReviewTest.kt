package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import vn.live.assistant.bimat.KhoKey
import vn.live.assistant.bimat.MaHoaKey
import java.io.File
import java.net.URL
import java.security.UnrecoverableKeyException
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import javax.crypto.AEADBadTagException

/** Review d5e5643: kho file thật + cipher giả + client thật, tuyệt đối không socket/key thật. */
class KhoKeyClientReviewTest {
    @get:Rule val tmp = TemporaryFolder()
    private val marker = "fixture_review_secret_123xyz"
    private class CipherFixture(val plaintext: String, val fault: Exception? = null) : MaHoaKey {
        var reads = 0
        override fun maHoa(ro: ByteArray, aad: ByteArray) = ByteArray(12) to byteArrayOf(1, 2, 3)
        override fun giaiMa(iv: ByteArray, ma: ByteArray, aad: ByteArray): ByteArray {
            reads++; fault?.let { throw it }; return plaintext.toByteArray(Charsets.US_ASCII)
        }
        override fun xoaKhoa() {}
    }
    private fun stored(crypto: CipherFixture): KhoKey = KhoKey(tmp.newFolder(), crypto).also {
        assertNull(it.luu(marker.toCharArray(), "lak-review"))
    }
    private fun probe(provider: () -> String, expected: String,
                      ledger: BudgetLedger = BudgetLedger(TestLedgerStore(), TestClock()),
                      allowOpen: Boolean = false): SettlementResult {
        val trace = TraceRows(); val notices = mutableListOf<String>(); val opens = AtomicInteger()
        val client = ShopMessagesClient(provider, timer = ManualStreamTimer(),
            endpoint = URL("http://127.0.0.1:17171/v1/messages"), trace = trace::add, notice = notices::add)
        client.openConnection = {
            opens.incrementAndGet()
            throw SecurityException(marker) // Không gọi transport kể cả ca có key.
        }
        try {
            val handle = client.start(call(), gate(ledger)) { fail("Unexpected text") }
            val result = handle.settlement.toCompletableFuture().get(5, TimeUnit.SECONDS)
            val delivery = handle.delivery.toCompletableFuture().get(5, TimeUnit.SECONDS)
            client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS)
            assertEquals(expected, delivery.reason); assertFalse(delivery.completed)
            assertEquals(expected, result.outcome); assertEquals(SendPhase.NOT_SENT, result.sendPhase)
            assertEquals(if (allowOpen) 1 else 0, opens.get())
            assertTrue(trace.all().none { it["type"] == "attempt_start" })
            assertEquals(1, trace.all().count { it["type"] == "attempt_end" })
            assertFalse((trace.all().toString()+notices+delivery+result+ledger.snapshot()).contains(marker))
            if (expected != "budget_denied") {
                assertTrue(result.reserved); assertEquals(CostStatus.FINAL, result.status)
                assertEquals("0", result.vnd)
                val row = ledger.snapshot().requests.single()
                assertEquals(CostStatus.FINAL, row.status); assertEquals("0", Money.text(row.amount))
                assertTrue(row.reserved.signum() > 0) // Giữ dấu vết giữ chỗ, không phải HTTP request.
            }
            return result
        } finally { client.shutdown().toCompletableFuture().get(5, TimeUnit.SECONDS) }
    }

    @Test fun missingFileMapsToKeyUnavailableZeroWithoutOpeningHttp() {
        val crypto = CipherFixture(marker); val kho = KhoKey(tmp.root, crypto)
        probe({ kho.doc() ?: throw IllegalStateException() }, "key_unavailable")
        assertEquals(0, crypto.reads)
    }

    @Test fun keystoreMissingLockedBadTagAndIoAreSanitizedAndZero() {
        val faults = listOf(UnrecoverableKeyException(marker), SecurityException(marker),
            AEADBadTagException(marker), java.io.IOException(marker), IllegalStateException(marker))
        for (fault in faults) {
            val crypto = CipherFixture(marker, fault); val kho = stored(crypto)
            probe({ kho.doc() ?: throw IllegalStateException() }, "key_unavailable")
            assertEquals(1, crypto.reads)
        }
    }

    @Test fun corruptFileIsUnavailableWithoutDecrypt() {
        val crypto = CipherFixture(marker); val folder = tmp.newFolder(); val kho = KhoKey(folder, crypto)
        File(folder, KhoKey.TEN_TEP).writeBytes(byteArrayOf(1, 2, 3))
        probe({ kho.doc() ?: throw IllegalStateException() }, "key_unavailable")
        assertEquals(0, crypto.reads)
    }

    @Test fun providerExceptionWithSensitiveMessageIsNotExposed() {
        probe({ throw SecurityException(marker) }, "key_unavailable")
    }

    @Test fun budgetDenialNeverCallsProviderOrDecrypt() {
        val crypto = CipherFixture(marker); val kho = stored(crypto)
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        assertEquals(Admission.RESERVED, ledger.reserve("existing", "5000"))
        val calls = AtomicInteger()
        val result = probe({ calls.incrementAndGet(); kho.doc()!! }, "budget_denied", ledger)
        assertEquals(0, calls.get()); assertEquals(0, crypto.reads)
        assertFalse(result.reserved); assertNull(result.status)
        assertEquals(listOf("existing"), ledger.snapshot().requests.map { it.id })
    }

    @Test fun providerSeesCommittedReservationBeforeReadingKey() {
        val crypto = CipherFixture(marker); val kho = stored(crypto)
        val ledger = BudgetLedger(TestLedgerStore(), TestClock())
        probe({
            val row = ledger.snapshot().requests.single()
            assertEquals(CostStatus.RESERVED, row.status); assertTrue(row.amount.signum() > 0)
            kho.doc() ?: throw IllegalStateException()
        }, "permission_denied", ledger, allowOpen = true)
        assertEquals(1, crypto.reads)
    }

    @Test fun invalidDecryptedValueStopsBeforeHttp() {
        val kho = stored(CipherFixture("invalid with whitespace"))
        probe({ kho.doc() ?: throw IllegalStateException() }, "invalid_key")
    }
}
