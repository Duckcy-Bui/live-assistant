# Rà client stream Kotlin A3

**Trạng thái ở f6054e6: CHƯA ĐẠT, chờ bản sửa của brain.** Bốn probe QA chạy
HTTP loopback thật trên JVM: 1 PASS, 3 FAIL. Đây không phải phép thử API shop
hoặc Android thật.

QA bắt đầu đọc `0f0a94854391a88379337e99b214c9c72d413799` theo lead 00:01.
Theo cập nhật 00:04, kết luận sâu và lần chạy JVM phải dùng bản sửa V1/V2 mới
của brain; không nhận 107 test tác giả báo thành kết quả QA.
Đã ghim commit V1/V2 mới `f6054e65a870e9e2a40833679b38446485ca955a` để
tái hiện các ca âm dưới đây. Kết luận sâu cuối cùng chờ hash sửa tiếp theo lead
00:16. **Android giữ mặc định 240 token như PC** theo đính chính 00:12; đề xuất
160 lúc 00:11 đã được rút, không chờ hoặc tự tạo commit 160.

## Phạm vi rà

- `ShopMessagesClient`: admission, max 2 active, delivery tách settlement,
  stop/shutdown, header/first-text/total/idle/drain, FIFO pool 4 và ép đóng.
- `MessagesSse`, `StreamJson`: chunk UTF-8, event/JSON không hợp lệ, giới hạn
  kích thước/độ sâu, usage và message_stop khác EOF vật lý.
- `Pricing.inputBound`, ledger/gate: giữ đủ tiền khi unknown, EOF+usage mới chốt,
  không đếm lại khoản cùng ID; kiểm lại vector v1/v2 bất biến trên JVM.
- HTTP fixture chỉ loopback, key giả; không endpoint shop, API, GPU, adb, điện
  thoại, SQLite Android hay TLS thiết bị thật.

## Các điểm nguồn cần kiểm bằng ca âm

1. V1/V2 đang do brain sửa theo frontend: lỗi connect trước body phải final 0,
   bảng mã StartRejected/DeliveryResult và HTTP status, không lộ exception/key.
2. `MessagesSse.addUsage` ở 0f0a948/f6054e6 gắn nguồn `message_delta` cả khi delta cuối
   không có usage/output_tokens. Khi đó pump có thể không dùng fallback
   UTF-8/3 dù đã có chữ, vì chỉ fallback khi nguồn là `message_start`. Đã báo
   brain/lead; nay **đã tái hiện bằng JVM HTTP fixture**: có chữ thật trong stream,
   final delta không có usage, client chốt estimated với output bằng 0. Probe
   chấp nhận unknown hoặc ước tính theo chữ; cả hai đều an toàn hơn tự tính 0.
3. Các test ép đóng gốc nhả server sau warning rồi mới đợi settlement. Probe QA
   bổ sung giữ EOF lại: drainMs=1.000, idleMs=30.000, đồng hồ giả đến hạn drain;
   `settlement.get(2s)` bị TimeoutException. Chỉ sau finally nhả server mới kết
   thúc. **Đã tái hiện trên JVM f6054e6**; chưa kết luận cơ chế trên Android.
   Không sửa test thành nhả EOF trước, cũng không chấp nhận báo shutdown sạch
   sớm trong khi pump vẫn chưa dọn.
4. Consumer chữ ném lỗi phải chỉ detach output, vẫn đọc usage cuối và settle.
   Probe này **PASS**: chỉ giao callback đầu, delivery=consumer_error, tiền còn
   reserved trước EOF, sau EOF settle usage cuối; không retry hoặc lộ lỗi text.
5. Handle trả chính future settlement nội bộ. Probe huỷ future công khai rồi
   shutdown: shutdown đã hoàn tất trước EOF dù ledger còn reserved. **Đã tái
   hiện trên JVM f6054e6**. Điều này có thể dừng timer/executor của drain quá
   sớm. Cần tách completion mà UI giữ khỏi lifecycle nội bộ.

Probe độc lập: `tests/fixtures/android-stream/QaStreamReviewTest.kt`, thêm bằng
`qa-probes.init.gradle` và `-PqaStreamSources=<thư mục fixture QA>` trên checkout
đã ghim. Lần chạy f6054e6: BUILD FAILED in 13s vì đúng ba assertion/timeout
trên, không phải lỗi compile/harness. XML/raw log giữ riêng trong scratch QA;
[bằng chứng JSON](results/ANDROID-A3-STREAM-REVIEW-evidence.json) ghim SHA và
từng ca. Brain đang sửa riêng hai P2 đầu ra/future và đã nhận P2 ép drain.
