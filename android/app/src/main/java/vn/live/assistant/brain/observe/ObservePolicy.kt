package vn.live.assistant.brain.observe

import java.math.BigDecimal

/** Clock do caller cấp; đơn vị ms, không đọc đồng hồ/Android/ổ đĩa trong lõi. */
data class ObserveTime(val wallMs: Long, val monoMs: Long) {
    init { require(wallMs >= 0 && monoMs >= 0) { "invalid_observe_time" } }
    fun ageOf(then: ObserveTime): Long = maxOf(0, minOf(wallMs - then.wallMs, monoMs - then.monoMs))
}

data class ObserveGroup(
    val id: String,
    val begun: ObserveTime,
    val requestAt: ObserveTime? = null,
    val speechAt: ObserveTime? = null,
    val ended: ObserveTime? = null,
) { init { require(id.isNotBlank()) { "invalid_observe_id" } } }

data class ObserveFrame(val groupId: String, val at: ObserveTime)

/** Không có trường tiền/reservation/pending; không chứa ảnh, nhãn hoặc khóa HMAC. */
class ObserveQuotaState(groups: List<ObserveGroup> = emptyList(), frames: List<ObserveFrame> = emptyList()) {
    // Sao chép đầu vào và không để caller sửa danh sách bằng cast MutableList.
    val groups: List<ObserveGroup> = java.util.Collections.unmodifiableList(groups.toList())
    val frames: List<ObserveFrame> = java.util.Collections.unmodifiableList(frames.toList())
    init {
        require(this.groups.map { it.id }.distinct().size == this.groups.size) { "duplicate_observe_id" }
        require(this.frames.all { f -> this.groups.any { it.id == f.groupId } }) { "orphan_observe_frame" }
    }
}

data class ObserveSnapshot(
    val views: Int, val speeches: Int, val frames: Int,
    val viewWaitMs: Long, val speechWaitMs: Long, val rateWaitMs: Long, val active: Boolean,
)

enum class ObserveReason {
    ALLOWED, DISABLED, HOLD_INVALID, HOLD_TOO_LARGE, ACTIVE, RATE_LIMIT,
    VIEW_COOLDOWN, SPEECH_COOLDOWN, DUPLICATE_ID, GROUP_INACTIVE,
    FRAME_LIMIT, REQUEST_ALREADY_STARTED, SPEECH_ALREADY_STARTED,
}

data class ObserveTransition(val state: ObserveQuotaState, val reason: ObserveReason) {
    val accepted: Boolean get() = reason == ObserveReason.ALLOWED
}

/** Chỉ policy. ALLOWED không phải quyền chụp/POST, không reserve tiền hay cấp GO. */
object ObservePolicy {
    const val WINDOW_MS = 3_600_000L
    const val VIEW_COOLDOWN_MS = 60_000L
    const val SPEECH_COOLDOWN_MS = 180_000L
    const val MAX_VIEWS = 12
    const val MAX_SPEECHES = 6
    const val MAX_FRAMES = 24
    const val MAX_GROUP_FRAMES = 2
    val MAX_HOLD_VND: BigDecimal = BigDecimal("20")

    fun snapshot(state: ObserveQuotaState, now: ObserveTime): ObserveSnapshot {
        fun recent(t: ObserveTime) = now.ageOf(t) < WINDOW_MS
        val views = state.groups.filter { recent(it.begun) || it.requestAt?.let(::recent) == true }
        val speeches = state.groups.filter { it.speechAt?.let(::recent) == true }
        val frames = state.frames.filter { recent(it.at) }
        fun freesSlot(left: List<Long>, cap: Int): Long =
            if (left.size >= cap) left.sorted()[left.size - cap] else 0
        val viewLeft = views.map { maxOf(WINDOW_MS - now.ageOf(it.begun),
            it.requestAt?.let { t -> WINDOW_MS - now.ageOf(t) } ?: 0) }
        return ObserveSnapshot(views.size, speeches.size, frames.size,
            views.maxOfOrNull { maxOf(0, VIEW_COOLDOWN_MS - now.ageOf(it.begun)) } ?: 0,
            speeches.maxOfOrNull { maxOf(0, SPEECH_COOLDOWN_MS - now.ageOf(it.ended ?: it.begun)) } ?: 0,
            maxOf(freesSlot(viewLeft, MAX_VIEWS),
                freesSlot(speeches.map { WINDOW_MS - now.ageOf(it.speechAt!!) }, MAX_SPEECHES),
                freesSlot(frames.map { WINDOW_MS - now.ageOf(it.at) }, MAX_FRAMES)),
            state.groups.any { it.ended == null && recent(it.begun) })
    }

    fun holdReason(upperVnd: BigDecimal): ObserveReason = when {
        upperVnd.signum() < 0 -> ObserveReason.HOLD_INVALID
        upperVnd > MAX_HOLD_VND -> ObserveReason.HOLD_TOO_LARGE
        else -> ObserveReason.ALLOWED
    }

    fun admission(state: ObserveQuotaState, now: ObserveTime, upperVnd: BigDecimal,
                  masterEnabled: Boolean = false, sessionEnabled: Boolean = false): ObserveReason {
        if (!masterEnabled || !sessionEnabled) return ObserveReason.DISABLED
        holdReason(upperVnd).let { if (it != ObserveReason.ALLOWED) return it }
        val s = snapshot(state, now)
        return when {
            s.active -> ObserveReason.ACTIVE
            s.views >= MAX_VIEWS || s.speeches >= MAX_SPEECHES || s.frames >= MAX_FRAMES -> ObserveReason.RATE_LIMIT
            s.viewWaitMs > 0 -> ObserveReason.VIEW_COOLDOWN
            s.speechWaitMs > 0 -> ObserveReason.SPEECH_COOLDOWN
            else -> ObserveReason.ALLOWED
        }
    }

    fun begin(state: ObserveQuotaState, id: String, now: ObserveTime, upperVnd: BigDecimal,
              masterEnabled: Boolean = false, sessionEnabled: Boolean = false): ObserveTransition {
        require(id.isNotBlank()) { "invalid_observe_id" }
        val reason = admission(state, now, upperVnd, masterEnabled, sessionEnabled)
        if (reason != ObserveReason.ALLOWED) return ObserveTransition(state, reason)
        if (state.groups.any { it.id == id }) return ObserveTransition(state, ObserveReason.DUPLICATE_ID)
        return ObserveTransition(ObserveQuotaState(state.groups + ObserveGroup(id, now), state.frames), reason)
    }

    private fun active(state: ObserveQuotaState, id: String, now: ObserveTime) =
        state.groups.find { it.id == id && it.ended == null && now.ageOf(it.begun) < WINDOW_MS }

    /** Xin khung tính ngay cả khi callback timeout; không có thao tác hoàn quota. */
    fun requestFrame(state: ObserveQuotaState, id: String, now: ObserveTime,
                     enabled: Boolean = false): ObserveTransition {
        if (!enabled) return ObserveTransition(state, ObserveReason.DISABLED)
        if (active(state, id, now) == null) return ObserveTransition(state, ObserveReason.GROUP_INACTIVE)
        if (state.frames.count { it.groupId == id } >= MAX_GROUP_FRAMES || snapshot(state, now).frames >= MAX_FRAMES)
            return ObserveTransition(state, ObserveReason.FRAME_LIMIT)
        return ObserveTransition(ObserveQuotaState(state.groups, state.frames + ObserveFrame(id, now)), ObserveReason.ALLOWED)
    }

    /** Ghi mốc sẽ bắt đầu request, KHÔNG gửi mạng/giữ chỗ. Lát nối phải giao dịch cùng ledger. */
    fun startRequest(state: ObserveQuotaState, id: String, now: ObserveTime, upperVnd: BigDecimal,
                     enabled: Boolean = false): ObserveTransition {
        if (!enabled) return ObserveTransition(state, ObserveReason.DISABLED)
        holdReason(upperVnd).let { if (it != ObserveReason.ALLOWED) return ObserveTransition(state, it) }
        val group = active(state, id, now) ?: return ObserveTransition(state, ObserveReason.GROUP_INACTIVE)
        if (group.requestAt != null) return ObserveTransition(state, ObserveReason.REQUEST_ALREADY_STARTED)
        return replace(state, group.copy(requestAt = now))
    }

    /** Ghi khi bắt đầu lượt đọc; giọng 0đ vẫn tính, huỷ không hoàn lại lượt nói. */
    fun startSpeech(state: ObserveQuotaState, id: String, now: ObserveTime,
                    enabled: Boolean = false): ObserveTransition {
        if (!enabled) return ObserveTransition(state, ObserveReason.DISABLED)
        val group = active(state, id, now) ?: return ObserveTransition(state, ObserveReason.GROUP_INACTIVE)
        if (group.speechAt != null) return ObserveTransition(state, ObserveReason.SPEECH_ALREADY_STARTED)
        val s = snapshot(state, now)
        if (s.speeches >= MAX_SPEECHES) return ObserveTransition(state, ObserveReason.RATE_LIMIT)
        if (s.speechWaitMs > 0) return ObserveTransition(state, ObserveReason.SPEECH_COOLDOWN)
        return replace(state, group.copy(speechAt = now))
    }

    /** Kết thúc/huỷ/lỗi cùng giữ lại group; luôn được kết thúc khi tính năng đã tắt. */
    fun finish(state: ObserveQuotaState, id: String, now: ObserveTime): ObserveTransition {
        val group = state.groups.find { it.id == id } ?: return ObserveTransition(state, ObserveReason.GROUP_INACTIVE)
        return if (group.ended != null) ObserveTransition(state, ObserveReason.ALLOWED)
        else replace(state, group.copy(ended = now))
    }

    private fun replace(state: ObserveQuotaState, group: ObserveGroup) = ObserveTransition(
        ObserveQuotaState(state.groups.map { if (it.id == group.id) group else it }, state.frames), ObserveReason.ALLOWED)
}
