# Cờ ghi âm bài cáp — điểm nối Q6, mặc định tắt

Đây là mã chuẩn bị. **Owner Q6 chưa đồng ý; không bật cờ, không cài/chạy A06 hoặc lưu giọng thật từ tài liệu này.** Lead quyết định lần dùng sau Q6 và cấp slot máy/GPU riêng. Gộp code hoặc ACK không phải quyền ghi âm.

App chỉ đọc cờ riêng `files/a2/in/record-test.json` khi bấm A2 nút 5. Không có file, file sai dạng, file lớn hơn 256 byte, symlink hoặc không phải file thường: tắt. Nội dung chỉ đúng một field boolean `record_test`; chỉ giá trị true mới yêu cầu ghi. Không tạo/chmod cờ trong code, không có nút bật tự động, không dùng file GO hoặc tùy chọn của A3. Sau lần thử lead phải bỏ cờ nếu muốn trở lại mặc định tắt.

Khi Q6 đã được duyệt và cờ được lead bật:

1. `KenhCapWs.mo(recordTest=true)` thêm `hello.record_test=true`. Các đường gọi cũ, kể cả A3, mặc định false và không gửi field mới.
2. Chỉ `ready` proto=1 với `record_test` boolean true, trên kết nối đã opt-in, mới đặt `recordTestArmed=true`. ACK thiếu/false/sai kiểu không được suy thành ghi âm; STT vẫn dùng như cũ.
3. A2 chụp cờ một lần cho cả kết nối/bài. Chỉ khi cờ true **và** ACK armed, `BaiDocCap` thêm `case_id` W01…W30 vào từng `profile` trước `listen=true`. Mã ca lạ hoặc trùng bị chặn trước khi mở micro; không gửi câu chuẩn vào metadata.
4. Máy tính vẫn phải bật riêng `[voice.cable_recording] enabled` và `owner_q6_approved`, mở kho an toàn; Android không cấp hoặc suy hai quyền này. Contract nguồn: nhánh `la-voice-cap-audio`, `server/voice/CAP-AUDIO.md`, đang chờ review/gộp.
5. ACK true chỉ có nghĩa **armed**, không xác nhận từng file đã lưu. App không lưu audio. Kết quả JSON có hai boolean `record_test_requested` và `record_test_armed`; không có `saved=true`. Màn A2 chỉ báo sẵn sàng/chưa cho phép, không in âm, token hay chữ mới vào log.

Đây không thay bài thử 0đ/STT-only thành phiên A3. Chính sách lưu chỉ laptop, quyền 0600 và xóa sau phân tích/retention thuộc phía voice theo Q6. Không đổi quyền Android, đích mạng hoặc app ledger.

Kiểm JVM bằng cờ/file tạm/kênh/micro giả; không chạy thiết bị:

```bash
cd android
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= \
  ./gradlew --offline --no-daemon --max-workers=2 assembleDebug testDebugUnitTest lintDebug
```
