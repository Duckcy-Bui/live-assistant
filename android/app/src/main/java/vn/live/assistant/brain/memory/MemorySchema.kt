package vn.live.assistant.brain.memory

import java.nio.ByteBuffer
import java.nio.charset.CodingErrorAction
import java.text.Normalizer
import vn.live.assistant.brain.StreamJson

/** Mã đóng; không kèm nội dung note, đường dẫn hoặc exception gốc. */
class NoteError(val code: String) : IllegalStateException(code)
internal fun need(ok: Boolean, code: String) { if (!ok) throw NoteError(code) }

const val RETENTION_SECONDS = 30L * 86400
const val MAX_NOTES = 20
const val MAX_NOTE_BYTES = 8192
val MEMORY_PROFILES: Set<String> = setOf("chung", "code", "nestwidget", "viet-tai-lieu")

data class DoneItem(val text: String, val source: String)
data class NoteContent(val title: String, val goal: String, val done: List<DoneItem>,
    val pending: List<String>, val nextStep: String, val uncertain: List<String>)
data class NoteScope(val kind: String, val startMs: Long, val endMs: Long, val messageCount: Long,
    val interruptedCount: Long, val missingAckCount: Long)
data class MemoryNote(val id: String, val sessionId: String, val profileId: String, val revision: Long,
    val createdAt: Long, val updatedAt: Long, val expiresAt: Long, val content: NoteContent, val scope: NoteScope)
data class ProfileMemoryState(val epoch: Long = 0, val enabled: Boolean = false)
/** Không chứa bất kỳ nội dung/nhãn/scope/session của note không được phép hiển thị. */
data class UnavailableNote(val id: String, val profileId: String)
data class NoteListing(val state: ProfileMemoryState, val notes: List<MemoryNote>, val clockRollback: Boolean,
    val unavailable: List<UnavailableNote> = emptyList())
internal data class NoteMetadata(val id: String, val sessionId: String, val profileId: String, val revision: Long,
    val createdAt: Long, val updatedAt: Long, val expiresAt: Long, val scope: NoteScope)
data class NoteRead(val note: MemoryNote, val state: ProfileMemoryState, val clockRollback: Boolean)
data class NoteSaved(val note: MemoryNote, val state: ProfileMemoryState, val removed: Int, val clockRollback: Boolean)

/** Schema note PC v1. Android ghi thời gian UTC giây nguyên, scope ms nguyên; không nhập kho PC. */
internal object NoteSchema {
    private val sources = setOf("user_reported", "assistant_said", "user_confirmed")
    private val forbidden = listOf(
        "(?i)\\b(?:sk-|AIza|ghp_|github_pat_)[A-Za-z0-9_-]{8,}",
        "(?iu)(?:api[_ -]?key|password|passwd|secret|authorization|mật\\s*khẩu|khóa\\s*api|khoá\\s*api)\\s*(?:[:=]|\\blà\\b|\\bis\\b)\\s*\\S+",
        "(?i)\\bbearer\\s+\\S+", "-----BEGIN [A-Z ]*PRIVATE KEY-----", "(?i)data:(?:image|audio)/",
        "[A-Za-z0-9+/=_-]{48,}", "(?imu)^\\s*(?:user|assistant|system|người dùng|trợ lý)\\s*:", "<[^>]+>", "```").map(::Regex)
    private fun size(s: String) = s.codePointCount(0, s.length)
    private fun white(c: Char) = c.isWhitespace() || c in '\u001c'..'\u001f' || c == '\u0085'
    fun text(s: String): String {
        need(s.length <= MAX_NOTE_BYTES, "content_too_large")
        // Codec kiểm surrogate lẻ, không thay bằng ký tự thay thế khi ghi UTF-8.
        try { StreamJson.encode(s) } catch (_: Exception) { throw NoteError("invalid_content") }
        val n = Normalizer.normalize(s, Normalizer.Form.NFC)
        need(n.none { it.code < 32 && it != '\n' && it != '\t' }, "invalid_content")
        need(forbidden.none { it.containsMatchIn(n) }, "unsafe_content")
        return n.trim(::white)
    }
    fun content(c: NoteContent): NoteContent {
        need(c.done.size <= 3 && c.pending.size <= 2 && c.uncertain.size <= 2, "invalid_content")
        val t = text(c.title); val g = text(c.goal); val next = text(c.nextStep)
        need(t.isNotEmpty() && size(t) <= 80 && t.split(Regex("[\\s\\p{Z}\\u0085]+" )).size <= 8, "invalid_title")
        need(size(next) <= 160, "invalid_next_step")
        val done = c.done.map { need(it.source in sources, "invalid_source"); DoneItem(text(it.text), it.source) }
        val pending = c.pending.map(::text); val uncertain = c.uncertain.map(::text)
        need(done.all { it.text.isNotEmpty() } && (pending + uncertain).all { it.isNotEmpty() }, "invalid_content")
        need((listOf(t, g, next) + done.map { it.text } + pending + uncertain).sumOf(::size) <= 1500, "content_too_large")
        return NoteContent(t, g, done, pending, next, uncertain)
    }
    fun profile(p: String) { need(p in MEMORY_PROFILES, "invalid_profile") }
    fun id(id: String) { need(Regex("[a-f0-9]{32}").matches(id), "invalid_id") }
    fun scope(s: NoteScope) {
        need(s.kind in setOf("available_session", "tail_only", "manual") &&
            s.startMs >= 0 && s.endMs >= s.startMs && s.messageCount >= 0 &&
            s.interruptedCount >= 0 && s.missingAckCount >= 0, "invalid_scope")
    }
    fun session(s: String) {
        need(s.isNotEmpty() && size(s) <= 128 && text(s) == s && '\n' !in s && '\t' !in s, "invalid_session")
    }
    fun record(n: MemoryNote): MemoryNote {
        validateMetadata(NoteMetadata(n.id, n.sessionId, n.profileId, n.revision, n.createdAt, n.updatedAt, n.expiresAt, n.scope))
        return n.copy(content = content(n.content))
    }
    fun encode(n: MemoryNote): ByteArray {
        val r = record(n); val c = r.content; val s = r.scope
        return json(linkedMapOf("version" to 1, "id" to r.id, "session_id" to r.sessionId, "profile_id" to r.profileId,
            "revision" to r.revision, "created_at" to r.createdAt, "updated_at" to r.updatedAt,
            "expires_at" to r.expiresAt, "confirmed" to true,
            "content" to linkedMapOf("title" to c.title, "goal" to c.goal,
                "done" to c.done.map { mapOf("text" to it.text, "source" to it.source) }, "pending" to c.pending,
                "next_step" to c.nextStep, "uncertain" to c.uncertain),
            "scope" to mapOf("kind" to s.kind, "start_ms" to s.startMs, "end_ms" to s.endMs,
                "message_count" to s.messageCount, "interrupted_count" to s.interruptedCount, "missing_ack_count" to s.missingAckCount)))
    }
    fun json(v: Any?): ByteArray {
        val b = try { StreamJson.encode(v).toByteArray(Charsets.UTF_8) } catch (_: Exception) { throw NoteError("invalid_file") }
        need(b.size <= MAX_NOTE_BYTES, "file_too_large"); return b
    }
    fun parse(b: ByteArray): Map<String, Any?> {
        need(b.size <= MAX_NOTE_BYTES, "file_too_large")
        try {
            val s = Charsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(b)).toString()
            @Suppress("UNCHECKED_CAST")
            return StreamJson.parse(s) as? Map<String, Any?> ?: throw NoteError("invalid_file")
        } catch (_: Exception) { throw NoteError("invalid_file") }
    }
    fun keys(m: Map<String, Any?>, vararg keys: String) { need(m.keys == keys.toSet(), "invalid_file") }
    fun str(v: Any?): String = v as? String ?: throw NoteError("invalid_file")
    fun num(v: Any?): Long {
        val raw = (v as? StreamJson.Number)?.raw ?: throw NoteError("invalid_file")
        need(Regex("0|[1-9][0-9]*").matches(raw), "invalid_file")
        return raw.toLongOrNull() ?: throw NoteError("invalid_file")
    }
    @Suppress("UNCHECKED_CAST") fun obj(v: Any?): Map<String, Any?> = v as? Map<String, Any?> ?: throw NoteError("invalid_file")
    fun list(v: Any?): List<*> = v as? List<*> ?: throw NoteError("invalid_file")
    private fun validateMetadata(n: NoteMetadata): NoteMetadata {
        id(n.id); profile(n.profileId); session(n.sessionId); scope(n.scope)
        need(n.revision > 0 && n.createdAt >= 0 && n.updatedAt >= n.createdAt &&
            n.updatedAt <= Long.MAX_VALUE - RETENTION_SECONDS && n.expiresAt == n.updatedAt + RETENTION_SECONDS, "invalid_file")
        return n
    }
    /** TTL/quota chỉ đọc envelope; nội dung không được trả ra từ đường này. */
    fun metadata(b: ByteArray): NoteMetadata = metadata(parse(b))
    private fun metadata(m: Map<String, Any?>): NoteMetadata {
        keys(m, "version", "id", "session_id", "profile_id", "revision", "created_at", "updated_at", "expires_at", "confirmed", "content", "scope")
        need(num(m["version"]) == 1L && m["confirmed"] == true, "invalid_file")
        val s = obj(m["scope"]); keys(s, "kind", "start_ms", "end_ms", "message_count", "interrupted_count", "missing_ack_count")
        return validateMetadata(NoteMetadata(str(m["id"]), str(m["session_id"]), str(m["profile_id"]), num(m["revision"]),
            num(m["created_at"]), num(m["updated_at"]), num(m["expires_at"]),
            NoteScope(str(s["kind"]), num(s["start_ms"]), num(s["end_ms"]), num(s["message_count"]), num(s["interrupted_count"]), num(s["missing_ack_count"]))))
    }
    fun decode(b: ByteArray): MemoryNote {
        val m = parse(b); val n = metadata(m)
        val c = obj(m["content"]); keys(c, "title", "goal", "done", "pending", "next_step", "uncertain")
        val done = list(c["done"]).map { val d = obj(it); keys(d, "text", "source"); DoneItem(str(d["text"]), str(d["source"])) }
        return record(MemoryNote(n.id, n.sessionId, n.profileId, n.revision, n.createdAt, n.updatedAt, n.expiresAt,
            NoteContent(str(c["title"]), str(c["goal"]), done, list(c["pending"]).map(::str), str(c["next_step"]), list(c["uncertain"]).map(::str)), n.scope))
    }
}
