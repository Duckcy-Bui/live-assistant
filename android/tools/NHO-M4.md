# M4 — tự viết ghi chú, cục bộ và mặc định tắt

Nối trên UI M3/E-01. Copy nguyên văn PO `a112039e` android-ui-copy §6.8, sáu trường dùng §6.7. Cờ M3 `files/a5/in/memory-ui.json` mặc định tắt; từng hồ sơ M1 cũng mặc định tắt. Không thêm cờ/GO, quyền, model/POST, TTS, đọc hội thoại, tóm tắt hoặc tạo nền. Không tự mở cờ hay bật hồ sơ.

Tạo ghi chú chỉ mở nháp RAM. Người dùng tự điền tên việc/mục tiêu/việc đã ghi nhận/còn dở/bước tiếp/điều chưa chắc; Lưu ghi chú mở một hộp Xác nhận/Hủy, Xác nhận mới gọi kho. Hủy hộp giữ nháp; Hủy form/đổi hồ sơ/ra nền bỏ nháp, không ghi. Không lưu nháp vào files/saved state/Intent/log, không tự xuất/sao chép. Form và hộp xác nhận nằm trong Activity FLAG_SECURE, dialog SecureOn; bảo vệ recents kế thừa M3. Chưa kiểm trên A06.

Nguồn hiển thị **Tự ghi**, `scope.kind=manual`; done.source luôn user_reported. Không thêm enum/schema. Manual note có UUID32 và SID riêng `manual-<UUID32>`, không lấy SID/phạm vi phiên đang chạy; scope đếm/mốc đều0 vì không có hội thoại làm nguồn. M1 chốt thời gian UTC/hạn30ngày từ save có xác nhận. Note hội thoại và nguồn assistant_said/user_confirmed giữ nguyên nhãn.

Mở nháp, mở xác nhận và ghi đều kiểm master/profile. Token xác nhận chốt nội dung/hồ sơ/epoch/ID, một lần, tối đa300giây monotonic; Hủy/đổi hồ sơ/bỏ màn vô hiệu token. Sai/thiếu cờ chặn trước tạo, không dựa instance master cũ để lách; ứng dụng đọc lại cờ trước thao tác. Dùng duy nhất MemoryNoteStore.forApp Context.filesDir, không đường dẫn từ UI/Intent.

## Cổng20 bản không xóa bản cũ

M1.save vốn dọn bản sống cũ nếu chấp nhận bản21. M4 KHÔNG sửa cơ chế M1, không gọi save rồi trông chờ dọn:

1. Lấy danh sách đã lọc hạn của đúng hồ sơ; thiếu/đọc lỗi không cho mở nháp/xác nhận/ghi.
2. `count>=MAX_NOTES(20)` từ chối; giữ nháp khi đang viết, không tự xóa/ghi đè. UI báo đúng hồ sơ đã đầy.
3. Giữ epoch từ lúc mở nháp; trước ghi đọc lại và yêu cầu epoch vẫn khớp. Không tự thay bằng epoch mới. M1.save cũng so epoch dưới khóa kho trước ghi. Nếu writer chen giữa check và save, stale_epoch chặn, không rơi vào prune bản21.

Bản hết hạn được M1 dọn theo chính sách hiện hành; đồng hồ lùi dùng watermark, không tự khóa tạo. Cờ tắt vẫn xem/xóa note cũ theo M3.

Chỉ thông báo thành công sau M1 ghi và readback thành công. Lỗi nội dung trước ghi note cho sửa nháp và xác nhận token mới. Đầy/xung đột/lỗi I/O giữ chữ nháp trên màn nhưng khóa lưu, cần người dùng mở lại danh sách kiểm trước khi tạo tiếp; không tự thử lại hoặc đổi ID sau lỗi chưa rõ. Tệp có thể đã ghi dù readback báo lỗi; không coi lỗi là chưa có note. Không đổi key/ledger/GO/giới hạn tiền.

JVM dùng kho POSIX tạm: xác nhận/hủy/token/cờ, đủ20/19→20/đầy sau nháp, writer chen trước M1save, giữ nội dung và nguồn, lọc bí mật giả, lỗi sau ghi, TTL/clock. Đây không chứng minh Android Os/FD/SELinux, độ bền kill-reopen hay render/privacy/IME/recents trên A06. AM1–AM4 vẫn cổng riêng; không mở cờ từ công việc offline.

Build từ git archive android+profiles, tại android:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```
