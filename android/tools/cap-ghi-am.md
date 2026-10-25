# Cờ ghi âm bài cáp — điểm nối Q6, mặc định tắt

**Owner đã đồng ý Q6 theo [L-63 ngày 25/10 lúc 08:38](../../docs/decisions.md)**: ghi âm **30 câu cáp lần tới**, chỉ lưu trên laptop, tệp quyền **0600**, không gửi đi; xóa sau phân tích, quá 7 ngày tự xóa khi máy chủ chạy hoặc lần mở máy chủ kế tiếp. Lead chốt lượt A06/GPU và cấu hình cờ cho bài được giao; quyết định này không tự bật cờ app/server. Gộp code hoặc ACK không chứng minh đã lưu âm.

App chỉ đọc cờ riêng `files/a2/in/record-test.json` khi bấm A2 nút 5. Không có file, file sai dạng, file lớn hơn 256 byte, symlink hoặc không phải file thường: tắt. Nội dung chỉ đúng một field boolean `record_test`; chỉ giá trị true mới yêu cầu ghi. Không tạo/chmod cờ trong code, không có nút bật tự động, không dùng file GO hoặc tùy chọn của A3. Sau lần thử lead phải bỏ cờ nếu muốn trở lại mặc định tắt.

Khi lead bật cờ cho bài 30 câu cáp đã được giao:

1. `KenhCapWs.mo(recordTest=true)` thêm `hello.record_test=true`. Các đường gọi cũ, kể cả A3, mặc định false và không gửi field mới.
2. Chỉ `ready` proto=1 với `record_test` boolean true, trên kết nối đã opt-in, mới đặt `recordTestArmed=true`. ACK thiếu/false/sai kiểu không được suy thành ghi âm; STT vẫn dùng như cũ.
3. A2 chụp cờ một lần cho cả kết nối/bài. Chỉ khi cờ true **và** ACK armed, `BaiDocCap` thêm `case_id` W01…W30 vào từng `profile` trước `listen=true`. Mã ca lạ hoặc trùng bị chặn trước khi mở micro; không gửi câu chuẩn vào metadata.
4. Máy tính vẫn phải bật riêng `[voice.cable_recording] enabled` và `owner_q6_approved`, mở kho an toàn; Android không cấp hoặc suy hai quyền này. Điểm nối app/server đã có trên main; xem [contract ghi âm cáp](../../server/voice/CAP-AUDIO.md).
5. ACK true chỉ có nghĩa **armed**, không xác nhận từng file đã lưu. App không lưu audio. Kết quả JSON có hai boolean `record_test_requested` và `record_test_armed`; không có `saved=true`. Màn A2 chỉ báo sẵn sàng/chưa cho phép, không in âm, token hay chữ mới vào log.

Điều kiện giữ âm theo L-63:

- Chỉ lưu âm và metadata trên laptop; thư mục **0700**, tệp **0600**, không gửi lên dịch vụ ngoài hoặc chép vào chat/Git. App Android không lưu âm.
- Xóa WAV và metadata ngay sau khi phân tích thành công từng câu. Phần lỗi/chưa phân tích giữ để lead xử lý, vẫn phải theo hạn tối đa **7 ngày**, không tự kéo dài hạn hoặc retry phân tích.
- Máy chủ dọn bản ghi quá hạn khi mở kho và định kỳ lúc đang chạy. Khi PC/máy chủ tắt thì không có tác vụ xóa; lần mở máy chủ kế tiếp phải dọn quá hạn trước khi tiếp tục nhận/phân tích âm. Không hứa xóa đúng giờ khi máy tắt.
- Bài đọc cáp vẫn **0đ API/STT-only**; phân tích dùng Whisper cục bộ theo slot GPU lead giao, không gửi âm ra ngoài. Đây không mở phiên A3, không đổi quyền Android, đích mạng hoặc app ledger.

Kiểm JVM bằng cờ/file tạm/kênh/micro giả; không chạy thiết bị:

```bash
cd android
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= \
  ./gradlew --offline --no-daemon --max-workers=2 assembleDebug testDebugUnitTest lintDebug
```
