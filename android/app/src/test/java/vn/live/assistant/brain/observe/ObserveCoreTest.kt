package vn.live.assistant.brain.observe

import org.junit.Assert.*
import org.junit.Test
import java.math.BigDecimal

class ObserveCoreTest {
    private val empty=ObserveQuotaState()
    private val twenty=BigDecimal("20")
    private fun t(ms: Long) = ObserveTime(ms,ms)
    private fun begin(state: ObserveQuotaState=empty, id: String="g", ms: Long=0) = ObservePolicy.begin(state,id,t(ms),twenty,true,true)
    private fun off(result: ObserveTransition, before: ObserveQuotaState) {
        assertEquals(ObserveReason.DISABLED,result.reason); assertSame(before,result.state)
    }
    @Test fun allEntryPointsDefaultOffAndNeedBothAdmissionFlags() {
        off(ObservePolicy.begin(empty,"g",t(0),twenty),empty)
        assertEquals(ObserveReason.DISABLED,ObservePolicy.admission(empty,t(0),twenty,true,false))
        assertEquals(ObserveReason.DISABLED,ObservePolicy.admission(empty,t(0),twenty,false,true))
        val state=begin().state
        off(ObservePolicy.requestFrame(state,"g",t(1)),state)
        off(ObservePolicy.startRequest(state,"g",t(1),twenty),state)
        off(ObservePolicy.startSpeech(state,"g",t(1)),state)
        assertTrue(ObservePolicy.finish(state,"g",t(2)).accepted) // Hủy khi tắt luôn được.
    }
    @Test fun holdIsExactDecimalCheckOnly() {
        for (v in listOf("0","19.999999999999","20","20.000"))
            assertEquals(ObserveReason.ALLOWED,ObservePolicy.holdReason(BigDecimal(v)))
        assertEquals(ObserveReason.HOLD_INVALID,ObservePolicy.holdReason(BigDecimal("-0.000001")))
        assertEquals(ObserveReason.HOLD_TOO_LARGE,ObservePolicy.holdReason(BigDecimal("20.000000000001")))
        assertEquals(ObserveReason.HOLD_TOO_LARGE,ObservePolicy.admission(empty,t(0),BigDecimal("21"),true,true))
    }
    @Test fun oneActiveViewCooldownAndNoQuotaRefundOnCancel() {
        var state=begin().state
        assertEquals(ObserveReason.ACTIVE,begin(state,"other",1).reason)
        state=ObservePolicy.finish(state,"g",t(1)).state
        assertEquals(1,ObservePolicy.snapshot(state,t(1)).views)
        assertEquals(ObserveReason.VIEW_COOLDOWN,begin(state,"other",59999).reason)
        assertTrue(begin(state,"other",60000).accepted)
        assertEquals(ObserveReason.DUPLICATE_ID,begin(state,"g",60000).reason)
        assertEquals(ObserveReason.GROUP_INACTIVE,ObservePolicy.requestFrame(state,"g",t(2),true).reason)
    }
    @Test fun rollingTwelveViewsBlocksUntilExactOldestExpiry() {
        var state=empty
        for (i in 0 until 12) {
            val b=begin(state,"g$i",i*60000L); assertTrue(b.accepted)
            state=ObservePolicy.finish(b.state,"g$i",t(i*60000L+1)).state
        }
        assertEquals(ObserveReason.RATE_LIMIT,begin(state,"last",720000).reason)
        assertEquals(ObserveReason.RATE_LIMIT,begin(state,"last",3599999).reason)
        assertTrue(begin(state,"last",3600000).accepted)
    }
    @Test fun framesCountEvenFailedCaptureTwoPerGroupTwentyFourPerHour() {
        var state=empty
        for (i in 0 until 12) {
            val ms=i*60000L
            state=begin(state,"g$i",ms).state
            repeat(2) { val f=ObservePolicy.requestFrame(state,"g$i",t(ms+1),true); assertTrue(f.accepted); state=f.state }
            assertEquals(ObserveReason.FRAME_LIMIT,ObservePolicy.requestFrame(state,"g$i",t(ms+2),true).reason)
            state=ObservePolicy.finish(state,"g$i",t(ms+3)).state
        }
        assertEquals(24,ObservePolicy.snapshot(state,t(720000)).frames)
        assertEquals(ObserveReason.RATE_LIMIT,begin(state,"last",720000).reason)
        // Chính xác frame đầu hết hạn, không hoàn frame khi group đóng.
        assertEquals(22,ObservePolicy.snapshot(state,t(3600001)).frames)
    }
    @Test fun speechZeroCostStillCountsSixAndCooldownStartsAtEnd() {
        var state=empty
        for(i in 0 until 6) {
            val ms=i*181000L
            state=begin(state,"g$i",ms).state
            val speech=ObservePolicy.startSpeech(state,"g$i",t(ms+100),true); assertTrue(speech.accepted); state=speech.state
            assertEquals(ObserveReason.SPEECH_ALREADY_STARTED,ObservePolicy.startSpeech(state,"g$i",t(ms+101),true).reason)
            state=ObservePolicy.finish(state,"g$i",t(ms+1000)).state
            assertEquals(if(i==5) ObserveReason.RATE_LIMIT else ObserveReason.SPEECH_COOLDOWN,begin(state,"next",ms+180999).reason)
            // Sau lượt thứ sáu, rate gate ưu tiên trước cooldown.
            if(i==5) break
        }
        assertEquals(6,ObservePolicy.snapshot(state,t(1200000)).speeches)
        assertEquals(ObserveReason.RATE_LIMIT,begin(state,"next",1200000).reason)
        assertEquals(6,ObservePolicy.snapshot(state,t(3600099)).speeches)
        assertEquals(5,ObservePolicy.snapshot(state,t(3600100)).speeches)
    }
    @Test fun onlyOneRequestAndFinishingDoesNotEraseEvidence() {
        var state=begin().state
        assertEquals(ObserveReason.HOLD_TOO_LARGE,ObservePolicy.startRequest(state,"g",t(1),BigDecimal("20.01"),true).reason)
        state=ObservePolicy.startRequest(state,"g",t(1),twenty,true).state
        assertEquals(ObserveReason.REQUEST_ALREADY_STARTED,ObservePolicy.startRequest(state,"g",t(2),twenty,true).reason)
        state=ObservePolicy.finish(state,"g",t(3)).state
        assertEquals(t(1),state.groups.single().requestAt)
        assertEquals(t(3),ObservePolicy.finish(state,"g",t(4)).state.groups.single().ended)
        assertEquals(ObserveReason.GROUP_INACTIVE,ObservePolicy.startSpeech(state,"g",t(4),true).reason)
    }
    @Test fun requestStampExtendsViewButNotActiveHoldWindow() {
        val state=ObserveQuotaState(listOf(ObserveGroup("g",t(0),requestAt=t(1000))))
        val snap=ObservePolicy.snapshot(state,t(3600000))
        assertEquals(1,snap.views); assertFalse(snap.active)
        assertEquals(0,ObservePolicy.snapshot(state,t(3601000)).views)
    }
    @Test fun rollbackOrMonotonicResetDoesNotFreeQuotaEarly() {
        val state=ObserveQuotaState(listOf(ObserveGroup("g",t(10000),ended=t(10001))))
        assertEquals(1,ObservePolicy.snapshot(state,ObserveTime(0,4000000)).views)
        assertEquals(1,ObservePolicy.snapshot(state,ObserveTime(4000000,0)).views)
        assertEquals(0,ObservePolicy.snapshot(state,t(3610000)).views)
        // Reconstruction of immutable quota state keeps the same decision.
        val restored=ObserveQuotaState(state.groups,state.frames)
        assertEquals(ObservePolicy.snapshot(state,t(10002)),ObservePolicy.snapshot(restored,t(10002)))
    }
    @Test fun stateCopiesInputAndRejectsOrphansAndDuplicateIds() {
        val groups=mutableListOf(ObserveGroup("g",t(0)))
        val state=ObserveQuotaState(groups); groups.clear(); assertEquals(1,state.groups.size)
        try { (state.groups as MutableList).clear(); fail() } catch (_:UnsupportedOperationException) { }
        for (action in listOf<()->Unit>(
            { ObserveQuotaState(listOf(ObserveGroup("g",t(0)),ObserveGroup("g",t(1)))) },
            { ObserveQuotaState(frames=listOf(ObserveFrame("missing",t(0)))) },
            { ObserveTime(-1,0) })) {
            try { action(); fail() } catch (_:IllegalArgumentException) { }
        }
    }
    @Test fun constantsMatchPinnedPc() {
        val p=ObserveVectors.root().getAsJsonObject("policy")
        assertEquals(ObservePolicy.WINDOW_MS,p["windowMs"].asLong)
        assertEquals(ObservePolicy.VIEW_COOLDOWN_MS,p["viewCooldownMs"].asLong)
        assertEquals(ObservePolicy.SPEECH_COOLDOWN_MS,p["speechCooldownMs"].asLong)
        assertEquals(ObservePolicy.MAX_VIEWS,p["maxViews"].asInt)
        assertEquals(ObservePolicy.MAX_SPEECHES,p["maxSpeeches"].asInt)
        assertEquals(ObservePolicy.MAX_FRAMES,p["maxFrames"].asInt)
        assertEquals(ObservePolicy.MAX_GROUP_FRAMES,p["maxGroupFrames"].asInt)
        assertEquals(0,ObservePolicy.MAX_HOLD_VND.compareTo(p["maxHoldVnd"].asBigDecimal))
    }
    @Test fun pythonHmacVectorsPreserveBytesAndDomain() {
        val tags=ObserveVectors.root().getAsJsonArray("fingerprints").map { r ->
            val v=r.asJsonObject
            val tag=ObserveFingerprint(ObserveVectors.bytes(v["keyHex"].asString)).tag(ObserveSeenKind.valueOf(v["kind"].asString),
                v["profile"].asString,v["scope"].asString,ObserveVectors.bytes(v["contentHex"].asString))
            assertEquals(v["tag"].asString,tag); tag
        }
        assertEquals(tags.size,tags.distinct().size)
    }
    @Test fun hmacCopiesKeyAndSeparationByKey() {
        val key=ByteArray(32) { it.toByte() }; val fp=ObserveFingerprint(key)
        val before=fp.tag(ObserveSeenKind.IMAGE,"chung","app",byteArrayOf(1))
        key.fill(0)
        assertEquals(before,fp.tag(ObserveSeenKind.IMAGE,"chung","app",byteArrayOf(1)))
        assertNotEquals(before,ObserveFingerprint(key).tag(ObserveSeenKind.IMAGE,"chung","app",byteArrayOf(1)))
        try { ObserveFingerprint(ByteArray(31)); fail() } catch (_:IllegalArgumentException) { }
    }
    @Test fun dedupTtlNeverResetsQuotaAndContainsNoRawLabel() {
        val state=begin().state; val tag="a".repeat(64)
        val dedup=ObserveDedup().mark(tag,t(0))
        assertTrue(dedup.seen(tag,t(3599999)))
        assertFalse(dedup.seen(tag,t(3600000)))
        assertTrue(dedup.prune(t(3600000)).entries.isEmpty())
        assertEquals(1,state.groups.size); assertNull(state.groups.single().ended)
        assertTrue(dedup.seen(tag,ObserveTime(0,4000000))) // Clock lùi: bảo thủ như PC.
        assertEquals(setOf("tag", "at"),ObserveSeen::class.java.declaredFields.filterNot {
            it.isSynthetic || java.lang.reflect.Modifier.isStatic(it.modifiers) }.map { it.name }.toSet())
    }
}
