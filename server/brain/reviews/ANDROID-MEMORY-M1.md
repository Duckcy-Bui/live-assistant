# T6.5c M1 — kho nhớ Android, chưa bật

Nền `f0fb36aeb60bd46e675c47924066619fffaf5488`, nhánh `la-brain-android-memory-store`. Thực hiện lát 1 của plan `56849444`, điểm R3 của PO `73482fc1` và chốt đồng hồ của lead ngày 25/10/2026.

## Kết quả và phạm vi

Đã có thư viện `vn.live.assistant.brain.memory`: schema, CRUD có xác nhận/epoch/revision, tối đa 20 note mỗi hồ sơ, hết hạn 30 ngày, xóa một/nhiều note hoặc cả hồ sơ. Master và từng hồ sơ mặc định tắt; chưa nối caller sản phẩm. Master tắt vẫn xem/xóa dữ liệu cũ và dọn hạn, không gia hạn hoặc tạo kho mới.

Metadata lưu `last_seen_at` chỉ tăng. Mọi timestamp lưu/sửa và tính hạn dùng `max(wall, last_seen_at)`; giờ lùi vẫn đọc/lưu và trả `clockRollback`, không sửa timestamp cũ khi đọc. Xóa không phụ thuộc đồng hồ. Test ghim giờ lùi, mở lại kho, hạn không tăng khi effective_now đứng yên và dọn note đã hết hạn.

Adapter Android chỉ nhận `Context.filesDir`: thư mục 0700, file 0600, UID/loại file/inode/link được kiểm; mở NOFOLLOW/NONBLOCK; neo đường con bằng descriptor còn sống. Ghi tạm EXCL → fsync → rename → fsync thư mục → readback. Lock toàn kho, epoch tăng trước thay dữ liệu; không tuyên bố giao dịch nhiều file nguyên tử. Lỗi trả mã đóng, không kèm nội dung/path/cause.

Chi tiết API, schema, giới hạn, và phần còn thiếu: [README](../../../android/app/src/main/java/vn/live/assistant/brain/memory/README.md).

## Bằng chứng CPU/build

- `testDebugUnitTest assembleDebug --offline`: **375 JVM PASS**, 0 fail/error/skip; **21 test mới** (18 store, 3 schema).
- **33 vector** đối chiếu schema với `MemoryStore._record` Python thật, không dựng kho thật: `ORACLE_MATCH`; vector SHA `1273e3b536aa8fbfb13776bd27059aead9214dc03ec4ef2d7c70a6e6fbca6914`.
- Phủ CRUD/reopen, xác nhận/epoch/revision, hai writer cùng epoch, 4 hồ sơ, quota, clock rollback, master off, JSON/UTF-8/secret/size, symlink/hardlink/FIFO/quyền, lỗi write/readback/delete và temp còn lại.
- APK build SHA `0c36f94d1dc604bb7ba811c6a885260a862ec768d0b75a19f1df0d4bd885be76`; chưa cài.
- [Evidence/SHA](android-memory-m1/evidence.json), JUnit và log gzip cùng thư mục. Log compile đầu bị lỗi SDK không công khai `O_DIRECTORY`/`unlink` được giữ; bản cuối dùng `O_NONBLOCK` + `fstat` và `Os.remove`, build đạt.

Lệnh tái lập từ worktree:

```bash
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 android/gradlew -p android --offline testDebugUnitTest assembleDebug --console=plain
/home/duckcy/work/live-assistant/.venv/bin/python android/tools/sinh_mau_memory_note.py --check
```

## Giới hạn và bước sau

JVM kiểm core/schema bằng adapter POSIX tạm; adapter Android chỉ được compile. **Android Os/PFD/SELinux, `/proc/self/fd`, khóa liên tiến trình và kill/reopen/mất điện đều UNRUN**; cần instrumentation trước bật. Không lấy JVM làm bằng chứng thiết bị.

Chưa có UI, tóm tắt, model, key, nguồn hội thoại, ledger/quota, lịch nền hay đường POST. Không đổi manifest/build.gradle/dependency/STT/tiền/cấu hình sản phẩm. Bộ lọc note trước lưu không thay cổng lọc nguồn trước POST (PO R1); bảo vệ màn nháp/note/recents (R2) và quota hủy/lỗi (R4) thuộc lát sau. 0600 không phải mã hóa. M2 cần nối vòng đời dọn hạn và xác nhận UI; app bị dừng không cam kết xóa vật lý ngay đúng phút hết hạn.

Không API/GPU/adb, không gộp main. Phát hiện riêng của QA về `test_probe_t540.py` chờ `reading.wait()` 3 giây dưới tải được ghi nhận, chưa điều tra/sửa trong M1.
