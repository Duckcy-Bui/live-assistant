package vn.live.assistant.brain.memory

import java.io.FileDescriptor

/** FD do caller mở và sở hữu; action có thể tạo stream chỉ mượn FD.
 * Bao cả lỗi constructor/tryLock/action/release/stream.close. Open lỗi thì chưa có FD để đóng.
 * Tách callback Os để kiểm vòng đời bằng fixture JVM; không giả lập filesystem Android. */
internal inline fun <T> withOwnedNoteDescriptor(
    open: () -> FileDescriptor,
    close: (FileDescriptor) -> Unit,
    action: (FileDescriptor) -> T,
): T {
    val descriptor = open()
    try { return action(descriptor) }
    finally { close(descriptor) }
}
