# T6.5c M3 — bàn giao UI ghi chú cục bộ

Nguồn cuối `404b8a71f107a6ecbf40300a58d39d49e269df5e`, nhánh `la-android-memory-ui`, từ main `584bb676f9e559eec858d6c93a309e86d6c3de36` (đã chứa M1). Hai commit code `7d8ebf40` + `404b8a71`; commit bằng chứng sau đó không đổi code. Copy lấy bằng git show PO `a4ac31116c33aed0bab502ab24c3ff3754b0c254`, android-ui-copy §6.7; không sửa tài liệu PO.

- Cài đặt → Xem ghi chú. Hồ sơ/tên theo asset sinh từ manifest. Danh sách, xem đủ sáu trường/nguồn/hạn địa phương, sửa bản cũ và xóa một bản/toàn hồ sơ. Không tạo ghi chú/tóm tắt hoặc đọc thành tiếng. Không model/POST.
- `files/a5/in/memory-ui.json` mặc định thiếu/tắt; chỉ true đúng schema và tệp riêng app 0600 mới mở sửa/bật hồ sơ. Mỗi hồ sơ M1 mặc định tắt. Master/profile tắt vẫn xem/xóa, không gia hạn; master tắt không tạo kho mới. Đọc lại cờ trước lưu/bật hồ sơ; nút cập nhật khi vào lại màn. Không thay GO/tiền.
- Sửa giữ ID/SID/scope/revision/epoch và nguồn mục cũ; mục tự viết mới user_reported. M1 kiểm/lọc và đọc lại trước trả thành công. Không retry bằng epoch mới. Xem/Hủy không gia hạn, lưu sửa có xác nhận mới gia hạn theo M1.
- Hai bước xóa đúng PO: nút Xóa → một hộp Xác nhận xóa/Hủy. Token một lần 300 giây monotonic ràng buộc profile/IDs/epoch; đổi hồ sơ/Hủy/ra nền vô hiệu. Xóa lỗi không báo thành công, không retry; M1 không xóa profile/key/ledger.
- Activity nonexported, FLAG_SECURE; dialog SecureOn; tắt screenshot recents/excludeFromRecents; lớp đen native trước pause, bỏ composition note/nháp/token và đọc lại khi resume. Tắt autofill. Không nội dung vào Intent/log/saved state/thông báo/xuất tự động. Đây là cơ chế trong source, chưa phải chứng minh thiết bị.

## Kiểm chứng trên archive sạch

`/tmp/la-frontend-memory-404b8a71` trích git archive đúng nguồn, chỉ android + profiles, không .git. Mười file thay đổi khớp byte worktree/commit/archive. Từ archive/android chạy:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

BUILD SUCCESSFUL **54 giây**, 54 task/53 thực thi. **402 JVM PASS, 0 failure/error/skip**, gồm 17 mới: 12 controller với kho M1 POSIX tạm (off/no-store, profile, epoch, token/hủy/hạn, xóa lỗi, sửa/TTL/nguồn/không hồi sinh), 3 cờ/file unsafe, 2 copy lỗi. Lint **0 error/9 warning**. Không sửa M1/engine/STT/tiền/GO/asset cũ/quyền Android. DEX có Activity mới; manifest không xuất Activity và không thêm quyền.

APK `/tmp/la-frontend-memory-404b8a71/android/app/build/outputs/apk/debug/app-debug.apk`, **23868347 byte**, SHA256 **b1b129a4ad48b726d71f79d75c358622b1ab0d3cf3282f5d25b0ed4dd5e9e1da**. Archive TAR SHA256 `7bab7842234c69d51bdb0dc2671ddaa0d057fcfbda8bf7b81ade843b6646f686`.

Các file kèm: validation.json (pins/số test/SHA), junit.xml.gz (đủ suite), gradle.log.gz, lint.xml.gz, apk-permissions.txt. SHA256SUMS ghim byte các bằng chứng. Archive đầu 7d8ebf40 cũng đạt400JVM/lint0/9 nhưng đã bị thay thế bởi bản cuối sau copy PO; không dùng APK đầu.

## Giới hạn

**A06/UI thật/recents/chụp/chia sẻ/IME/clipboard/Android Os/FD/SELinux/kill-reopen: UNRUN**. JVM dùng adapter POSIX tạm, không chứng minh độ bền adapter Android hoặc bảo vệ ảnh trên máy. Không mã hóa riêng ghi chú, không hứa chống camera ngoài/root/adb/bản sao ngoài app. AM1–AM4, mở cờ và nghiệm thu là cổng riêng. Không API/key/GPU/adb/cài/merge main; 0đ. Xem thêm `android/tools/NHO-M3.md` cho contract cờ và cách vận hành.
