package vn.live.assistant.nho

import vn.live.assistant.brain.memory.*

/** Tự ghi cục bộ. Snapshot count + epoch: không gọi save revision0 nếu đã20;
 * writer chen sau check bị M1 chặn stale_epoch, không rơi vào prune bản21. */
class TaoGhiChu(private val kho: MemoryNoteStore, private val master: Boolean = false,
    private val choGhi: () -> Boolean = { master }, private val monoMs: () -> Long = { System.nanoTime() / 1_000_000 }) {
    class BanMoi internal constructor(val profile: String, internal val epoch: Long, internal val id: String)
    class XacNhan internal constructor(internal val ban: BanMoi, internal val content: NoteContent, internal val started: Long)
    private var current: BanMoi? = null
    private var pending: XacNhan? = null
    private fun checkMaster() { if (!master || !choGhi()) throw NoteError("master_disabled") }
    private fun snapshot(profile: String): NoteListing {
        checkMaster()
        val rows = kho.list(profile)
        if (!rows.state.enabled) throw NoteError("profile_disabled")
        if (rows.tongSoGhiChu >= MAX_NOTES) throw NoteError("profile_full")
        return rows
    }
    @Synchronized fun huy() { current = null; pending = null }
    @Synchronized fun huyXacNhan() { pending = null }
    fun mo(profile: String): BanMoi {
        huy()
        val rows = snapshot(profile)
        return BanMoi(profile, rows.state.epoch, MemoryNoteStore.newNoteId()).also { synchronized(this) { current = it } }
    }
    private fun checkBan(ban: BanMoi) {
        synchronized(this) { if (current !== ban) throw NoteError("confirmation_required") }
        val rows = snapshot(ban.profile)
        if (rows.state.epoch != ban.epoch) throw NoteError("stale_epoch")
    }
    fun xacNhan(ban: BanMoi, content: NoteContent): XacNhan {
        checkBan(ban)
        // Chốt bản người dùng vừa xác nhận, không giữ list mutable hoặc nhận nguồn giả từ caller.
        val copy = content.copy(done = content.done.map { DoneItem(it.text, "user_reported") },
            pending = content.pending.toList(), uncertain = content.uncertain.toList())
        return XacNhan(ban, copy, monoMs()).also { synchronized(this) { pending = it } }
    }
    fun luu(t: XacNhan): NoteSaved {
        synchronized(this) {
            if (pending !== t || current !== t.ban || monoMs() - t.started !in 0..299_999) {
                pending = null; throw NoteError("confirmation_required")
            }
            pending = null // một lần; không tự lấy epoch mới khi ghi/đọc lại lỗi.
        }
        try {
            checkBan(t.ban)
            val scope = NoteScope("manual", 0, 0, 0, 0, 0) // Không suy SID/mốc từ phiên đang chạy.
            return kho.save(t.ban.profile, t.ban.id, "manual-${t.ban.id}", t.content, scope,
                t.ban.epoch, 0, true).also { huy() }
        } catch (e: NoteError) {
            // Các lỗi schema này được M1 chặn trước khi ghi note; cho sửa nháp rồi xác nhận mới.
            if (!loiNoiDung(e.code) && e.code != "profile_full") huy()
            throw e
        } catch (e: Exception) { huy(); throw e }
    }
    companion object {
        fun loiNoiDung(code: String) = code in setOf("unsafe_content", "invalid_content", "invalid_title", "invalid_next_step", "content_too_large")
    }
}
