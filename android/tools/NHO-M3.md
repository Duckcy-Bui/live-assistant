# Ghi chú Android M3 — chỉ cục bộ, mặc định tắt

Từ Cài đặt → **Xem ghi chú**. Danh sách theo tên hồ sơ sinh từ `profiles/manifest.toml`; đổi hồ sơ ở màn này không đổi hồ sơ trả lời/phiên. Chỉ dùng `MemoryNoteStore.forApp(context, enabled)` M1 với `Context.filesDir`; không nhận đường dẫn hoặc nội dung từ Intent. Không tạo note/tóm tắt, model/POST, TTS, dịch vụ nền hoặc thông báo. Không đổi tiền/GO/ledger.

Cờ riêng `files/a5/in/memory-ui.json`, nội dung đúng `{"memory_ui":true}`, tệp thường 0600 của app, một hardlink, không symlink file/cha, tối đa 256 byte; sai/thiếu → tắt. App không tự tạo cờ. Cờ này chỉ mở UI sửa và cho bật nhớ từng hồ sơ (mỗi hồ sơ M1 mặc định tắt); không phải GO API hoặc duyệt AM1–AM4. Đọc lại khi vào/quay lại màn; kiểm lại cờ trước lưu/bật hồ sơ. Sau đổi cờ bên ngoài phải mở lại màn để cập nhật nút. Không cung cấp lệnh bật/cài/adb trong lát offline này.

Tắt master/hồ sơ vẫn xem/xóa kho cũ, dọn hạn khi truy cập; không tạo kho mới khi master tắt. Sửa chỉ bản đã đọc, giữ ID/SID/scope/revision/epoch và nguồn từng mục `done`. Mục thêm bằng tay có nguồn `user_reported`. Không tự đổi nguồn lời trợ lý thành người dùng xác nhận. Lưu thay đổi là xác nhận ghi cục bộ; M1 kiểm/lọc và đọc lại trước trả thành công. Xem/Hủy/tắt không gia hạn; hiện `expires_at` theo ngày giờ máy, giải thích hạn 30 ngày. Đồng hồ lùi dùng watermark M1, không khóa sửa chỉ vì lùi.

Xóa hai bước theo PO a4ac3111 §6.7: nút Xóa → một hộp **Xác nhận xóa/Hủy**. Token ràng buộc hồ sơ/tập ID/epoch, một lần, 300 giây monotonic tính từ mở hộp; Hủy, đổi hồ sơ, rời màn làm mất token. Bản đổi trước thao tác bị chặn, không retry tự lấy epoch mới. Xóa toàn bộ chỉ profile đang xem; không xóa profile/key/ledger. M1 xác minh vắng tệp trước trả thành công; lỗi giữa chừng có thể đã xóa một phần, UI không báo thành công. Không hoàn tác bằng Hủy sau thực thi.

Mọi tiêu đề/chi tiết/form/hộp xác nhận trong `GhiChuActivity` nonexported: `FLAG_SECURE`, dialog `SecureOn`, `setRecentsScreenshotEnabled(false)`, excludeFromRecents, phủ đen native trước `onPause`. Khi pause bỏ composition giữ note/nháp/token; resume đọc kho/cờ lại. Không đưa nội dung vào Intent, log, saved-instance state, thông báo hoặc xuất/sao chép tự động; autofill tắt. Kho M1 0600 không phải mã hóa.

JVM kiểm controller với kho POSIX tạm thật (không đọc kho người dùng), cờ fail-closed và copy lỗi; archive build/lint chỉ chứng minh compile/package. **Chưa kiểm A06**: che recents/chụp/chia sẻ từng cửa sổ, bàn phím/clipboard, adapter Android Os/FD/SELinux, ghi bền/kill-reopen. Không hứa bảo vệ trước camera ngoài/root/adb hoặc bản sao ngoài app. Cờ vẫn tắt, AM1–AM4/GO không được mở bởi thay đổi này.

Lệnh từ archive gồm `android/` và `profiles/`, tại `android/`:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```
