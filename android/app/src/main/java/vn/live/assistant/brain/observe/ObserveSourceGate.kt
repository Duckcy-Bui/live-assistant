package vn.live.assistant.brain.observe

/** Không suy CLEAR từ thiếu cờ; mọi detector phải trả trạng thái tường minh. */
enum class SourceCheck { CLEAR, BLOCKED, UNKNOWN }
enum class SourceScope { SINGLE_APP, FULL_DISPLAY, UNKNOWN }
enum class SourceProofOrigin { FIXTURE_HARNESS, UNVERIFIED }
enum class SourcePackageClass { GENERAL, BANKING, SENSITIVE, UNKNOWN }
enum class SourceHazard {
    PASSWORD_INPUT, KEYBOARD, FLAG_SECURE, OVERLAY, NOTIFICATION, DEVICE_LOCKED,
    SOURCE_HIDDEN, PROJECTION_REVOKED, INVALID_CAPTURE, LOGIN, OTP, PAYMENT,
    BANKING, PRIVATE_NOTE, API_KEY, USER_PRIVATE,
}
enum class SourceGateReason {
    ALLOWED_FIXTURE, DISABLED, CONSENT_REQUIRED, INVALID_SELECTION, UNVERIFIED,
    FULL_DISPLAY, SOURCE_UNKNOWN, SOURCE_CHANGED, FRAME_MISMATCH, STALE_FRAME,
    STALE_EVIDENCE, WINDOW_UNKNOWN, WINDOW_MISMATCH, PACKAGE_MISMATCH,
    PACKAGE_NOT_ALLOWED, PACKAGE_BLOCKED, PACKAGE_UNKNOWN, FIXTURE_NOT_PINNED,
    SAFETY_UNKNOWN, SENSITIVE_SCREEN,
}

/** Chốt đầu phiên; thay phiên/nguồn/epoch phải có selection và xác nhận mới. */
data class SelectedObserveSource(val sessionId: String, val projectionId: String,
    val epoch: Long, val packageName: String, val windowId: Long)
data class ObserveFrameIdentity(val seq: Long, val epoch: Long, val sha256: String, val capturedMonoMs: Long)
data class SourceWindow(val id: Long, val packageName: String)

/** Chỉ metadata trong RAM. Không ảnh/OCR/title; không tự log data class. */
class ObserveSourceProof(
    val origin: SourceProofOrigin = SourceProofOrigin.UNVERIFIED,
    val selection: SelectedObserveSource? = null,
    val frame: ObserveFrameIdentity? = null,
    val scope: SourceScope = SourceScope.UNKNOWN,
    val inspectedMonoMs: Long? = null,
    val windowsComplete: Boolean = false,
    windows: List<SourceWindow>? = null,
    val packageClass: SourcePackageClass = SourcePackageClass.UNKNOWN,
    checks: Map<SourceHazard, SourceCheck> = emptyMap(),
) {
    val windows: List<SourceWindow>? = windows?.let { java.util.Collections.unmodifiableList(it.toList()) }
    val checks: Map<SourceHazard, SourceCheck> = java.util.Collections.unmodifiableMap(checks.toMap())
}

/** Lát đầu chỉ ảnh fixture ghim. Không có cờ mở nội dung thật hoặc cổng POST ở O1. */
class ObserveSourceRules(
    val masterEnabled: Boolean = false,
    val sessionEnabled: Boolean = false,
    val consentForSelectedSource: SelectedObserveSource? = null,
    allowedPackages: Set<String> = emptySet(),
    blockedPackages: Set<String> = emptySet(),
    fixtureSha256: Set<String> = emptySet(),
) {
    val allowedPackages: Set<String> = java.util.Collections.unmodifiableSet(allowedPackages.toSet())
    val blockedPackages: Set<String> = java.util.Collections.unmodifiableSet(blockedPackages.toSet())
    val fixtureSha256: Set<String> = java.util.Collections.unmodifiableSet(fixtureSha256.toSet())
}

/** Quyết định cục bộ trên evidence được adapter đáng tin cung cấp trong tương lai.
 * Không xác minh Android thật bằng chính các boolean này; thiếu adapter → UNVERIFIED.
 * Phải gọi lại với snapshot hiện hành ngay trước reserve/key/body và trước phát.
 * Kết quả không phải grant có thể cache; không thay quyền/quỹ/GO/L-36. */
object ObserveSourceGate {
    const val MAX_FRAME_AGE_MS = 2_000L
    private val packagePattern = Regex("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z][A-Za-z0-9_]*)+")
    private val digestPattern = Regex("[0-9a-f]{64}")
    private fun valid(s: SelectedObserveSource) = s.sessionId.length in 1..128 && s.sessionId.isNotBlank() &&
        s.projectionId.length in 1..128 && s.projectionId.isNotBlank() && s.epoch >= 0 &&
        s.windowId > 0 && s.packageName.length in 1..255 && packagePattern.matches(s.packageName)
    fun evaluate(selected: SelectedObserveSource?, frame: ObserveFrameIdentity?, proof: ObserveSourceProof?,
                 nowMonoMs: Long, rules: ObserveSourceRules = ObserveSourceRules()): SourceGateReason {
        if (!rules.masterEnabled || !rules.sessionEnabled) return SourceGateReason.DISABLED
        if (selected == null || !valid(selected)) return SourceGateReason.INVALID_SELECTION
        if (rules.consentForSelectedSource != selected) return SourceGateReason.CONSENT_REQUIRED
        if (proof == null || proof.origin != SourceProofOrigin.FIXTURE_HARNESS) return SourceGateReason.UNVERIFIED
        if (proof.scope == SourceScope.FULL_DISPLAY) return SourceGateReason.FULL_DISPLAY
        if (proof.scope != SourceScope.SINGLE_APP) return SourceGateReason.SOURCE_UNKNOWN
        if (proof.selection != selected) return SourceGateReason.SOURCE_CHANGED
        if (frame == null || frame.seq < 0 || frame.epoch != selected.epoch ||
            !digestPattern.matches(frame.sha256) || proof.frame != frame) return SourceGateReason.FRAME_MISMATCH
        if (nowMonoMs < 0 || frame.capturedMonoMs < 0 || frame.capturedMonoMs > nowMonoMs ||
            nowMonoMs-frame.capturedMonoMs > MAX_FRAME_AGE_MS) return SourceGateReason.STALE_FRAME
        val inspected = proof.inspectedMonoMs
        if (inspected == null || inspected < frame.capturedMonoMs || inspected > nowMonoMs ||
            nowMonoMs-inspected > MAX_FRAME_AGE_MS) return SourceGateReason.STALE_EVIDENCE
        val windows = proof.windows
        if (!proof.windowsComplete || windows == null) return SourceGateReason.WINDOW_UNKNOWN
        // Nhiều cửa sổ, kể cả cùng package: không suy lớp nào thực sự nằm trong JPEG.
        if (windows.size != 1 || windows.single().id != selected.windowId) return SourceGateReason.WINDOW_MISMATCH
        if (windows.single().packageName != selected.packageName) return SourceGateReason.PACKAGE_MISMATCH
        if (selected.packageName in rules.blockedPackages || proof.packageClass in setOf(SourcePackageClass.BANKING,SourcePackageClass.SENSITIVE))
            return SourceGateReason.PACKAGE_BLOCKED
        if (proof.packageClass != SourcePackageClass.GENERAL) return SourceGateReason.PACKAGE_UNKNOWN
        if (selected.packageName !in rules.allowedPackages) return SourceGateReason.PACKAGE_NOT_ALLOWED
        if (frame.sha256 !in rules.fixtureSha256) return SourceGateReason.FIXTURE_NOT_PINNED
        if (proof.checks.values.any { it == SourceCheck.BLOCKED }) return SourceGateReason.SENSITIVE_SCREEN
        if (SourceHazard.values().any { proof.checks[it] != SourceCheck.CLEAR }) return SourceGateReason.SAFETY_UNKNOWN
        return SourceGateReason.ALLOWED_FIXTURE
    }
}
