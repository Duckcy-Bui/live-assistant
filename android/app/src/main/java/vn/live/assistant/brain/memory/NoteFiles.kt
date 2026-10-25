package vn.live.assistant.brain.memory

/** Một transaction I/O; adapter Android giữ handle thư mục + flock tới khi callback kết thúc.
 * JVM dùng adapter fixture riêng. Không nhận đường dẫn từ UI/Intent. */
internal interface NoteFiles {
    fun <T> access(create: Boolean, block: (NoteDirectory) -> T): T?
}
internal interface NoteDirectory : AutoCloseable {
    fun child(name: String, create: Boolean): NoteDirectory?
    fun names(): List<String>
    fun read(name: String): ByteArray?
    fun replace(name: String, bytes: ByteArray)
    fun delete(name: String)
}
