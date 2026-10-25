package vn.live.assistant.nho

import vn.live.assistant.brain.memory.*

/** Controller cục bộ: chỉ sửa bản đã đọc; không tạo note/summary, không mạng/TTS.
 * Gọi I/O ngoài UI thread. Epoch/revision giữ nguyên từ lúc đọc, không tự retry bằng epoch mới. */
class QuanLyGhiChu(private val kho: MemoryNoteStore, private val master: Boolean = false,
    private val choGhi: () -> Boolean = { master }, private val monoMs: () -> Long = { System.nanoTime() / 1_000_000 }) {
    class XacNhan internal constructor(internal val profile: String, internal val epoch: Long,
        internal val ids: Set<String>, internal val all: Boolean, internal val started: Long,
        internal val step: Int)
    private var pending: XacNhan? = null
    fun danhSach(profile: String) = kho.list(profile)
    fun xem(profile: String, id: String) = kho.get(profile, id)
    fun suaDuoc(s: ProfileMemoryState) = master && choGhi() && s.enabled
    fun batHoSo(profile: String, value: Boolean, epoch: Long): ProfileMemoryState {
        if (value && (!master || !choGhi())) throw NoteError("master_disabled")
        huyXoa()
        return kho.setProfileEnabled(profile, value, epoch)
    }
    fun luu(ban: NoteRead, content: NoteContent): NoteSaved {
        if (!master || !choGhi()) throw NoteError("master_disabled")
        if (!ban.state.enabled) throw NoteError("profile_disabled")
        val n = ban.note
        if (n.revision <= 0) throw NoteError("stale_revision")
        huyXoa()
        return kho.save(n.profileId, n.id, n.sessionId, content, n.scope, ban.state.epoch, n.revision, true)
    }
    @Synchronized fun huyXoa() { pending = null }
    @Synchronized fun batDauXoa(profile: String, snapshot: NoteListing, id: String? = null): XacNhan {
        if (snapshot.notes.any { it.profileId != profile } || snapshot.unavailable.any { it.profileId != profile })
            throw NoteError("invalid_profile")
        val availableIds = (snapshot.notes.map { it.id } + snapshot.unavailable.map { it.id }).toSet()
        val ids = if (id == null) availableIds else setOf(id)
        if (ids.isEmpty() || !availableIds.containsAll(ids)) throw NoteError("not_found")
        return XacNhan(profile, snapshot.state.epoch, ids, id == null, monoMs(), 1).also { pending = it }
    }
    private fun hopLe(t: XacNhan, step: Int) {
        val age = monoMs() - t.started
        if (pending !== t || t.step != step || age !in 0..299_999) {
            pending = null; throw NoteError("confirmation_required")
        }
    }
    @Synchronized fun buocHai(t: XacNhan): XacNhan {
        hopLe(t, 1)
        return XacNhan(t.profile, t.epoch, t.ids, t.all, t.started, 2).also { pending = it }
    }
    fun xoa(t: XacNhan): ProfileMemoryState {
        synchronized(this) { hopLe(t, 2); pending = null } // token một lần kể cả I/O lỗi; không tự retry.
        return if (t.all) kho.deleteAll(t.profile, t.epoch, true) else kho.delete(t.profile, t.ids, t.epoch, true)
    }
}

/** Form đủ ô trống để thêm/bớt mục; giữ nguồn mục cũ, mục tự viết mới là user_reported. */
object BanSuaGhiChu {
    fun mo(c: NoteContent) = c.copy(
        done = (0 until 3).map { c.done.getOrNull(it) ?: DoneItem("", "user_reported") },
        pending = (0 until 2).map { c.pending.getOrNull(it) ?: "" },
        uncertain = (0 until 2).map { c.uncertain.getOrNull(it) ?: "" })
    fun noiDung(c: NoteContent) = c.copy(done = c.done.filter { it.text.isNotBlank() },
        pending = c.pending.filter { it.isNotBlank() }, uncertain = c.uncertain.filter { it.isNotBlank() })
}
