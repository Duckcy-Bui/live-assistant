"""Probe bản sửa: giữ body locked mới, dùng FileDescriptor thật để gọi helper production.

Dùng lại fixture borrowed của report gốc; chuyển registry sang FD thật + RandomAccessFile.
Không sửa body hoặc helper candidate. Os.close fake còn kiểm stream đã đóng và lock đã nhả.
"""
import argparse
import hashlib
from pathlib import Path

from make_borrowed_fd_probe import TEMPLATE


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    source = args.archive / 'android/app/src/main/java/vn/live/assistant/brain/memory/AndroidNoteFiles.kt'
    text = source.read_text()
    start = text.index('        fun <T> locked(')
    end = text.index('{', start) + 1
    level = 1
    while level:
        level += (text[end] == '{') - (text[end] == '}')
        end += 1
    body = text[start:end]
    template = TEMPLATE.replace('VoiceMemoryBorrowedFdReviewTest', 'VoiceMemoryOwnedFdReviewTest')
    template = template.replace('    private data class Lease(val raw: RandomAccessFile)\n', '')
    template = template.replace('Lease', 'java.io.FileDescriptor')
    replacements = [
        ('mutableListOf<java.io.FileDescriptor>()', 'mutableMapOf<java.io.FileDescriptor, RandomAccessFile>()'),
        ('fun close(fd: java.io.FileDescriptor) { fd.raw.close(); handles.remove(fd); closes++ }', '''fun close(fd: java.io.FileDescriptor) {
            assertTrue("stream phải đóng trước FD", failConstructor || streamCloses == 1)
            // Lấy được lock lần nữa chứng minh acquired.use đã nhả trước Os.close.
            handles.getValue(fd).channel.tryLock().use { assertNotNull(it) }
            handles.remove(fd)!!.close(); closes++
        }'''),
        ('''val fd = java.io.FileDescriptor(RandomAccessFile(tmp.newFile(), "rw"))
        opens++; handles.add(fd); latest = fd''', '''val raw = RandomAccessFile(tmp.newFile(), "rw")
        val fd = raw.fd
        opens++; handles[fd] = raw; latest = fd'''),
        ('handles.toList().forEach { it.raw.close() }', 'handles.values.toList().forEach { it.close() }'),
    ]
    for old, new in replacements:
        assert template.count(old) == 1, old
        template = template.replace(old, new)
    template = template.replace('fd.raw', 'handles.getValue(fd)')
    destination = args.archive / 'android/app/src/test/java/vn/live/assistant/brain/memory/VoiceMemoryOwnedFdReviewTest.kt'
    destination.write_text(template.replace('@BODY@', body))
    print('LOCKED_BODY_SHA256=' + hashlib.sha256(body.encode()).hexdigest())
    print('SOURCE_SHA256=' + hashlib.sha256(source.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
