package vn.live.assistant.brain.observe

import org.junit.Assert.*
import org.junit.Test

class ObserveSourceGateTest {
    private val base=SourceVectors.cases().first().getAsJsonObject("input")
    private val selection=SourceVectors.selected(base["selected"])!!
    private val frame=SourceVectors.frame(base["frame"])!!
    private val proof=SourceVectors.proof(base["proof"])!!
    private val rules=SourceVectors.rules(base["rules"])
    @Test fun defaultOffEvenWithCompleteProof() {
        assertEquals(SourceGateReason.DISABLED,ObserveSourceGate.evaluate(selection,frame,proof,11000))
    }
    @Test fun revokeOrSwitchAfterInitialApprovalBlocksNewBoundary() {
        assertEquals(SourceGateReason.ALLOWED_FIXTURE,ObserveSourceGate.evaluate(selection,frame,proof,11000,rules))
        var bodies=0
        val changed=selection.copy(epoch=selection.epoch+1)
        if(ObserveSourceGate.evaluate(changed,frame,proof,11000,rules)==SourceGateReason.ALLOWED_FIXTURE) bodies++
        if(ObserveSourceGate.evaluate(selection,frame,proof,12001,rules)==SourceGateReason.ALLOWED_FIXTURE) bodies++
        if(ObserveSourceGate.evaluate(selection,frame,null,11000,rules)==SourceGateReason.ALLOWED_FIXTURE) bodies++
        assertEquals(0,bodies) // Phải kiểm lại; không tái dùng kết quả ALLOWED cũ.
    }
    @Test fun nullAndFutureFrameFailClosedWithoutThrowing() {
        assertEquals(SourceGateReason.INVALID_SELECTION,ObserveSourceGate.evaluate(null,frame,proof,11000,rules))
        assertEquals(SourceGateReason.FRAME_MISMATCH,ObserveSourceGate.evaluate(selection,frame.copy(seq=-1),proof,11000,rules))
        assertEquals(SourceGateReason.STALE_FRAME,ObserveSourceGate.evaluate(selection,frame,proof,-1,rules))
        assertEquals(SourceGateReason.STALE_FRAME,ObserveSourceGate.evaluate(selection,frame,proof,Long.MAX_VALUE,rules))
    }
    @Test fun policyAndProofCopyInputCollections() {
        val allowed=mutableSetOf(selection.packageName); val deny=mutableSetOf<String>(); val pins=mutableSetOf(frame.sha256)
        val pinned=ObserveSourceRules(true,true,selection,allowed,deny,pins)
        allowed.clear();deny.add(selection.packageName);pins.clear()
        assertEquals(SourceGateReason.ALLOWED_FIXTURE,ObserveSourceGate.evaluate(selection,frame,proof,11000,pinned))
        val windows=mutableListOf(SourceWindow(selection.windowId,selection.packageName))
        val checks=SourceHazard.values().associateWith { SourceCheck.CLEAR }.toMutableMap()
        val snapshot=ObserveSourceProof(SourceProofOrigin.FIXTURE_HARNESS,selection,frame,SourceScope.SINGLE_APP,10001,true,windows,SourcePackageClass.GENERAL,checks)
        windows.clear();checks[SourceHazard.FLAG_SECURE]=SourceCheck.BLOCKED
        assertEquals(SourceGateReason.ALLOWED_FIXTURE,ObserveSourceGate.evaluate(selection,frame,snapshot,11000,pinned))
        try { (snapshot.checks as MutableMap).clear(); fail() } catch (_:UnsupportedOperationException) { }
    }
    @Test fun outputIsOnlyClosedReasonNotPrivateMetadata() {
        val decision=ObserveSourceGate.evaluate(selection,frame,proof,11000,rules)
        assertEquals("ALLOWED_FIXTURE",decision.toString())
        assertFalse(decision.toString().contains(selection.packageName))
        assertFalse(decision.toString().contains(frame.sha256))
    }
}
