package vn.live.assistant.brain.observe

import org.junit.Assert.*
import org.junit.Test

/** Reviewer tự dựng metadata giả, không lấy expected từ generator/vector của candidate.
 * Không capture/POST/ledger/key và không xác minh Android thực. */
class FrontendO1Probe {
    private val s = SelectedObserveSource("review-session", "review-projection", 9, "org.fixture.reader", 33)
    private val f = ObserveFrameIdentity(11, 9, "d".repeat(64), 50_000)
    private val clear = SourceHazard.values().associateWith { SourceCheck.CLEAR }
    private fun rules(selected: SelectedObserveSource = s, allowed: Set<String> = setOf(s.packageName),
        denied: Set<String> = emptySet(), pins: Set<String> = setOf(f.sha256)) =
        ObserveSourceRules(true, true, selected, allowed, denied, pins)
    private fun proof(selected: SelectedObserveSource = s, frame: ObserveFrameIdentity = f,
        origin: SourceProofOrigin = SourceProofOrigin.FIXTURE_HARNESS,
        scope: SourceScope = SourceScope.SINGLE_APP, inspected: Long? = frame.capturedMonoMs + 1,
        complete: Boolean = true, windows: List<SourceWindow>? = listOf(SourceWindow(s.windowId, s.packageName)),
        kind: SourcePackageClass = SourcePackageClass.GENERAL, checks: Map<SourceHazard, SourceCheck> = clear) =
        ObserveSourceProof(origin, selected, frame, scope, inspected, complete, windows, kind, checks)
    private fun decision(p: ObserveSourceProof? = proof(), frame: ObserveFrameIdentity = f,
        now: Long = 51_000, policy: ObserveSourceRules = rules()) = ObserveSourceGate.evaluate(s, frame, p, now, policy)
    private fun immutable(block: () -> Unit) {
        try { block(); fail("collection was writable") } catch (_: UnsupportedOperationException) { }
    }

    @Test fun sixteenIndependentHazardsAllMissingUnknownBlockedDeny() {
        val names = setOf("PASSWORD_INPUT", "KEYBOARD", "FLAG_SECURE", "OVERLAY", "NOTIFICATION", "DEVICE_LOCKED",
            "SOURCE_HIDDEN", "PROJECTION_REVOKED", "INVALID_CAPTURE", "LOGIN", "OTP", "PAYMENT",
            "BANKING", "PRIVATE_NOTE", "API_KEY", "USER_PRIVATE")
        assertEquals(names, SourceHazard.values().map { it.name }.toSet())
        assertEquals(SourceGateReason.ALLOWED_FIXTURE, decision())
        for (h in SourceHazard.values()) {
            assertEquals(h.name, SourceGateReason.SAFETY_UNKNOWN, decision(proof(checks = clear - h)))
            assertEquals(h.name, SourceGateReason.SAFETY_UNKNOWN, decision(proof(checks = clear + (h to SourceCheck.UNKNOWN))))
            assertEquals(h.name, SourceGateReason.SENSITIVE_SCREEN, decision(proof(checks = clear + (h to SourceCheck.BLOCKED))))
        }
    }
    @Test fun exactFreshnessAtZeroTwoSecondsAndLongMaxNoOverflow() {
        assertEquals(SourceGateReason.ALLOWED_FIXTURE, decision(proof(inspected = 50_000), now = 50_000))
        assertEquals(SourceGateReason.ALLOWED_FIXTURE, decision(now = 52_000))
        assertEquals(SourceGateReason.STALE_FRAME, decision(now = 52_001))
        assertEquals(SourceGateReason.STALE_FRAME, decision(now = 49_999))
        assertEquals(SourceGateReason.STALE_FRAME, decision(now = -1))
        val upper = f.copy(capturedMonoMs = Long.MAX_VALUE - 2_000)
        assertEquals(SourceGateReason.ALLOWED_FIXTURE,
            decision(proof(frame = upper), upper, Long.MAX_VALUE))
        val old = upper.copy(capturedMonoMs = upper.capturedMonoMs - 1)
        assertEquals(SourceGateReason.STALE_FRAME, decision(proof(frame = old), old, Long.MAX_VALUE))
        val negative = f.copy(capturedMonoMs = -1)
        assertEquals(SourceGateReason.STALE_FRAME, decision(proof(frame = negative), negative))
        for (t in listOf<Long?>(null, -1, 49_999, 51_001, Long.MAX_VALUE))
            assertEquals(SourceGateReason.STALE_EVIDENCE, decision(proof(inspected = t)))
    }
    @Test fun oneWindowEvenSamePackageAndScopeMustBeExplicit() {
        assertEquals(SourceGateReason.FULL_DISPLAY, decision(proof(scope = SourceScope.FULL_DISPLAY)))
        assertEquals(SourceGateReason.SOURCE_UNKNOWN, decision(proof(scope = SourceScope.UNKNOWN)))
        assertEquals(SourceGateReason.WINDOW_UNKNOWN, decision(proof(complete = false)))
        assertEquals(SourceGateReason.WINDOW_UNKNOWN, decision(proof(windows = null)))
        assertEquals(SourceGateReason.WINDOW_MISMATCH, decision(proof(windows = emptyList())))
        assertEquals(SourceGateReason.WINDOW_MISMATCH, decision(proof(windows = listOf(
            SourceWindow(33, s.packageName), SourceWindow(34, s.packageName)))))
        assertEquals(SourceGateReason.PACKAGE_MISMATCH,
            decision(proof(windows = listOf(SourceWindow(33, "org.fixture.other")))))
    }
    @Test fun sourceConsentAndEveryFrameIdentityFieldBound() {
        val changed = listOf(s.copy(sessionId = "new"), s.copy(projectionId = "new"), s.copy(epoch = 10),
            s.copy(packageName = "org.fixture.other"), s.copy(windowId = 34))
        for (n in changed) {
            assertEquals(SourceGateReason.CONSENT_REQUIRED, ObserveSourceGate.evaluate(n, f, proof(), 51_000, rules()))
            assertEquals(SourceGateReason.SOURCE_CHANGED, ObserveSourceGate.evaluate(n, f, proof(), 51_000, rules(n)))
        }
        for (n in listOf(f.copy(seq = 12), f.copy(epoch = 10), f.copy(sha256 = "e".repeat(64)), f.copy(capturedMonoMs = 50_001)))
            assertEquals(SourceGateReason.FRAME_MISMATCH, decision(frame = n))
    }
    @Test fun emptyPolicyUnknownBankDenyAndUnpinnedCannotAllow() {
        assertEquals(SourceGateReason.DISABLED, ObserveSourceGate.evaluate(s, f, proof(), 51_000))
        assertEquals(SourceGateReason.DISABLED, ObserveSourceGate.evaluate(s, f, proof(), 51_000, ObserveSourceRules(masterEnabled = true)))
        assertEquals(SourceGateReason.DISABLED, ObserveSourceGate.evaluate(s, f, proof(), 51_000, ObserveSourceRules(sessionEnabled = true)))
        assertEquals(SourceGateReason.PACKAGE_NOT_ALLOWED, decision(policy = rules(allowed = emptySet())))
        assertEquals(SourceGateReason.PACKAGE_BLOCKED, decision(policy = rules(denied = setOf(s.packageName))))
        for (kind in listOf(SourcePackageClass.BANKING, SourcePackageClass.SENSITIVE))
            assertEquals(SourceGateReason.PACKAGE_BLOCKED, decision(proof(kind = kind)))
        assertEquals(SourceGateReason.PACKAGE_UNKNOWN, decision(proof(kind = SourcePackageClass.UNKNOWN)))
        assertEquals(SourceGateReason.FIXTURE_NOT_PINNED, decision(policy = rules(pins = emptySet())))
        assertEquals(SourceGateReason.UNVERIFIED, decision(proof(origin = SourceProofOrigin.UNVERIFIED)))
        assertEquals(SourceGateReason.UNVERIFIED, decision(null))
        assertEquals(SourceGateReason.UNVERIFIED, decision(ObserveSourceProof(selection = s, frame = f,
            scope = SourceScope.SINGLE_APP, inspectedMonoMs = 50_001, windowsComplete = true,
            windows = listOf(SourceWindow(33, s.packageName)), packageClass = SourcePackageClass.GENERAL, checks = clear)))
    }
    @Test fun invalidMetadataFailsBeforeAnyApproval() {
        for (n in listOf(s.copy(sessionId = ""), s.copy(sessionId = "a".repeat(129)), s.copy(projectionId = " "),
            s.copy(epoch = -1), s.copy(windowId = 0), s.copy(packageName = "../org.fixture.reader")))
            assertEquals(SourceGateReason.INVALID_SELECTION, ObserveSourceGate.evaluate(n, f, proof(), 51_000, rules(n)))
        for (n in listOf(f.copy(seq = -1), f.copy(sha256 = "bad")))
            assertEquals(SourceGateReason.FRAME_MISMATCH, decision(proof(frame = n), n))
    }
    @Test fun allPolicyAndProofCollectionsSnapshotAndRejectCastWrites() {
        val allowed = mutableSetOf(s.packageName); val denied = mutableSetOf("org.fixture.denied"); val pins = mutableSetOf(f.sha256)
        val windows = mutableListOf(SourceWindow(33, s.packageName)); val checks = clear.toMutableMap()
        val policy = rules(allowed = allowed, denied = denied, pins = pins)
        val p = proof(windows = windows, checks = checks)
        allowed.clear(); denied.add(s.packageName); pins.clear(); windows.clear(); checks.clear()
        assertEquals(SourceGateReason.ALLOWED_FIXTURE, decision(p, policy = policy))
        immutable { (policy.allowedPackages as MutableSet).clear() }
        immutable { (policy.blockedPackages as MutableSet).clear() }
        immutable { (policy.fixtureSha256 as MutableSet).clear() }
        immutable { (p.windows as MutableList).clear() }
        immutable { (p.checks as MutableMap).clear() }
        assertEquals(SourceGateReason.ALLOWED_FIXTURE, decision(p, policy = policy))
    }
    @Test fun approvalIsNotReusableAfterAgeOrLifecycleChange() {
        assertEquals(SourceGateReason.ALLOWED_FIXTURE, decision())
        assertEquals(SourceGateReason.SENSITIVE_SCREEN,
            decision(proof(checks = clear + (SourceHazard.PROJECTION_REVOKED to SourceCheck.BLOCKED))))
        assertEquals(SourceGateReason.STALE_FRAME, decision(now = 52_001))
        val next = s.copy(epoch = s.epoch + 1)
        assertEquals(SourceGateReason.SOURCE_CHANGED, ObserveSourceGate.evaluate(next, f, proof(), 51_000, rules(next)))
    }
}
