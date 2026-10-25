package vn.live.assistant.brain.memory

import android.content.Context
import java.util.UUID

/** Kho note M1: chỉ I/O cục bộ, không model/TTS/key/ledger; không tự nối vào app.
 * Cờ tổng mặc định false; caller tương lai truyền Context thật, KHÔNG đường dẫn UI/Intent.
 * Một instance/cờ cố định. Đổi master đóng controller cũ rồi tạo instance mới; chưa có UI điều khiển.
 * Gọi trên luồng I/O, không main UI. Mọi thao tác kho trong lock của adapter. */
class MemoryNoteStore internal constructor(private val files: NoteFiles, private val masterEnabled: Boolean = false,
    private val nowSeconds: () -> Long = { System.currentTimeMillis() / 1000 }) {
    companion object {
        fun forApp(context: Context, enabled: Boolean = false): MemoryNoteStore = MemoryNoteStore(AndroidNoteFiles(context), enabled)
        fun newNoteId(): String = UUID.randomUUID().toString().replace("-", "")
    }
    private data class Clock(val now: Long, val rollback: Boolean)
    private fun advance(d: NoteDirectory, s: ProfileMemoryState): ProfileMemoryState {
        need(s.epoch < Long.MAX_VALUE, "epoch_exhausted")
        return s.copy(epoch = s.epoch + 1).also { writeState(d, it) }
    }
    private fun writeState(d: NoteDirectory, s: ProfileMemoryState) = d.replace(".state.json",
        NoteSchema.json(mapOf("version" to 1, "epoch" to s.epoch, "enabled" to s.enabled)))
    private fun state(d: NoteDirectory): ProfileMemoryState {
        val b = d.read(".state.json") ?: run {
            need(noteNames(d).isEmpty(), "invalid_state"); return ProfileMemoryState()
        }
        val m = NoteSchema.parse(b); NoteSchema.keys(m, "version", "epoch", "enabled")
        need(NoteSchema.num(m["version"]) == 1L && m["enabled"] is Boolean, "invalid_state")
        return ProfileMemoryState(NoteSchema.num(m["epoch"]), m["enabled"] as Boolean)
    }
    private fun clearTemporary(d: NoteDirectory) {
        // Giữ flock toàn kho: không có writer hợp lệ còn dùng tệp này. Chỉ tên tạm do adapter sở hữu.
        for (name in d.names()) if (Regex("\\.tmp-[a-f0-9]{32}").matches(name)) d.delete(name)
    }
    private fun clock(root: NoteDirectory): Clock {
        clearTemporary(root)
        val b = root.read(".meta.json")
        val prior = if (b == null) {
            need(masterEnabled && root.names().all { it == ".lock" }, "invalid_state"); 0L
        } else {
            val m = NoteSchema.parse(b); NoteSchema.keys(m, "version", "last_seen_at")
            need(NoteSchema.num(m["version"]) == 1L, "invalid_state"); NoteSchema.num(m["last_seen_at"])
        }
        val wall = nowSeconds(); val effective = maxOf(wall, prior)
        need(effective >= 0 && effective <= Long.MAX_VALUE - RETENTION_SECONDS, "clock_error")
        if (b == null || effective > prior) root.replace(".meta.json", NoteSchema.json(mapOf("version" to 1, "last_seen_at" to effective)))
        return Clock(effective, wall < prior)
    }
    private fun noteNames(d: NoteDirectory) = d.names().filter { Regex("[a-f0-9]{32}\\.json").matches(it) }.sorted()
    private fun stored(d: NoteDirectory, profile: String, id: String): Pair<NoteMetadata, ByteArray>? {
        val bytes = d.read("$id.json") ?: return null
        val metadata = NoteSchema.metadata(bytes)
        need(metadata.profileId == profile && metadata.id == id, "invalid_file")
        return metadata to bytes
    }
    private fun read(d: NoteDirectory, profile: String, id: String): MemoryNote? =
        stored(d, profile, id)?.let { NoteSchema.decode(it.second) }
    private fun rows(d: NoteDirectory, profile: String): List<NoteMetadata> = noteNames(d).map {
        stored(d, profile, it.removeSuffix(".json"))?.first ?: throw NoteError("file_changed")
    }
    private fun listing(d: NoteDirectory, profile: String, rollback: Boolean): NoteListing {
        val safe = mutableListOf<MemoryNote>(); val unavailable = mutableListOf<UnavailableNote>()
        for (name in noteNames(d)) {
            // I/O, filesystem và envelope phải hợp lệ trước khi phân loại content.
            val (meta, bytes) = stored(d, profile, name.removeSuffix(".json")) ?: throw NoteError("file_changed")
            try { safe.add(NoteSchema.decode(bytes)) }
            catch (e: NoteError) {
                if (e.code !in setOf("unsafe_content", "invalid_content", "invalid_title", "invalid_next_step",
                        "invalid_source", "content_too_large", "invalid_file")) throw e
                unavailable.add(UnavailableNote(meta.id, meta.profileId))
            }
        }
        return NoteListing(state(d), safe.sortedWith(compareByDescending<MemoryNote> { it.scope.endMs }.thenBy { it.id }), rollback, unavailable)
    }
    private fun prune(d: NoteDirectory, profile: String, now: Long, savedId: String? = null): Int {
        clearTemporary(d)
        val all = rows(d, profile)
        val alive = all.filter { it.expiresAt > now }.sortedWith(compareByDescending<NoteMetadata> { it.updatedAt }.thenByDescending { it.id == savedId }.thenByDescending { it.id })
        val expired = all.filter { it.expiresAt <= now } + alive.drop(MAX_NOTES)
        if (expired.isNotEmpty()) {
            advance(d, state(d)) // vô hiệu nháp/callback cũ TRƯỚC khi xóa
            for (n in expired) d.delete("${n.id}.json")
        }
        return expired.size
    }
    private fun cleanup(root: NoteDirectory, now: Long): Int {
        var removed = 0
        for (p in MEMORY_PROFILES.sorted()) root.child(p, false)?.use { removed += prune(it, p, now) }
        return removed
    }
    private fun <T> checked(block: () -> T): T = try { block() }
        catch (e: NoteError) { throw e } catch (_: Exception) { throw NoteError("storage_error") }

    /** Không tạo bất kỳ kho/proﬁle mới khi master off; dữ liệu cũ vẫn lọc hạn trước trả về. */
    fun list(profile: String): NoteListing = checked {
        NoteSchema.profile(profile)
        files.access(masterEnabled) { root ->
            val time = clock(root); cleanup(root, time.now)
            root.child(profile, false)?.use { d ->
                listing(d, profile, time.rollback)
            } ?: NoteListing(ProfileMemoryState(), emptyList(), time.rollback)
        } ?: NoteListing(ProfileMemoryState(), emptyList(), false)
    }
    fun get(profile: String, id: String): NoteRead {
        NoteSchema.id(id)
        val snapshot = list(profile)
        if (snapshot.unavailable.any { it.id == id }) throw NoteError("unsafe_content")
        val note = snapshot.notes.firstOrNull { it.id == id } ?: throw NoteError("not_found")
        return NoteRead(note, snapshot.state, snapshot.clockRollback)
    }
    /** Bật hồ sơ cần master; tắt vẫn được khi master off. Không xóa note hoặc gia hạn. */
    fun setProfileEnabled(profile: String, enabled: Boolean, epoch: Long): ProfileMemoryState = checked {
        NoteSchema.profile(profile); need(!enabled || masterEnabled, "master_disabled")
        files.access(masterEnabled) { root ->
            val time = clock(root); cleanup(root, time.now)
            root.child(profile, masterEnabled)?.use { d ->
                val s = state(d); need(epoch == s.epoch, "stale_epoch")
                advance(d, s.copy(enabled = enabled))
            } ?: run { need(epoch == 0L, "stale_epoch"); ProfileMemoryState() }
        } ?: run { need(epoch == 0L, "stale_epoch"); ProfileMemoryState() }
    }
    fun save(profile: String, id: String, sessionId: String, content: NoteContent, scope: NoteScope,
             epoch: Long, revision: Long, confirmed: Boolean): NoteSaved = checked {
        need(masterEnabled, "master_disabled"); need(confirmed, "confirmation_required")
        NoteSchema.profile(profile); NoteSchema.id(id); NoteSchema.session(sessionId); NoteSchema.scope(scope)
        val clean = NoteSchema.content(content) // lọc trước mọi ghi note, không sửa bằng model
        files.access(true) { root ->
            val time = clock(root); val removedBefore = cleanup(root, time.now)
            root.child(profile, true)!!.use { d ->
                val s = state(d); need(s.epoch == epoch, "stale_epoch"); need(s.enabled, "profile_disabled")
                val old = read(d, profile, id)
                need(revision >= 0 && revision == (old?.revision ?: 0L) && revision < Long.MAX_VALUE, "stale_revision")
                need(old == null || old.sessionId == sessionId, "invalid_session")
                need(old == null || old.scope == scope, "scope_changed") // sửa note cũ giữ nguồn/mốc gốc
                need(rows(d, profile).none { it.sessionId == sessionId && it.id != id }, "session_already_saved")
                val note = MemoryNote(id, sessionId, profile, revision + 1, old?.createdAt ?: time.now,
                    time.now, time.now + RETENTION_SECONDS, clean, scope)
                val encoded = NoteSchema.encode(note) // cả 8KiB trước advance epoch
                advance(d, s)
                d.replace("$id.json", encoded)
                need(read(d, profile, id) == note, "verify_failed")
                val removedAfter = prune(d, profile, time.now, id)
                NoteSaved(note, state(d), removedBefore + removedAfter, time.rollback)
            }
        } ?: throw NoteError("storage_error")
    }
    /** Boolean là xác nhận cục bộ của caller. Token/hộp xác nhận 300s do controller M2 thực hiện, chưa có UI. */
    fun delete(profile: String, ids: Set<String>, epoch: Long, confirmed: Boolean): ProfileMemoryState =
        erase(profile, ids, epoch, confirmed)
    fun deleteAll(profile: String, epoch: Long, confirmed: Boolean): ProfileMemoryState = erase(profile, null, epoch, confirmed)
    private fun erase(profile: String, ids: Set<String>?, epoch: Long, confirmed: Boolean): ProfileMemoryState = checked {
        NoteSchema.profile(profile); ids?.forEach(NoteSchema::id); need(confirmed, "confirmation_required")
        // Không cần clock (kể cả đồng hồ lỗi/lùi); off không tạo kho. Cho xóa cả note hỏng nội dung.
        files.access(false) { root ->
            root.child(profile, false)?.use { d ->
                val s = state(d); need(s.epoch == epoch, "stale_epoch")
                val names = ids?.map { "$it.json" } ?: noteNames(d)
                val next = advance(d, s)
                names.forEach(d::delete)
                need(names.none { it in d.names() }, "delete_failed")
                next
            } ?: run { need(epoch == 0L, "stale_epoch"); ProfileMemoryState() }
        } ?: run { need(epoch == 0L, "stale_epoch"); ProfileMemoryState() }
    }
    /** App gọi khi mở/hoạt động; list/save cũng luôn dọn. Không service/timer/model nền. */
    fun cleanupExpired(): Int = checked {
        files.access(false) { root -> val time = clock(root); cleanup(root, time.now) } ?: 0
    }
}
