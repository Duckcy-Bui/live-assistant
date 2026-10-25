# M1: đóng FD lock do caller sở hữu

Cha `8b47ee86e1e1c17496fd6b70469e3d288471aae7`. Sửa P2 review voice và chỉ thị lead sau lô 1 waits. Không đổi schema/quỹ/cờ/UI/POST.

`AndroidNoteFiles.Dir.locked()` nay gọi `withOwnedNoteDescriptor`: mở `.lock`, giữ FD, chạy tạo stream/tryLock/action/release/stream.close trong khối try và `Os.close(fd)` ở finally bên ngoài. Vì vậy constructor stream lỗi cũng đóng FD; open lỗi không đóng một FD chưa được sở hữu. Giữ thứ tự thả khóa → đóng stream → đóng FD. Không nuốt lỗi thành thành công.

Đây là khác biệt Android/JDK: [Android FileOutputStream(FileDescriptor)](https://developer.android.com/reference/java/io/FileOutputStream#FileOutputStream(java.io.FileDescriptor)) chỉ mượn descriptor, caller chịu trách nhiệm đóng. Đã kiểm tài liệu chính thức ngày 25/10/2026. Bản JVM POSIX M1 ban đầu không chạy adapter này nên không phát hiện lỗi.

Bằng chứng: **26 focused JVM PASS** (18 store, 3 schema, 5 ownership), assembleDebug offline đạt. Fake Os đếm open/close và borrowed stream không tự đóng FD: success; constructor lỗi; acquire/action/release/stream.close lỗi; open lỗi; 1.000 lượt success/failure. Thứ tự đóng và đúng một lần được kiểm. Đối chứng mutation bỏ close cuối → 4/5 ownership test FAIL, open-error vẫn PASS; khôi phục → 5/5 PASS. [Evidence/log/JUnit](android-memory-m1-fd/evidence.json).

```bash
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 android/gradlew -p android --offline testDebugUnitTest --tests '*OwnedNoteDescriptorTest' --tests '*MemoryNoteStoreTest' --tests '*MemorySchemaTest' assembleDebug --console=plain
```

Không dùng FileOutputStream JVM làm giả định ownership Android. Helper là đường production dùng thật, callback Os được thay bằng bộ đếm trong unit; chưa gọi Android Os/PFD/SELinux hay đo FD trên thiết bị. **Android runtime/adb UNRUN**, chưa gộp main; không API/GPU/key/model.
