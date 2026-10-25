package vn.live.assistant.brain.observe

import org.junit.Assert.*
import org.junit.Test
import java.math.BigDecimal

/** Probe reviewer độc lập; chỉ dữ liệu tổng hợp, không gọi clock/mạng/ledger. */
class ObserveReviewerProbe {
    private fun t(n: Long) = ObserveTime(n,n)
    private val empty = ObserveQuotaState()
    @Test fun flagsAndRejectedTransitionsNeverMutateQuota() {
        for (master in listOf(false,true)) for (session in listOf(false,true)) {
            val result=ObservePolicy.begin(empty,"g",t(0),BigDecimal("20.0000"),master,session)
            assertEquals(master && session,result.accepted)
            if (!result.accepted) assertSame(empty,result.state)
        }
        for (value in listOf("-0.000000001","20.000000001","999999999999999999999999999")) {
            val result=ObservePolicy.begin(empty,"g",t(0),BigDecimal(value),true,true)
            assertFalse(result.accepted);assertSame(empty,result.state)
        }
        assertTrue(ObservePolicy.begin(empty,"g",t(0),BigDecimal.ZERO,true,true).accepted)
    }
    @Test fun overloadWaitsForEnoughSlotsAndIgnoresInputOrder() {
        val groups=(0 until 15).map { ObserveGroup("g$it",t(it*1000L),ended=t(it*1000L)) }
        val state=ObserveQuotaState(groups)
        // 15 rows / cap12: phải chờ row thứ tư hết hạn (t=3000), không chỉ row đầu.
        val before=ObservePolicy.snapshot(state,t(10000))
        assertEquals(15,before.views);assertEquals(3593000L,before.rateWaitMs)
        assertEquals(before,ObservePolicy.snapshot(ObserveQuotaState(groups.reversed()),t(10000)))
        assertEquals(ObserveReason.RATE_LIMIT,ObservePolicy.admission(state,t(3602999),BigDecimal.ONE,true,true))
        assertEquals(ObserveReason.ALLOWED,ObservePolicy.admission(state,t(3603000),BigDecimal.ONE,true,true))
        val speeches=(0 until 8).map { ObserveGroup("s$it",t(it*1000L),speechAt=t(it*1000L),ended=t(it*1000L)) }
        assertEquals(3592000L,ObservePolicy.snapshot(ObserveQuotaState(speeches),t(10000)).rateWaitMs)
        val old=ObserveGroup("old",t(0),ended=t(0))
        val frames=(0 until 26).map { ObserveFrame("old",t(10000L+it*1000L)) }
        assertEquals(3592000L,ObservePolicy.snapshot(ObserveQuotaState(listOf(old),frames),t(20000)).rateWaitMs)
    }
    @Test fun requestExtendsQuotaButCannotResurrectExpiredGroup() {
        var state=ObservePolicy.begin(empty,"g",t(0),BigDecimal.ONE,true,true).state
        state=ObservePolicy.startRequest(state,"g",t(1000),BigDecimal.ONE,true).state
        state=ObservePolicy.finish(state,"g",t(1100)).state
        val later=ObservePolicy.finish(state,"g",t(100000)).state
        assertSame(state,later)
        assertEquals(1,ObservePolicy.snapshot(state,t(3600000)).views)
        assertEquals(0,ObservePolicy.snapshot(state,t(3601000)).views)
        assertEquals(ObserveReason.GROUP_INACTIVE,ObservePolicy.startRequest(state,"g",t(3601000),BigDecimal.ONE,true).reason)
        assertEquals(ObserveReason.GROUP_INACTIVE,ObservePolicy.startSpeech(state,"g",t(1200),true).reason)
        assertEquals(ObserveReason.GROUP_INACTIVE,ObservePolicy.requestFrame(state,"g",t(1200),true).reason)
    }
    @Test fun speechCountsWhenCancelledAndCooldownUsesEnd() {
        var state=ObservePolicy.begin(empty,"g",t(0),BigDecimal.ZERO,true,true).state
        state=ObservePolicy.startSpeech(state,"g",t(1000),true).state
        state=ObservePolicy.finish(state,"g",t(50000)).state
        assertEquals(1,ObservePolicy.snapshot(state,t(229999)).speeches)
        assertEquals(ObserveReason.SPEECH_COOLDOWN,ObservePolicy.admission(state,t(229999),BigDecimal.ZERO,true,true))
        assertEquals(ObserveReason.ALLOWED,ObservePolicy.admission(state,t(230000),BigDecimal.ZERO,true,true))
        assertEquals(1,ObservePolicy.snapshot(state,ObserveTime(0,4000000)).speeches)
        assertEquals(1,ObservePolicy.snapshot(state,ObserveTime(4000000,0)).speeches)
    }
    @Test fun hmacFramingSeparatesUtf8NulTypeAndKey() {
        val key=ByteArray(32) { (it+1).toByte() };val fp=ObserveFingerprint(key)
        val inputs=listOf(Triple("a","bc",byteArrayOf(100)),Triple("ab","c",byteArrayOf(100)),
            Triple("ấ","b\u0000c",byteArrayOf(100)),Triple("ấ","b",byteArrayOf(99,0,100)))
        val tags=inputs.map { fp.tag(ObserveSeenKind.LABEL,it.first,it.second,it.third) }
        assertEquals(tags.size,tags.distinct().size)
        val before=fp.tag(ObserveSeenKind.LABEL,"ấ","scope",byteArrayOf(1))
        assertNotEquals(before,fp.tag(ObserveSeenKind.IMAGE,"ấ","scope",byteArrayOf(1)))
        key.fill(0)
        assertEquals(before,fp.tag(ObserveSeenKind.LABEL,"ấ","scope",byteArrayOf(1)))
        assertNotEquals(before,ObserveFingerprint(key).tag(ObserveSeenKind.LABEL,"ấ","scope",byteArrayOf(1)))
    }
    @Test fun dedupExpiryIsSeparateImmutableStoreAndNeverChangesQuota() {
        val tag="1".repeat(64);val input=mutableListOf(ObserveSeen(tag,t(1)))
        val seen=ObserveDedup(input);input.clear();assertEquals(1,seen.entries.size)
        val quota=ObserveQuotaState(listOf(ObserveGroup("q",t(1),requestAt=t(1000),ended=t(1001))),listOf(ObserveFrame("q",t(2))))
        val before=ObservePolicy.snapshot(quota,t(3600001))
        assertFalse(seen.seen(tag,t(3600001)))
        val pruned=seen.prune(t(3600001));assertTrue(pruned.entries.isEmpty())
        assertFalse(pruned.seen(tag,t(0))) // Đã dọn thì clock lùi không làm dấu sống lại.
        assertEquals(before,ObservePolicy.snapshot(quota,t(3600001)))
        assertEquals(1,seen.entries.size);assertEquals(1,before.views)
        assertTrue(seen.seen(tag,ObserveTime(0,4000000))) // Chưa hết hạn được chứng minh: giữ bảo thủ.
    }
}
