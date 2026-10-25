package vn.live.assistant.nho

import com.google.gson.JsonParser
import org.junit.Assert.*
import vn.live.assistant.brain.memory.*
import java.nio.file.Files
import java.nio.file.Path

/** Chỉ kho POSIX tạm: tạo note hợp lệ rồi mô phỏng note cũ bị policy hiện tại chặn.
 * Không sửa adapter/validator thật và không mở filesDir Android hay note người dùng. */
internal class UnsafeDeleteFixture(filesDir: Path) {
    val disk = JvmNoteFiles(filesDir)
    var now = 1_800_000_000L
    val store = MemoryNoteStore(disk, true) { now }
    val ui = QuanLyGhiChu(store, true, { true }, { 100L })
    fun id(n: Int) = "%032x".format(n)
    fun path(n: Int, profile: String = "chung") = disk.root.resolve("$profile/${id(n)}.json")
    fun seed(n: Int, profile: String = "chung"): MemoryNote {
        var rows = store.list(profile)
        if (!rows.state.enabled) {
            store.setProfileEnabled(profile, true, rows.state.epoch)
            rows = store.list(profile)
        }
        return store.save(profile, id(n), "fixture-$n", NoteContent("Ghi chú mẫu", "Kiểm xoá",
            emptyList(), emptyList(), "Kiểm lại", emptyList()), NoteScope("manual", 0, 1, 1, 0, 0),
            rows.state.epoch, 0, true).note
    }
    fun makeUnsafe(n: Int): ByteArray {
        val p = path(n)
        val obj = JsonParser.parseString(String(Files.readAllBytes(p), Charsets.UTF_8)).asJsonObject
        obj.getAsJsonObject("content").addProperty("goal", "Bearer fixture-only-not-a-credential")
        val bytes = obj.toString().toByteArray(Charsets.UTF_8)
        // Ghi fixture trực tiếp: production save phải từ chối, không dùng save để bypass policy.
        Files.write(p, bytes)
        expectCode("unsafe_content") { NoteSchema.decode(bytes) }
        return bytes
    }
    fun epochBytes() = Files.readAllBytes(disk.root.resolve("chung/.state.json"))
    fun confirm(snapshot: NoteListing, id: String? = null, controller: QuanLyGhiChu = ui) =
        controller.buocHai(controller.batDauXoa("chung", snapshot, id))
}

internal fun expectCode(code: String, block: () -> Unit) {
    try { block(); fail("expected $code") } catch (e: NoteError) { assertEquals(code, e.code) }
}
